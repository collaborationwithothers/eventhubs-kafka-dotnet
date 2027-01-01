"""Synthetic command-contract tests; TP3 also runs check_candidate on the real judge candidate bytes."""
import base64
import contextlib
import copy
import hashlib
import http.client
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import Mock, patch

REPO = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location('phase', REPO / 'infra/scripts/phase/phase.py')
phase = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(phase)
SHA = 'a' * 40
DIGESTS = {'loadgen': 'sha256:' + 'b' * 64, 'verifier': 'sha256:' + 'c' * 64}
BATCH_DIGESTS = {**DIGESTS, 'enrichment': 'sha256:' + 'd' * 64}
RESOURCE = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-synthetic/providers/Microsoft.ContainerService/managedClusters/aks-synthetic'
PERSISTENT = {'acr': {'value': {'name': 'parchwellacr', 'login_server': 'parchwellacr.azurecr.io'}}, 'application_insights_connection_string': {'value': 'InstrumentationKey=00000000-0000-0000-0000-000000000001'}}
ARCHIVE_ID = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-synthetic/providers/Microsoft.Storage/storageAccounts/syntheticarchive'
PERSISTENT['evidence_archive'] = {'value': {'storage_account_id': ARCHIVE_ID, 'account_name': 'syntheticarchive',
    'blob_service_uri': 'https://syntheticarchive.blob.core.windows.net/', 'container_name': 'run-evidence',
    'container_id': ARCHIVE_ID + '/blobServices/default/containers/run-evidence', 'retention_days': 90}}
ACCOUNTS = {'loadgen': {'name': 'loadgen', 'client_id': 'synthetic-loadgen', 'subject': 'system:serviceaccount:parchwell:loadgen'}, 'verifier': {'name': 'verifier', 'client_id': 'synthetic-verifier', 'subject': 'system:serviceaccount:parchwell:verifier'}, 'enrichment-consumer': {'name': 'unused'}}
EPHEMERAL = {'eventhubs': {'value': {'namespace_name': 'eh-synthetic', 'bootstrap_servers': 'eh-synthetic.servicebus.windows.net:9093', 'topics': {'events': 'document-events', 'state': 'document-state', 'dlq': 'document-events-dlq'}}}, 'blob': {'value': {'account_url': 'https://synthetic.blob.core.windows.net', 'containers': {'ledger': 'ledger', 'verifier': 'verifier', 'claim_check': 'claim-check'}}}, 'private_endpoint_ips': {'value': {'eventhubs': '10.0.0.4', 'blob': '10.0.0.5'}}}
DEADLINES = {'start-line': 150, 'loadgen': 1140, 'verify': 750, 'judge': 90,
             'loadgen2': 1140, 'loadgen-restart': 1140, 'loadgen-successor': 1140, 'b10-abrupt-verify': 750, 'b10-sweep-line': 150, 'b10-sweep': 750, 'b10-final-sweep': 750}
BATCH_DEADLINES = {'single-action': 1980, 'single-action-judge': 120, 'single-action-seed': 420}
BATCH_MATRIX = (
    ('B01', 'C0', 'loadgen'), ('B01', 'C1', 'loadgen'),
    ('B03', 'C1', 'loadgen'), ('B03', 'C2', 'loadgen'),
    ('B03', 'C3', 'loadgen'), ('B03', 'C4', 'loadgen'),
    ('B05', 'C1', 'loadgen'),
    ('C08', 'C0', 'probe'), ('C08', 'C1', 'probe'),
    ('C12', 'C1', 'probe'), ('C12', 'C2', 'probe'),
    ('F04', 'C0', 'loadgen'), ('F04', 'C1', 'loadgen'),
    ('F04', 'C2', 'probe'), ('F04', 'C3', 'loadgen'),
    ('F04', 'C4', 'probe'),
)
LEDGER_RUN = 'ledger-40121134428-1'
LEDGER_STATS = (json.dumps({'schema_version': 1, 'raw_json': json.dumps({'ts': 1000, 'brokers': {'b0': {'req': {'Produce': 3}}, 'b1': {'req': {'Produce': 2, 'Metadata': 1}}, 'boot': {'req': {}}}, 'topics': {'document-events': {'batchcnt': {'cnt': 5, 'sum': 40, 'min': 1, 'max': 20, 'avg': 8, 'p50': 6}}}})}) + '\n'
                + json.dumps({'schema_version': 1, 'raw_json': json.dumps({'ts': 2000, 'brokers': {'b0': {'req': {'Produce': 7}}, 'b1': {'req': {'Produce': 4}}}, 'topics': {'document-events': {'batchcnt': {'cnt': 0, 'sum': 0, 'min': 0, 'max': 0, 'avg': 0, 'p50': 0}}}})}) + '\n').encode()
LEDGER_ROWS = (json.dumps({'delivered': True, 'delivery_latency_ms': 9.5}) + '\n' + json.dumps({'delivered': True, 'delivery_latency_ms': 4}) + '\n'
               + json.dumps({'delivered': False, 'delivery_latency_ms': None}) + '\n').encode()
LEDGER_CONFIGURATIONS = (('B06', 'C0'), ('B06', 'C1'), ('B07', 'C0'), ('B07', 'C1'))
STORAGE_READINESS_WAIT_SECONDS = 120
STORAGE_READINESS_LINE = 'storage_readiness_wait seconds=120 policy=decision-6765011642'
STORAGE_READINESS_EVENTS = [
    ('run', ('infra/scripts/phase/phase.py', 'resolve')),
    ('run', ('infra/scripts/phase/phase.py', 'resolve')),
    ('sleep', 120),
]
STORAGE_READINESS_ENVIRONMENTS = (
    ('A01 probe', {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_PHASE': 'probe'}),
    ('A01 C0', {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_PHASE': 'C0'}),
    ('A01 C3', {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_PHASE': 'C3'}),
    ('B04 C1', {'PARCHWELL_SCENARIO': 'B04', 'PARCHWELL_PHASE': 'C1'}),
    ('B04 C0', {'PARCHWELL_SCENARIO': 'B04', 'PARCHWELL_PHASE': 'C0'}),
    ('B10 C0', {'PARCHWELL_SCENARIO': 'B10', 'PARCHWELL_PHASE': 'C0'}),
    ('B10 C1', {'PARCHWELL_SCENARIO': 'B10', 'PARCHWELL_PHASE': 'C1'}),
    ('B10 abrupt diagnostic', {'PARCHWELL_SCENARIO': 'B10', 'PARCHWELL_PHASE': 'C1',
                              'PARCHWELL_CONFIGURATION': 'C1', 'PARCHWELL_RUN_KIND': 'smoke',
                              'PARCHWELL_PURPOSE': 'diagnostic_trial', 'PARCHWELL_B10_ABRUPT_DIAGNOSTIC': 'true'}),
    ('probe batch', {'PARCHWELL_SCENARIO': 'probe-batch', 'PARCHWELL_PHASE': 'single-action',
                     'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('probe batch 2', {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_PHASE': 'single-action',
                       'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('idle observation', {'PARCHWELL_SCENARIO': 'idle-observation', 'PARCHWELL_PHASE': 'single-action',
                          'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('ledger batch', {'PARCHWELL_SCENARIO': 'ledger-batch', 'PARCHWELL_PHASE': 'single-action',
                      'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('probe batch run kind batch', {'PARCHWELL_SCENARIO': 'probe-batch', 'PARCHWELL_PHASE': 'single-action',
                                    'PARCHWELL_RUN_KIND': 'batch', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('probe batch 2 run kind batch', {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_PHASE': 'single-action',
                                      'PARCHWELL_RUN_KIND': 'batch', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('idle observation run kind batch', {'PARCHWELL_SCENARIO': 'idle-observation', 'PARCHWELL_PHASE': 'single-action',
                                         'PARCHWELL_RUN_KIND': 'batch', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('ledger batch run kind batch', {'PARCHWELL_SCENARIO': 'ledger-batch', 'PARCHWELL_PHASE': 'single-action',
                                     'PARCHWELL_RUN_KIND': 'batch', 'PARCHWELL_BATCH_ITEMS': 'all'}),
    ('A01 C0 with authentication inputs', {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_PHASE': 'C0',
                                           'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'true',
                                           'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'true',
                                           'PARCHWELL_TEST_NATIVE_AUTHENTICATION': 'true'}),
)


def check_b10_final_candidate_transport(content):
    """TP3: check_candidate accepts the real judge candidate and rejects a nested diagnostic dialect."""
    candidate = json.loads(content)
    snapshot = {key: candidate[key] for key in ('run_id', 'phase', 'source_commit')}
    snapshot.update(scenario=candidate['scenario_id'], configuration=candidate['configuration_id'],
                    images={worker: {'digest': candidate['image_digests'][worker]}
                            for worker in ('loadgen', 'verifier')})
    with tempfile.TemporaryDirectory() as directory, \
            patch.dict(os.environ, {'PARCHWELL_PRIVATE_DIRECTORY': directory}, clear=True):
        Path(directory, 'phase.json').write_text(json.dumps(snapshot))
        instance = phase.Phase()
        assert instance.check_candidate(content) == candidate
        candidate['b10_final']['dialect'] = 'b10_abrupt'
        try:
            instance.check_candidate(json.dumps(candidate).encode())
        except phase.Failure as error:
            assert str(error) == 'b10_abrupt_diagnostic_not_scientific'
        else:
            raise AssertionError('nested diagnostic dialect accepted')


# The bytes the real B10 final judge writes in B10FinalJudgeTests (T17, run b10-1-1, phase C1). They do not depend on the
# clock only because that fixture records no phase start, so the timings are null (timing_unavailable); a fixture that adds
# one would make them vary and break the shared hash.
# The .NET test asserts that its actual output has this SHA-256, and TP3 below asserts that this text has it too,
# so the two cannot drift apart. When the candidate changes, run that test with B10_FINAL_T17_EXPORT=<path> (the export
# happens before its hash assertion), then update this text and both hash constants.
T17_CANDIDATE_SHA256 = 'ffd1a9359a43d60c7830cd3d40f63008582a7e11ebfa5dfe9626735b087a1712'
T17_CANDIDATE = r'''{"schema_version":1,"synthetic":true,"scenario_id":"B10","configuration_id":"C1","run_id":"b10-1-1","phase":"C1","source_commit":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","status":"complete_valid","gate":null,"versions":{"confluent_kafka":"2.16.0","dotnet":"10.0.0","librdkafka":"2.16.0","verifier":"1.0.0.0","workload_generator":"synthetic-generator"},"image_digests":{"loadgen":"sha256:1111111111111111111111111111111111111111111111111111111111111111","verifier":"sha256:2222222222222222222222222222222222222222222222222222222222222222"},"timings":{"duration_seconds":null,"judge_completed_utc":null,"worker_started_utc":null},"diagnostics":{"disconnect_increment":null,"error_codes":[],"max_throttle_ms":null,"request_timeout_increment":null,"rtt_p99_ms":null},"repeats":[{"repeat":1,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"timeout-1","probe_observation":null,"workload_observation":null,"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"classification_final":true},{"repeat":2,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"timeout-2","probe_observation":null,"workload_observation":null,"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"classification_final":true},{"repeat":3,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"timeout-3","probe_observation":null,"workload_observation":null,"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"classification_final":true},{"repeat":4,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"timeout-4","probe_observation":null,"workload_observation":null,"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"classification_final":true},{"repeat":5,"status":"complete_valid","reasons":[],"checks":{"j1_repeat_slots":true,"j2_publication_unaccepted":true,"j3_verifier_receipt":true,"j4_producer_job_binding":true,"j5_registered_producer_count":true,"j6_broker_inventory_coverage":true,"j8_probe_inconclusive":false},"identity":"timeout-5","probe_observation":null,"workload_observation":null,"counts":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"classification_final":true}],"counts":{"ok":5,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"b10_final":{"projection":{"container":"verifier","name":"b10-1-1/C1/b10-final-sweep.json","length":7797,"sha256":"9a6800b888fb1abda2c90cb68d434839c73b6c73fc1afb0fb880e40cc14031bf"},"receipt":{"container":"verifier","name":"b10-1-1/C1/b10-final-sweep-completion.json","length":653,"sha256":"b723373f4dbebd4f9434db7927f6ed26f7f83321158a6ad21d63587e72ee6b13"},"scan_complete":true,"residual_risk":"A late append after the phase sweep line is not detected.","repeats":[{"repeat":1,"source":{"container":"verifier","name":"b10-1-1/C1/r1/b10-abrupt/nonfinal-result.json","length":1167,"sha256":"c083c7fac4215d420691878c13ea81bbfefd0b84c9d51401b69a617b20adb141"},"producer_versions":[{"instance_id":"timeout-1","workload_generator":"synthetic-generator","confluent_kafka":"2.16.0","librdkafka":"2.16.0","dotnet":"10.0.0"}],"classification_final":true,"status":"complete_valid","timeout":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"reasons":[],"restart":{"eligibility":"eligible","eligibility_reasons":[],"termination":{"class":"intended_self_kill","outcome":null},"first_instance_id":"first-1","successor_instance_id":"successor-1","timeout_instance_id":"timeout-1","comparison":"neither","native_errors":{"count":0,"fatal_count":0,"tail":"unknown_due_to_intended_kill"},"arms":[{"arm":"same_instance","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":0,"unreported_seen":0,"unreported_unseen":0,"lost_resends":0,"witness":null},{"arm":"cross_restart","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":1,"unreported_seen":0,"unreported_unseen":1,"lost_resends":0,"witness":null}]}},{"repeat":2,"source":{"container":"verifier","name":"b10-1-1/C1/r2/b10-abrupt/nonfinal-result.json","length":1167,"sha256":"501587a272a171fa0bc6ab181c561fb2d5f79d6e571141d67bed6234f2cd34cd"},"producer_versions":[{"instance_id":"timeout-2","workload_generator":"synthetic-generator","confluent_kafka":"2.16.0","librdkafka":"2.16.0","dotnet":"10.0.0"}],"classification_final":true,"status":"complete_valid","timeout":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"reasons":[],"restart":{"eligibility":"eligible","eligibility_reasons":[],"termination":{"class":"intended_self_kill","outcome":null},"first_instance_id":"first-2","successor_instance_id":"successor-2","timeout_instance_id":"timeout-2","comparison":"neither","native_errors":{"count":0,"fatal_count":0,"tail":"unknown_due_to_intended_kill"},"arms":[{"arm":"same_instance","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":0,"unreported_seen":0,"unreported_unseen":0,"lost_resends":0,"witness":null},{"arm":"cross_restart","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":1,"unreported_seen":0,"unreported_unseen":1,"lost_resends":0,"witness":null}]}},{"repeat":3,"source":{"container":"verifier","name":"b10-1-1/C1/r3/b10-abrupt/nonfinal-result.json","length":1167,"sha256":"9a57e7335283473a47e217f74a5ec5e14b50d5068603fcd0e6536b15f44a49d5"},"producer_versions":[{"instance_id":"timeout-3","workload_generator":"synthetic-generator","confluent_kafka":"2.16.0","librdkafka":"2.16.0","dotnet":"10.0.0"}],"classification_final":true,"status":"complete_valid","timeout":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"reasons":[],"restart":{"eligibility":"eligible","eligibility_reasons":[],"termination":{"class":"intended_self_kill","outcome":null},"first_instance_id":"first-3","successor_instance_id":"successor-3","timeout_instance_id":"timeout-3","comparison":"neither","native_errors":{"count":0,"fatal_count":0,"tail":"unknown_due_to_intended_kill"},"arms":[{"arm":"same_instance","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":0,"unreported_seen":0,"unreported_unseen":0,"lost_resends":0,"witness":null},{"arm":"cross_restart","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":1,"unreported_seen":0,"unreported_unseen":1,"lost_resends":0,"witness":null}]}},{"repeat":4,"source":{"container":"verifier","name":"b10-1-1/C1/r4/b10-abrupt/nonfinal-result.json","length":1167,"sha256":"36d76d787fdcb9cce6f470252cd942d4c443a94cb15cc900036be6c2c35f3fd4"},"producer_versions":[{"instance_id":"timeout-4","workload_generator":"synthetic-generator","confluent_kafka":"2.16.0","librdkafka":"2.16.0","dotnet":"10.0.0"}],"classification_final":true,"status":"complete_valid","timeout":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"reasons":[],"restart":{"eligibility":"eligible","eligibility_reasons":[],"termination":{"class":"intended_self_kill","outcome":null},"first_instance_id":"first-4","successor_instance_id":"successor-4","timeout_instance_id":"timeout-4","comparison":"neither","native_errors":{"count":0,"fatal_count":0,"tail":"unknown_due_to_intended_kill"},"arms":[{"arm":"same_instance","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":0,"unreported_seen":0,"unreported_unseen":0,"lost_resends":0,"witness":null},{"arm":"cross_restart","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":1,"unreported_seen":0,"unreported_unseen":1,"lost_resends":0,"witness":null}]}},{"repeat":5,"source":{"container":"verifier","name":"b10-1-1/C1/r5/b10-abrupt/nonfinal-result.json","length":1167,"sha256":"71f33aa2a03df5a529b35ae6a916dfc64b3ff3fc927fb1160e1152d186450972"},"producer_versions":[{"instance_id":"timeout-5","workload_generator":"synthetic-generator","confluent_kafka":"2.16.0","librdkafka":"2.16.0","dotnet":"10.0.0"}],"classification_final":true,"status":"complete_valid","timeout":{"ok":1,"loss":0,"phantom":0,"reported_failure":0,"duplicate":0,"reorder":0},"reasons":[],"restart":{"eligibility":"eligible","eligibility_reasons":[],"termination":{"class":"intended_self_kill","outcome":null},"first_instance_id":"first-5","successor_instance_id":"successor-5","timeout_instance_id":"timeout-5","comparison":"neither","native_errors":{"count":0,"fatal_count":0,"tail":"unknown_due_to_intended_kill"},"arms":[{"arm":"same_instance","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":0,"unreported_seen":0,"unreported_unseen":0,"lost_resends":0,"witness":null},{"arm":"cross_restart","cut_attempt_id":"original","unconfirmed_attempt_ids":["original"],"unconfirmed_count":1,"resend_invoked":1,"originals_seen":0,"resends_seen":0,"pair_count":0,"unreported_attempts":1,"unreported_seen":0,"unreported_unseen":1,"lost_resends":0,"witness":null}]}}],"timeout_rule":null,"restart_rule":{"declared_repeats":5,"eligible_repeats":5,"eligible_repeat_numbers":[1,2,3,4,5],"qualifying_pair_repeats":[],"lost_resend_finding_repeats":[],"eligible_loss_repeats":[],"rule_selection":"untestable","selection_reason":"no_cross_restart_duplicate_observed","subject":null}},"reasons":["timing_unavailable"]}'''


def batch_3_rows(*items):
    """Test-only configurations for batch 3 items. Issues 1103 and 1104 decide the real ones."""
    stages = (('action', 'loadgen', 1980), ('read', 'probe', 900), ('judge', 'verifier', 120))
    return {item: {'C0': stages, 'C1': stages} for item in items}


class FlushedOutput(io.StringIO):
    def __init__(self):
        super().__init__()
        self.flushed_text = ''

    def flush(self):
        self.flushed_text = self.getvalue()
        super().flush()


class ScriptedCommands:
    """Fail selected synthetic commands and record every requested process."""
    def __init__(self):
        self.calls = []
        self.responses = {}
        self.download = b''
        self.properties = []
        self.artifact_mutator = None
        self.collect_hook = None
        self.blobs = {}

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        self.calls.append((args, seconds, output, maximum))
        key, default = tuple(args), (0, '')
        if args[0] == 'helm':
            document = json.loads(Path(args[-1]).read_text())
            values = document['runtime']
            name = phase.job_name(values['run_id'], values['phase'], values['mode'], values.get('repeat'), document['scenario_id'], document['configuration_id'], values.get('action_role'))
            deadline = {**DEADLINES, **BATCH_DEADLINES}[values['mode']]
            default = (0, f'kind: Job\nmetadata:\n  name: "{name}"\nspec:\n  activeDeadlineSeconds: {deadline}\n')
        elif len(args) == 4 and args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job']:
            job = args[-1]
            values = json.loads((instance.private / f'values-{job}.json').read_text())['runtime']
            if values['mode'] in BATCH_DEADLINES:
                directory = instance.artifacts / job
                directory.mkdir()
                role = values['action_role']
                worker = 'enrichment' if values['mode'] == 'single-action-seed' else 'verifier' if values['mode'] == 'single-action-judge' else 'loadgen'
                pod = {'metadata': {'name': job + '-pod', 'uid': '00000000-0000-4000-8000-000000000213'},
                       'spec': {'serviceAccountName': role, 'containers': [{'name': role, 'image': values[worker + '_image']}],
                                'initContainers': [{'name': 'azure-wi-proxy-init', 'image': 'synthetic-init'}]},
                       'status': {'containerStatuses': [{'name': role, 'state': {'terminated': {'exitCode': 0}}}]}}
                pods = {'apiVersion': 'v1', 'kind': 'List', 'items': [pod]}
                collection = {'complete': True, 'smoke_marker_valid': False, 'gaps': []}
                logs = {f'{job}-pod.containers.{role}.log': 'worker startup\n' + json.dumps({'mode': 'single-action-seed-smoke', 'native_loaded': True, 'uid_expected': 1654} if worker == 'enrichment' else {'native_loaded': True, 'scenario_files': 3, 'uid_expected': 1654}) + '\n',
                        f'{job}-pod.initContainers.azure-wi-proxy-init.log': 'init log without worker marker\n'}
                if self.artifact_mutator:
                    self.artifact_mutator(job, pods, collection, logs)
                (directory / 'pods.json').write_text(json.dumps(pods))
                (directory / 'collection-status.json').write_text(json.dumps(collection))
                for name, content in logs.items():
                    (directory / name).write_text(content)
            if self.collect_hook:
                self.collect_hook(instance, job, values)
        elif args[:3] == ['kubectl', 'get', 'pods']:
            default = (0, '{"items": []}')
        elif args[:4] == ['az', 'storage', 'blob', 'show']:
            name = args[args.index('--name') + 1]
            if name in self.blobs:
                default = (0, json.dumps({'etag': 'synthetic-etag', 'contentLength': len(self.blobs[name])}))
            else:
                default = self.properties.pop(0) if self.properties else (0, json.dumps({'etag': 'synthetic-etag', 'contentLength': len(self.download)}))
        elif args[:4] == ['az', 'storage', 'blob', 'download']:
            name = args[args.index('--name') + 1]
            Path(args[args.index('--file') + 1]).write_bytes(self.blobs.get(name, self.download))
        elif args[:4] == ['az', 'acr', 'repository', 'show']:
            worker = args[args.index('--image') + 1].split('/')[1].split(':')[0].split('@')[0]
            default = (0, BATCH_DIGESTS[worker] + '\n')
        elif len(args) > 2 and args[2] == 'resolve':
            default = (0, json.dumps(['10.0.0.4' if 'servicebus' in args[3] else '10.0.0.5']))
        code, content = self.responses.get(key, default)
        if output is not None:
            Path(output).write_bytes(content.encode() if isinstance(content, str) else content)
        return code


class PhaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env_file = self.root / 'env'
        self.output_file = self.root / 'output'
        self.summary_file = self.root / 'summary'
        self.env_file.touch()
        self.output_file.touch()
        env = {'PATH': os.environ.get('PATH', ''), 'RUNNER_TEMP': str(self.root), 'GITHUB_ENV': str(self.env_file), 'GITHUB_OUTPUT': str(self.output_file), 'GITHUB_STEP_SUMMARY': str(self.summary_file), 'GITHUB_RUN_ID': '40121134428', 'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_SHA': SHA, 'PARCHWELL_REPOSITORY': str(REPO), 'PARCHWELL_CLUSTER_RESOURCE_ID': RESOURCE, 'S_CLUSTER_BACKEND': 'synthetic-backend', 'S_CLUSTER_TFVARS': '{}', 'S_EPHEMERAL_BACKEND': 'synthetic-backend', 'S_EPHEMERAL_TFVARS': '{}', 'S_PERSISTENT_OUTPUTS': json.dumps(PERSISTENT)}
        self.environment = patch.dict(os.environ, env, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.fake = ScriptedCommands()
        self.delays = []

    def main(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(list(argv))

    def prepare(self, selected='C0', run=None):
        self.assertEqual(0, self.main('prepare', selected))
        os.environ.update(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines()))
        self.private = Path(os.environ['PARCHWELL_PRIVATE_DIRECTORY'])
        self.artifacts = Path(os.environ['PARCHWELL_ARTIFACT_DIRECTORY'])
        self.candidate_dir = Path(os.environ['PARCHWELL_CANDIDATE_DIRECTORY'])
        state = json.loads((self.private / 'phase.json').read_text())
        if run:
            state['run_id'] = run
            os.environ['PARCHWELL_RUN_ID'] = run
        state['images'] = {worker: {'digest': digest, 'reference': f'parchwellacr.azurecr.io/parchwell/{worker}@{digest}'} for worker, digest in DIGESTS.items()}
        (self.private / 'phase.json').write_text(json.dumps(state))
        (self.private / 'cluster-output.json').write_text(json.dumps({'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': ACCOUNTS}}}))
        (self.private / 'ephemeral-output.json').write_text(json.dumps(EPHEMERAL))
        self.run_id = state['run_id']
        self.selected = selected

    def prepare_ledger(self, run_kind='smoke'):
        os.environ.update(PARCHWELL_SCENARIO='ledger-batch', PARCHWELL_RUN_KIND=run_kind, PARCHWELL_BATCH_ITEMS='all')
        self.assertEqual(0, self.main('prepare-batch'))
        os.environ.update(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines()))
        self.private = Path(os.environ['PARCHWELL_PRIVATE_DIRECTORY'])
        self.artifacts = Path(os.environ['PARCHWELL_ARTIFACT_DIRECTORY'])
        self.candidate_dir = Path(os.environ['PARCHWELL_CANDIDATE_DIRECTORY'])
        state = json.loads((self.private / 'phase.json').read_text())
        state['images'] = {worker: {'digest': digest, 'reference': f'parchwellacr.azurecr.io/parchwell/{worker}@{digest}'} for worker, digest in DIGESTS.items()}
        (self.private / 'phase.json').write_text(json.dumps(state))
        (self.private / 'cluster-output.json').write_text(json.dumps({'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': ACCOUNTS}}}))
        (self.private / 'ephemeral-output.json').write_text(json.dumps(EPHEMERAL))

        def producer_pod(instance, job, values):
            if values['mode'] == 'loadgen':
                directory = instance.artifacts / job
                directory.mkdir()
                (directory / 'pods.json').write_text(json.dumps({'items': [{'metadata': {'name': job + '-pod'}}]}))
        self.fake.collect_hook = producer_pod
        for item, configuration in LEDGER_CONFIGURATIONS:
            run = f'{LEDGER_RUN}-{item.lower()}'
            prefix = f'{run}/{configuration}/r1/producer/{run}-{configuration.lower()}-r1-loadgen-pod/publication/'
            self.fake.blobs[prefix + 'statistics.jsonl'] = LEDGER_STATS
            self.fake.blobs[prefix + 'ledger.jsonl'] = LEDGER_ROWS

    def prepare_b10(self, selected='C0'):
        os.environ['PARCHWELL_SCENARIO'] = 'B10'
        self.prepare(selected, run='legacy-b10-40121134428-1')
        self.clock = 100.0
        self.wall = 1_767_225_600.0  # Synthetic 2026-01-01 UTC.
        self.addCleanup(patch.stopall)
        patch.object(phase.time, 'monotonic', side_effect=lambda: self.clock).start()
        patch.object(phase.time, 'time', side_effect=lambda: self.wall).start()
        patch.object(phase.Phase, 'boot_identity', return_value='00000000-0000-0000-0000-000000000000').start()

        def collect(instance, job, values):
            if values['mode'] not in ('loadgen', 'loadgen2'):
                return
            path = instance.artifacts / job
            path.mkdir(exist_ok=True)
            pod = {'metadata': {'name': job + '-pod', 'uid': 'synthetic-uid',
                                'ownerReferences': [{'controller': True, 'kind': 'Job', 'name': job}]},
                   'spec': {'serviceAccountName': 'loadgen', 'containers': [
                       {'name': 'loadgen', 'image': values['loadgen_image'], 'env': [
                           {'name': 'PARCHWELL_SOURCE_COMMIT', 'value': SHA},
                           {'name': 'PARCHWELL_JOB_NAME', 'value': job}]}]},
                   'status': {'containerStatuses': [{'name': 'loadgen', 'state': {'terminated':
                       {'exitCode': 1, 'finishedAt': '2026-01-01T00:00:00Z'}}}]}}
            if getattr(self, 'b10_pod_mutator', None):
                self.b10_pod_mutator(pod, values)
            (path / 'pods.json').write_text(json.dumps({'items': [pod]}))
        self.fake.collect_hook = collect
        for repeat in phase.SLOTS:
            receipt = {'schema_version': 1, 'mode': 'verify', 'scenario_id': 'B10',
                       'configuration_id': selected, 'run_id': self.run_id, 'phase': selected, 'repeat': repeat,
                       'job_name': self.name('verify', repeat), 'pod_name': self.name('verify', repeat) + '-pod',
                       'source_commit': SHA, 'cleanup_completed': True, 'handler_exit_code': 1,
                       'started_utc': '2026-01-01T00:00:00.0000000+00:00',
                       'completed_utc': '2026-01-01T00:00:00.0000000+00:00',
                       'identity': {'scenario_id': 'B10', 'configuration_id': selected, 'run_id': self.run_id,
                                    'instance_id': self.name('loadgen', repeat) + '-pod',
                                    'expected_instance_id': self.name('loadgen', repeat) + '-pod', 'client_id': 'synthetic'}}
            self.fake.blobs[f'{self.run_id}/{selected}/r{repeat}/verify-completion.json'] = json.dumps(receipt).encode()

    def final_lifecycle(self, configuration='C1', missing_successor=False, no_verifiers=False):
        self.prepare_b10(configuration)
        document = phase.Phase().read('phase.json')
        document['run_id'] = self.run_id = 'b10-40121134428-1'
        phase.write_json(self.private / 'phase.json', document)
        instance = phase.Phase()
        state = instance.state()
        state['modes'] = []
        state['b10_lifecycle'] = {'producers': [], 'verifiers': [], 'gaps': []}
        producers = (('loadgen',) if configuration == 'C0' else
                     ('loadgen', 'loadgen-restart') if no_verifiers else
                     ('loadgen', 'loadgen-restart', 'loadgen-successor'))
        verifiers = () if no_verifiers else ('verify' if configuration == 'C0' else 'b10-abrupt-verify',)
        for repeat in phase.SLOTS:
            for mode in (*producers, *verifiers):
                skipped = missing_successor and repeat == 3 and mode == 'loadgen-successor'
                job = self.name(mode, repeat)
                state['modes'].append(dict(job=job, repeat=repeat, mode=mode,
                                           apply=None if skipped else 0, outcome='render_failed' if skipped else 'complete'))
                if not skipped:
                    role = 'verifiers' if mode in verifiers else 'producers'
                    state['b10_lifecycle'][role].append(dict(job=job, repeat=repeat, mode=mode,
                        pod_name=job + '-pod', pod_uid=job + '-uid', exit_code=1,
                        finished_utc='2025-12-31T23:59:' + str(10 + repeat) + '.1234567Z'))
        instance.save_state(state)
        return instance

    def test_b10_scientific_final_sequence_follows_repeats(self):
        for configuration in ('C0', 'C1'):
            with self.subTest(configuration=configuration):
                instance = self.final_lifecycle(configuration)
                before = len(self.records())
                instance.b10_deadline(start=True)
                with self.mocked():
                    self.assertEqual(0, self.main('judge'))
                records = self.records()[before:]
                self.assertEqual(['b10-sweep-line', 'b10-final-sweep', 'judge'], [record['mode'] for record in records])
                self.assertEqual([None] * 3, [record['repeat'] for record in records])
                self.assertEqual(['complete'] * 3, [record['outcome'] for record in records])
                self.assertNotIn('b10-sweep', [record['mode'] for record in self.records()])
                runtime = json.loads((self.private / ('values-' + self.name('b10-final-sweep', None) + '.json')).read_text())['runtime']
                self.assertNotIn('repeat', runtime)
                self.assertNotIn('loadgen_job_name', runtime)

    def test_b10_final_lifecycle_uses_applied_jobs_and_rejects_gaps(self):
        for configuration in ('C0', 'C1'):
            for failure in (None, 'producer', 'verifier', 'gap', 'duplicate', 'unapplied', 'empty'):
                with self.subTest(configuration=configuration, failure=failure):
                    instance = self.final_lifecycle(configuration, missing_successor=configuration == 'C1')
                    state = instance.state()
                    expected = (5, 5) if configuration == 'C0' else (14, 5)
                    self.assertEqual(expected, tuple(len(state['b10_lifecycle'][key]) for key in ('producers', 'verifiers')))
                    lifecycle = state['b10_lifecycle']
                    if failure in ('producer', 'verifier'):
                        lifecycle[failure + 's'].pop()
                    elif failure == 'gap':
                        lifecycle['gaps'].append(dict(object='missing/pods.json', reason='producer_termination_unavailable'))
                    elif failure == 'duplicate':
                        lifecycle['producers'].append(copy.deepcopy(lifecycle['producers'][0]))
                    elif failure == 'unapplied':
                        state['modes'][0]['apply'] = None
                    elif failure == 'empty':
                        state['modes'] = []
                        lifecycle['producers'] = []
                        lifecycle['verifiers'] = []
                    instance.save_state(state)
                    with self.mocked():
                        self.assertEqual(None if failure is None else 'lifecycle_evidence_gap',
                                         instance.b10_prepare_final_sweep(1000))
                    if failure:
                        self.assertNotIn('b10_lifecycle_inputs', instance.read('phase.json'))

    def test_b10_final_no_verifier_uses_latest_producer_time(self):
        instance = self.final_lifecycle(no_verifiers=True)
        lifecycle = instance.state()['b10_lifecycle']
        self.assertEqual((len(phase.SLOTS) * 2, 0),
                         tuple(len(lifecycle[key]) for key in ('producers', 'verifiers')))
        self.assertEqual({'loadgen', 'loadgen-restart'}, {entry['mode'] for entry in lifecycle['producers']})
        with self.mocked():
            self.assertEqual(None, instance.b10_prepare_final_sweep(1000))
        inputs = instance.read('phase.json')['b10_lifecycle_inputs']
        self.assertEqual('2025-12-31T23:59:15.1234567+00:00', inputs['b10_last_loadgen_terminated_utc'])
        self.assertEqual(inputs['b10_last_loadgen_terminated_utc'], inputs['b10_last_verifier_completed_utc'])

    def whole_second_lifecycle(self, configuration, verifier_times, producer_time='2025-12-31T23:49:53.0000000+00:00'):
        instance = self.final_lifecycle(configuration)
        state = instance.state()
        for entry in state['b10_lifecycle']['producers']:
            entry['finished_utc'] = producer_time
        for entry, value in zip(state['b10_lifecycle']['verifiers'], verifier_times, strict=True):
            entry['finished_utc'] = value
        instance.save_state(state)
        with self.mocked():
            self.assertEqual(None, instance.b10_prepare_final_sweep(1000))
        return instance.read('phase.json')['b10_lifecycle_inputs']

    def test_b10_final_whole_second_verifier_times_cover_receipts_in_the_same_second(self):
        # Run 43635822755 (#483) retained whole-second pod times in this normalized
        # form, while each verify receipt carried seven decimals.
        times = ['2025-12-31T23:4' + str(3 + repeat) + ':21.0000000+00:00' for repeat in range(4)]
        times.append('2025-12-31T23:50:21.0000000+00:00')
        for configuration in ('C0', 'C1'):
            with self.subTest(configuration=configuration):
                inputs = self.whole_second_lifecycle(configuration, times)
                last = phase.Phase.b10_utc(inputs['b10_last_verifier_completed_utc'])[1]
                self.assertEqual('2025-12-31T23:50:21.9999999+00:00', inputs['b10_last_verifier_completed_utc'])
                self.assertEqual('2025-12-31T23:49:53.0000000+00:00', inputs['b10_last_loadgen_terminated_utc'])
                # The verifier keeps every receipt at or before this value (MatchesSweepLine).
                for receipt, admitted in (('2025-12-31T23:50:21.4000000+00:00', True),
                                          ('2025-12-31T23:50:21.9999999+00:00', True),
                                          ('2025-12-31T23:50:22.0000000+00:00', False)):
                    self.assertEqual(admitted, phase.Phase.b10_utc(receipt)[1] <= last, receipt)

    def test_b10_final_latest_verifier_is_chosen_across_whole_and_fractional_times(self):
        times = ['2025-12-31T23:50:21.0000000+00:00', '2025-12-31T23:50:21.5000000+00:00',
                 '2025-12-31T23:50:20.0000000+00:00', '2025-12-31T23:49:00.0000000+00:00',
                 '2025-12-31T23:48:00.0000000+00:00']
        inputs = self.whole_second_lifecycle('C0', times)
        self.assertEqual('2025-12-31T23:50:21.9999999+00:00', inputs['b10_last_verifier_completed_utc'])
        inputs = self.whole_second_lifecycle('C0', [times[1].replace('21.5', '22.5'), *times[1:]])
        self.assertEqual('2025-12-31T23:50:22.5000000+00:00', inputs['b10_last_verifier_completed_utc'])

    def test_b10_final_no_verifier_fallback_keeps_whole_second_producer_time(self):
        instance = self.final_lifecycle(no_verifiers=True)
        state = instance.state()
        for entry in state['b10_lifecycle']['producers']:
            entry['finished_utc'] = '2025-12-31T23:49:53.0000000+00:00'
        instance.save_state(state)
        with self.mocked():
            self.assertEqual(None, instance.b10_prepare_final_sweep(1000))
        inputs = instance.read('phase.json')['b10_lifecycle_inputs']
        self.assertEqual('2025-12-31T23:49:53.0000000+00:00', inputs['b10_last_loadgen_terminated_utc'])
        self.assertEqual(inputs['b10_last_loadgen_terminated_utc'], inputs['b10_last_verifier_completed_utc'])

    def test_b10_second_upper_bound_tests_ticks_not_text(self):
        whole = phase.Phase.b10_utc('2026-11-14T20:50:21.0000000+00:00')[1]
        for value in ('2026-11-14T20:50:21Z', '2026-11-14T20:50:21+00:00', '2026-11-14T20:50:21.0000000+00:00'):
            self.assertEqual(('2026-11-14T20:50:21.9999999+00:00', whole + 9_999_999),
                             phase.Phase.b10_second_upper_bound(value), value)
        self.assertEqual(('2026-11-14T20:50:21.0000001+00:00', whole + 1),
                         phase.Phase.b10_second_upper_bound('2026-11-14T20:50:21.0000001Z'))
        with self.assertRaises(ValueError):
            phase.Phase.b10_second_upper_bound('2026-11-14T20:50:21.5+01:00')

    def test_b10_runs_twenty_ordered_modes_then_repeat_free_capture_and_sweep(self):
        try:
            from .test_b10_scientific import prepare_scientific
        except ImportError:
            from test_b10_scientific import prepare_scientific
        for selected in ('C0', 'C1'):
            with self.subTest(selected=selected):
                self.fake = ScriptedCommands()
                prepare_scientific(self, selected)
                with patch.object(phase.time, 'time', return_value=1_893_456_120), \
                        patch.object(phase.Phase, 'run', autospec=True, side_effect=self.scientific_command):
                    self.assertEqual(0, self.main('run-repeats'))
                    self.assertEqual(0, self.main('judge'))
                modes = phase.MODES if selected == 'C0' else (
                    'start-line', 'loadgen', 'loadgen-restart', 'loadgen-successor', 'b10-abrupt-verify')
                self.assertEqual([(repeat, mode) for repeat in phase.SLOTS for mode in modes]
                                 + [(None, mode) for mode in ('b10-sweep-line', 'b10-final-sweep', 'judge')],
                                 [(r['repeat'], r['mode']) for r in self.records()])
                self.assertEqual(len(phase.SLOTS) * len(modes) + 3, len(self.records()))
                state = phase.Phase().state()['b10_lifecycle']
                self.assertEqual((5 if selected == 'C0' else 15, 5, []),
                                 (len(state['producers']), len(state['verifiers']), state['gaps']))
                self.assertTrue(all(item['exit_code'] == 1 for item in state['producers']))

    def test_b10_nonfinal_verifier_failure_is_retained_and_later_slots_run(self):
        self.prepare_b10()
        self.fake.responses[self.wait('verify')] = (1, '')
        with self.mocked():
            self.assertEqual(0, self.main('run-repeats'))
        self.assertEqual('failed', self.records()[3]['outcome'])
        self.assertEqual('complete', self.records()[19]['outcome'])
        self.assertEqual(22, len(self.records()))

    def test_b10_missing_first_termination_blocks_second_without_exit_success_gate(self):
        self.prepare_b10()
        self.b10_pod_mutator = lambda pod, values: pod['status']['containerStatuses'][0]['state'].clear() if values['repeat'] == 1 and values['mode'] == 'loadgen' else None
        with self.mocked():
            self.assertEqual(1, self.main('run-repeats'))
        second = self.records()[2]
        self.assertEqual(('not_attempted', 'first_producer_termination_unavailable'), (second['outcome'], second['reason']))
        self.assertNotIn(self.wait('loadgen2'), [tuple(call[0]) for call in self.fake.calls])
        self.assertIn(self.delete('loadgen'), [tuple(call[0]) for call in self.fake.calls])
        self.assertEqual(('not_attempted', 'lifecycle_evidence_gap'), (self.records()[20]['outcome'], self.records()[20]['reason']))
        self.assertEqual('complete', self.records()[21]['outcome'])
        self.assertFalse((self.private / f"values-{self.name('b10-sweep-line', None)}.json").exists())

    def test_b10_unknown_live_pod_stops_every_subsequent_launch(self):
        self.prepare_b10()
        self.fake.responses[self.wait('loadgen')] = (124, '')
        self.fake.responses[self.confirm('loadgen')] = (0, '{"items": [{}]}')
        with self.mocked():
            self.assertEqual(1, self.main('run-repeats'))
            self.assertEqual(1, self.main('judge'))
        self.assertEqual(2, sum(call[0][0] == 'helm' for call in self.fake.calls))
        self.assertEqual(23, len(self.records()))
        self.assertTrue(phase.Phase().state()['safety_stop'])
        self.assertTrue(all(record['reason'] == 'safety_stop' for record in self.records()[2:]))

    def test_b10_uses_actual_pod_time_and_latest_receipt_time(self):
        self.prepare_b10()
        self.b10_pod_mutator = lambda pod, values: pod['status']['containerStatuses'][0]['state']['terminated'].update(
            finishedAt='2026-01-01T00:00:02.1234567Z' if values['repeat'] == 5 else '2026-01-01T00:00:00Z')
        name = f'{self.run_id}/C0/r2/verify-completion.json'
        receipt = json.loads(self.fake.blobs[name])
        receipt['completed_utc'] = '2026-01-01T00:00:03.0000000+00:00'
        self.fake.blobs[name] = json.dumps(receipt).encode()
        with self.mocked():
            self.assertEqual(0, self.main('run-repeats'))
        runtime = phase.Phase().values('b10-sweep-line', None)['runtime']
        self.assertEqual('2026-01-01T00:00:02.1234567+00:00', runtime['b10_last_loadgen_terminated_utc'])
        self.assertEqual('2026-01-01T00:00:03.0000000+00:00', runtime['b10_last_verifier_completed_utc'])
        self.assertAlmostEqual(62.1234567, sum(self.delays), places=5)

    def test_b10_settle_boundary_waits_only_remaining_time(self):
        for elapsed, delay in ((59.999, .001), (60, 0), (60.001, 0)):
            with self.subTest(elapsed=elapsed):
                self.fake = ScriptedCommands()
                self.prepare_b10()
                self.wall += elapsed
                self.delays.clear()
                with self.mocked():
                    self.assertEqual(0, self.main('run-repeats'))
                self.assertAlmostEqual(delay, sum(self.delays), places=5)

    def test_b10_lifecycle_rejects_missing_malformed_and_wrong_binding_receipts(self):
        cases = [('completed_utc', None), ('completed_utc', 'not-a-time'),
                 ('completed_utc', '2026-01-01T00:00:00+01:00'), ('cleanup_completed', False),
                 ('schema_version', True), ('repeat', True), ('run_id', 'other'), ('source_commit', 'b' * 40),
                 ('job_name', 'other'), ('phase', 'C1'), ('configuration_id', 'C1'), ('scenario_id', 'B04'),
                 ('identity', None), ('started_utc', '2026-01-01T00:01:00Z')]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                self.fake = ScriptedCommands()
                self.prepare_b10()
                name = f'{self.run_id}/C0/r1/verify-completion.json'
                receipt = json.loads(self.fake.blobs[name])
                receipt[key] = value
                self.fake.blobs[name] = json.dumps(receipt).encode()
                with self.mocked():
                    self.assertEqual(1, self.main('run-repeats'))
                self.assertEqual('lifecycle_evidence_gap', self.records()[20]['reason'])
                self.assertEqual(1, len(phase.Phase().state()['b10_lifecycle']['gaps']))

    def test_b10_pod_identity_and_source_cannot_supply_lifecycle_time(self):
        for mutation in (lambda p: p['metadata']['ownerReferences'][0].update(name='other'),
                         lambda p: p['spec']['containers'][0]['env'][0].update(value='b' * 40),
                         lambda p: p['status']['containerStatuses'][0]['state']['terminated'].update(finishedAt='bad')):
            with self.subTest(mutation=mutation):
                self.fake = ScriptedCommands()
                self.prepare_b10()
                self.b10_pod_mutator = lambda pod, values: mutation(pod) if values['repeat'] == 1 else None
                with self.mocked():
                    self.assertEqual(1, self.main('run-repeats'))
                self.assertEqual('not_attempted', self.records()[2]['outcome'])

    def test_b10_shared_deadline_stops_second_capture_sweep_and_judge(self):
        for last_mode in ('loadgen', 'verify', 'b10-sweep-line', 'b10-sweep'):
            with self.subTest(last_mode=last_mode):
                self.fake = ScriptedCommands()
                self.prepare_b10()
                original = self.fake.collect_hook
                def exhaust(instance, job, values):
                    original(instance, job, values)
                    if values['mode'] == last_mode and (values.get('repeat') in (None, 1) if last_mode == 'loadgen' else values.get('repeat') in (None, 5)):
                        self.clock = 18100
                self.fake.collect_hook = exhaust
                with self.mocked():
                    self.assertEqual(1 if last_mode != 'b10-sweep' else 0, self.main('run-repeats'))
                    self.assertEqual(1, self.main('judge'))
                self.assertEqual(23, len(self.records()))
                if last_mode == 'loadgen':
                    self.assertEqual('not_attempted', self.records()[2]['outcome'])
                self.assertEqual('orchestration_deadline', self.records()[-1]['reason'])
                self.assertEqual('not_attempted', self.records()[-1]['outcome'])
                clock = phase.Phase().read('phase.json')['b10_clock']
                self.assertEqual(18000, clock['deadline'] - clock['started'])

    def test_b10_judge_fails_closed_with_missing_or_wrong_clock(self):
        for mutation in (None, {'boot_id': 'other'}, {'run_id': 'other'}, {'source_commit': 'other'}, {'deadline': float('inf')}):
            with self.subTest(mutation=mutation):
                self.prepare_b10()
                if mutation is not None:
                    phase.Phase().b10_deadline(start=True)
                    document = phase.Phase().read('phase.json')
                    document['b10_clock'].update(mutation)
                    # strict JSON correctly rejects nonfinite values; use a finite invalid deadline here.
                    if mutation.get('deadline') == float('inf'):
                        document['b10_clock']['deadline'] = 999999
                    phase.write_json(self.private / 'phase.json', document)
                with self.mocked():
                    before = len(self.fake.calls)
                    self.assertEqual(1, self.main('judge'))
                self.assertEqual(before, len(self.fake.calls))
                self.assertEqual('orchestration_deadline', self.records()[-1]['reason'])

    def test_b10_receipt_missing_or_over_capacity_records_gap_without_retry(self):
        for size in (None, 65535, 65536, 65537):
            with self.subTest(content_length=size):
                self.fake = ScriptedCommands()
                self.prepare_b10()
                name = f'{self.run_id}/C0/r3/verify-completion.json'
                if size is None:
                    del self.fake.blobs[name]
                else:
                    self.fake.blobs[name] += b' ' * (size - len(self.fake.blobs[name]))
                rejected = size is None or size > 65536
                with self.mocked():
                    self.assertEqual(int(rejected), self.main('run-repeats'))
                if rejected:
                    self.assertEqual('lifecycle_evidence_gap', self.records()[20]['reason'])
                else:
                    self.assertEqual('complete', self.records()[20]['outcome'])
                shows = [call for call in self.fake.calls if call[0][:4] == ['az', 'storage', 'blob', 'show']]
                self.assertEqual(5, len(shows))
                self.assertEqual(1, sum(call[0][call[0].index('--name') + 1] == name for call in shows))
                self.assertEqual('complete', self.records()[21]['outcome'])

    def test_b10_lifecycle_budget_is_shared_across_all_fifteen_observations(self):
        self.prepare_b10()
        observe = phase.Phase.b10_pod_termination
        download = phase.Phase.download_blob
        deadlines = []
        def costly_observation(instance, record):
            result = observe(instance, record)
            self.clock += 2
            return result
        def costly_lookup(instance, name, target, maximum, deadline, container='verifier'):
            deadlines.append(deadline)
            self.assertEqual(65536, maximum)
            result = download(instance, name, target, maximum, deadline, container)
            self.clock += 25
            return result
        with self.mocked(), patch.object(phase.Phase, 'b10_pod_termination', autospec=True, side_effect=costly_observation) as pods, \
                patch.object(phase.Phase, 'download_blob', autospec=True, side_effect=costly_lookup) as receipts:
            self.assertEqual(1, self.main('run-repeats'))
        self.assertEqual(10, pods.call_count)
        self.assertEqual(4, receipts.call_count)
        self.assertEqual([220.0] * 4, deadlines)
        self.assertEqual(1, len(phase.Phase().state()['b10_lifecycle']['gaps']))
        self.assertEqual('lifecycle_evidence_gap', self.records()[20]['reason'])

    def test_b10_phase_worker_failures_preserve_sweep_and_separate_judge(self):
        for failed_mode in ('b10-sweep-line', 'b10-sweep'):
            with self.subTest(failed_mode=failed_mode):
                self.fake = ScriptedCommands()
                self.prepare_b10()
                job = self.name(failed_mode, None)
                args = ('helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(self.private / f'values-{job}.json'))
                self.fake.responses[args] = (1, '')
                with self.mocked():
                    self.assertEqual(1, self.main('run-repeats'))
                    self.assertEqual(0, self.main('judge'))
                self.assertEqual('render_failed', self.records()[20 if failed_mode == 'b10-sweep-line' else 21]['outcome'])
                self.assertEqual('complete', self.records()[-1]['outcome'])
                if failed_mode == 'b10-sweep-line':
                    self.assertEqual('complete', self.records()[21]['outcome'])

    def test_b10_all_command_types_and_sleep_obey_remaining_deadline(self):
        self.prepare_b10()
        instance = phase.Phase()
        instance.command_deadline = 120
        with patch.object(phase.subprocess, 'call', return_value=0) as invoke:
            for args in (['helm', 'template'], ['kubectl', 'apply'], ['bash', 'wait-job'], ['bash', 'collect-job'],
                         ['kubectl', 'delete'], ['kubectl', 'get', 'pods'], ['az', 'storage', 'blob', 'show'],
                         ['az', 'storage', 'blob', 'download']):
                self.assertEqual(0, instance.run(args, 1200))
                self.assertEqual('15', invoke.call_args[0][0][2])
            self.clock = 115
            before = invoke.call_count
            self.assertEqual(124, instance.run(['helm', 'template'], 120))
            self.assertEqual(before, invoke.call_count)
        self.clock = 100
        self.fake.collect_hook_original = self.fake.collect_hook
        def almost_exhaust(instance, job, values):
            self.fake.collect_hook_original(instance, job, values)
            if values['mode'] == 'verify' and values['repeat'] == 5:
                self.clock = 18090
        self.fake.collect_hook = almost_exhaust
        def advance_sleep(seconds):
            self.delays.append(seconds)
            self.clock += seconds
        with self.mocked(), patch.object(phase.Phase, 'sleep', side_effect=advance_sleep):
            self.assertEqual(1, self.main('run-repeats'))
        self.assertEqual([5.0], self.delays)
        self.assertEqual('orchestration_deadline', self.records()[20]['reason'])

    def test_b10_phase_values_render_the_actual_chart(self):
        for selected in ('C0', 'C1'):
            self.prepare_b10(selected)
            document = phase.Phase().read('phase.json')
            document['b10_lifecycle_inputs'] = {
                'b10_last_loadgen_terminated_utc': '2026-01-01T00:00:00.0000000+00:00',
                'b10_last_verifier_completed_utc': '2026-01-01T00:00:00.0000000+00:00'}
            phase.write_json(self.private / 'phase.json', document)
            instance = phase.Phase()
            for mode in (*phase.B10_MODES, *phase.B10_PHASE_MODES, 'judge'):
                with self.subTest(selected=selected, mode=mode):
                    repeat = 1 if mode in phase.B10_MODES else None
                    self.assertEqual(DEADLINES[mode], instance.render(mode, repeat))
                    text = (self.private / f'rendered-{self.name(mode, repeat)}.yaml').read_text()
                    if mode == 'b10-sweep-line':
                        self.assertIn('Verifier__B10LastLoadgenTerminatedUtc', text)
                        self.assertIn('Verifier__B10LastVerifierCompletedUtc', text)
                    if mode in (*phase.B10_PHASE_MODES, 'judge'):
                        self.assertIn('Verifier__B10SettleIntervalMilliseconds', text)

    def test_b10_candidate_retrieval_uses_stored_deadline_and_cleanup_remains_available(self):
        self.prepare_b10()
        phase.Phase().b10_deadline(start=True)
        self.fake.download = json.dumps({**self.candidate(None), 'scenario_id': 'B10'}).encode()
        original = self.fake
        observed_deadlines = []
        def bounded_commands(instance, *args, **options):
            observed_deadlines.append(instance.command_deadline)
            return original(instance, *args, **options)
        with patch.object(phase.Phase, 'run', autospec=True, side_effect=bounded_commands):
            self.assertEqual(0, self.main('candidate'))
        self.assertEqual([18100, 18100], observed_deadlines)
        self.clock = 18100
        (self.candidate_dir / 'candidate.json.partial').write_text('stale')
        self.output_file.write_text('')
        before = len(self.fake.calls)
        with self.mocked():
            self.assertEqual(1, self.main('candidate'))
            self.assertEqual(before, len(self.fake.calls))
            self.assertEqual(0, self.main('delete-workload'))
        self.assertFalse((self.candidate_dir / 'candidate.json').exists())
        self.assertFalse((self.candidate_dir / 'candidate.json.partial').exists())
        self.assertEqual('full_allowed=false\n', self.output_file.read_text())
        self.assertEqual('orchestration_deadline', phase.Phase().state()['b10_candidate_gap'])
        instance = phase.Phase()
        instance.command_deadline = 18110
        with patch.object(phase.time, 'sleep') as sleep:
            instance.sleep(100)
            sleep.assert_called_once_with(5)
            self.clock = 18105
            instance.sleep(100)
            sleep.assert_called_once_with(5)

    def test_ledger_batch_selection(self):
        os.environ.update(PARCHWELL_SCENARIO='ledger-batch', PARCHWELL_RUN_KIND='smoke', PARCHWELL_BATCH_ITEMS='all')
        self.assertEqual(0, self.main('validate-batch'))
        self.assertEqual(2, self.main('validate-scenario'))
        with patch.dict(os.environ, {'PARCHWELL_RUN_KIND': 'batch'}):
            self.assertEqual(0, self.main('validate-batch'))
        for name, value in (('PARCHWELL_RUN_KIND', 'full'), ('PARCHWELL_BATCH_ITEMS', 'B06'), ('PARCHWELL_BATCH_ITEMS', 'B06,B07'),
                            ('PARCHWELL_CAPTURE_AUTHENTICATION_METADATA', 'true'), ('PARCHWELL_TEST_HANDLER_REFRESH_PATH', 'true'),
                            ('PARCHWELL_TEST_NATIVE_AUTHENTICATION', 'true')):
            with self.subTest(name=name, value=value), patch.dict(os.environ, {name: value}):
                stderr = io.StringIO()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                    self.assertEqual(2, phase.main(['validate-batch']))
                self.assertEqual('unsupported ledger batch selection', stderr.getvalue().strip())

    def test_prepare_ledger_batch(self):
        self.prepare_ledger()
        self.assertEqual({'scenario': 'ledger-batch', 'phase': 'ledger-batch', 'configuration': None, 'run_id': LEDGER_RUN,
                          'source_commit': SHA, 'evidence_archive': PERSISTENT['evidence_archive']['value'], 'run_kind': 'smoke', 'items': ['B06', 'B07'], 'images': json.loads((self.private / 'phase.json').read_text())['images']},
                         json.loads((self.private / 'phase.json').read_text()))

    def test_prepare_ledger_batch_rejects_long_worker_run(self):
        os.environ.update(PARCHWELL_SCENARIO='ledger-batch', PARCHWELL_RUN_KIND='smoke', PARCHWELL_BATCH_ITEMS='all',
                          GITHUB_RUN_ID='4' * 19)
        self.assertEqual(2, self.main('prepare-batch'))
        self.assertEqual('', self.env_file.read_text())

    def test_ledger_smoke_runs_every_configuration_and_summarises(self):
        self.prepare_ledger()
        with self.mocked():
            self.assertEqual(0, self.main('single-action-seed'))
            self.assertEqual(0, self.main('run-single-action-batch'))
            self.assertEqual(0, self.main('delete-workload'))
        expected_jobs = [f'{LEDGER_RUN}-{item.lower()}-{configuration.lower()}-r1-{mode}'
                         for item, configuration in LEDGER_CONFIGURATIONS for mode in ('start-line', 'loadgen', 'verify')]
        self.assertEqual(expected_jobs, [call[0][3] for call in self.fake.calls if call[0][:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job']])
        values = json.loads((self.private / f'values-{LEDGER_RUN}-b06-c1-r1-loadgen.json').read_text())
        self.assertEqual(('B06', 'C1', f'{LEDGER_RUN}-b06', 'C1', 1, f'{LEDGER_RUN}-b06-c1-r1-loadgen'),
                         (values['scenario_id'], values['configuration_id'], values['runtime']['run_id'], values['runtime']['phase'],
                          values['runtime']['repeat'], values['runtime']['loadgen_job_name']))
        shows = [call[0] for call in self.fake.calls if call[0][:4] == ['az', 'storage', 'blob', 'show']]
        self.assertEqual(['ledger'] * 8, [args[args.index('--container-name') + 1] for args in shows])
        summary = json.loads((self.candidate_dir / 'B06-C0-smoke-summary.json').read_text())
        self.assertEqual({'schema_version': 1, 'item': 'B06', 'configuration': 'C0', 'repeat': 1, 'smoke_diagnostic': True,
                          'complete': True, 'reason': None,
                          'statistics': {'reports': 2, 'rows': [
                              {'ts': 1000, 'produce_requests': 5, 'batchcnt': {'document-events': {'cnt': 5, 'sum': 40, 'min': 1, 'max': 20, 'avg': 8, 'p50': 6}}},
                              {'ts': 2000, 'produce_requests': 11, 'batchcnt': {'document-events': {'cnt': 0, 'sum': 0, 'min': 0, 'max': 0, 'avg': 0, 'p50': 0}}}]},
                          'ledger': {'rows': 3, 'delivered': 2, 'latency_count': 2, 'latency_min_ms': 4.0, 'latency_p50_ms': 4.0,
                                     'latency_p95_ms': 9.5, 'latency_max_ms': 9.5}}, summary)
        self.assertEqual([{'item': item, 'configuration': configuration, 'complete': True, 'reason': None} for item, configuration in LEDGER_CONFIGURATIONS],
                         json.loads((self.artifacts / 'phase-status.json').read_text())['ledger_smoke'])
        delete = [call[0] for call in self.fake.calls if call[0][:2] == ['kubectl', 'delete']]
        self.assertEqual([['kubectl', 'delete', 'jobs', '-n', 'parchwell', '-l',
                           f'app.kubernetes.io/instance in ({LEDGER_RUN}-b06,{LEDGER_RUN}-b07)', '--ignore-not-found', '--wait=false', '--request-timeout=30s']], delete)

    def test_ledger_smoke_treats_wrong_shape_json_as_malformed_evidence(self):
        self.prepare_ledger()
        self.fake.blobs[f'{LEDGER_RUN}-b06/C0/r1/producer/{LEDGER_RUN}-b06-c0-r1-loadgen-pod/publication/statistics.jsonl'] = (
            json.dumps({'raw_json': '[]'}) + '\n').encode()
        self.fake.blobs[f'{LEDGER_RUN}-b07/C0/r1/producer/{LEDGER_RUN}-b07-c0-r1-loadgen-pod/publication/ledger.jsonl'] = b'[1]\n'
        with self.mocked():
            self.assertEqual(1, self.main('run-single-action-batch'))
        self.assertEqual([('B06', 'C0', False, 'malformed_evidence'), ('B06', 'C1', True, None),
                          ('B07', 'C0', False, 'malformed_evidence'), ('B07', 'C1', True, None)],
                         [(entry['item'], entry['configuration'], entry['complete'], entry['reason'])
                          for entry in json.loads((self.artifacts / 'phase-status.json').read_text())['ledger_smoke']])

    def test_ledger_smoke_records_gaps_and_continues(self):
        self.prepare_ledger()
        del self.fake.blobs[f'{LEDGER_RUN}-b07/C1/r1/producer/{LEDGER_RUN}-b07-c1-r1-loadgen-pod/publication/statistics.jsonl']
        self.fake.blobs[f'{LEDGER_RUN}-b06/C1/r1/producer/{LEDGER_RUN}-b06-c1-r1-loadgen-pod/publication/statistics.jsonl'] = (
            json.dumps({'raw_json': {'ts': 1}}) + '\n').encode()
        with self.mocked():
            self.assertEqual(1, self.main('run-single-action-batch'))
        self.assertEqual([('B06', 'C0', True, None), ('B06', 'C1', False, 'malformed_evidence'), ('B07', 'C0', True, None),
                          ('B07', 'C1', False, 'download_failed:statistics.jsonl')],
                         [(entry['item'], entry['configuration'], entry['complete'], entry['reason'])
                          for entry in json.loads((self.artifacts / 'phase-status.json').read_text())['ledger_smoke']])
        self.assertEqual(12, len([call for call in self.fake.calls if call[0][:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job']]))

    def ledger_candidate(self, item, configuration, **changes):
        return json.dumps({'schema_version': 1, 'synthetic': True, 'scenario_id': item,
                           'run_id': f'{LEDGER_RUN}-{item.lower()}', 'phase': configuration,
                           'configuration_id': configuration, 'source_commit': SHA, 'status': 'complete_valid',
                           'gate': None, 'image_digests': dict(DIGESTS),
                           'repeats': [{'repeat': n, 'status': 'complete_valid'} for n in range(1, 6)], **changes}).encode()

    def prepare_ledger_batch_candidates(self):
        self.prepare_ledger('batch')
        for item, configuration in LEDGER_CONFIGURATIONS:
            self.fake.blobs[f'{LEDGER_RUN}-{item.lower()}/{configuration}/candidate.json'] = self.ledger_candidate(item, configuration)

    def run_ledger_batch(self, code, *patches):
        with self.mocked(), patch.object(phase.Phase, 'boot_identity', return_value='00000000-0000-0000-0000-000000000000'), contextlib.ExitStack() as stack:
            for extra in patches:
                stack.enter_context(extra)
            self.assertEqual(0, self.main('single-action-seed'))
            self.assertEqual(code, self.main('run-single-action-batch'))
            self.assertEqual(0, self.main('delete-workload'))
        return [call[0][3] for call in self.fake.calls if call[0][:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job']]

    def ledger_gaps(self):
        return {path.name: json.loads(path.read_text())['reason'] for path in self.candidate_dir.glob('*-gap.json')}

    # The dispatch selection must survive preparation so it chooses the five-repeat path.
    def test_prepare_ledger_batch_records_batch_kind(self):
        self.prepare_ledger('batch')
        self.assertEqual({'scenario': 'ledger-batch', 'phase': 'ledger-batch', 'configuration': None, 'run_id': LEDGER_RUN,
                          'source_commit': SHA, 'evidence_archive': PERSISTENT['evidence_archive']['value'], 'run_kind': 'batch', 'items': ['B06', 'B07'], 'images': json.loads((self.private / 'phase.json').read_text())['images']},
                         json.loads((self.private / 'phase.json').read_text()))

    # Each configuration must publish a candidate after its own ordered repeats and judge.
    def test_ledger_batch_runs_five_repeats_and_a_judge_per_configuration(self):
        self.prepare_ledger_batch_candidates()
        jobs = self.run_ledger_batch(0)
        expected_jobs = []
        for item, configuration in LEDGER_CONFIGURATIONS:
            prefix = f'{LEDGER_RUN}-{item.lower()}-{configuration.lower()}'
            expected_jobs.extend(f'{prefix}-r{n}-{mode}' for n in range(1, 6) for mode in ('start-line', 'loadgen', 'verify'))
            expected_jobs.append(f'{prefix}-judge')
            self.assertEqual(self.ledger_candidate(item, configuration),
                             (self.candidate_dir / f'{item}-{configuration}-candidate.json').read_bytes())
        self.assertEqual(64, len(jobs))
        self.assertEqual(expected_jobs, jobs)
        values = json.loads((self.private / f'values-{LEDGER_RUN}-b07-c1-judge.json').read_text())
        self.assertEqual(('B07', 'C1', f'{LEDGER_RUN}-b07', 'C1', 'judge'),
                         (values['scenario_id'], values['configuration_id'], values['runtime']['run_id'],
                          values['runtime']['phase'], values['runtime']['mode']))
        self.assertNotIn('repeat', values['runtime'])
        self.assertNotIn('loadgen_job_name', values['runtime'])
        self.assertEqual([], list(self.candidate_dir.glob('*-smoke-summary.json')))
        self.assertEqual({}, self.ledger_gaps())
        self.assertEqual([{'item': item, 'configuration': configuration, 'accepted': True,
                           'candidate': f'{item}-{configuration}-candidate.json', 'judge_completion': None}
                          for item, configuration in LEDGER_CONFIGURATIONS],
                         json.loads((self.artifacts / 'phase-status.json').read_text())['candidates'])
        self.assertEqual('CLOCK_MONOTONIC', json.loads((self.private / 'phase.json').read_text())['batch_clock_source'])
        shows = [call[0] for call in self.fake.calls if call[0][:4] == ['az', 'storage', 'blob', 'show']]
        self.assertEqual(['verifier'] * 4, [args[args.index('--container-name') + 1] for args in shows])
        delete = [call[0] for call in self.fake.calls if call[0][:2] == ['kubectl', 'delete']]
        self.assertEqual([['kubectl', 'delete', 'jobs', '-n', 'parchwell', '-l',
                           f'app.kubernetes.io/instance in ({LEDGER_RUN}-b06,{LEDGER_RUN}-b07)', '--ignore-not-found', '--wait=false', '--request-timeout=30s']], delete)

    # A missing or misidentified candidate is a gap without suppressing later configurations.
    def test_ledger_batch_rejects_wrong_identity_and_continues(self):
        self.prepare_ledger_batch_candidates()
        self.fake.blobs[f'{LEDGER_RUN}-b06/C1/candidate.json'] = self.ledger_candidate('B06', 'C1', scenario_id='B07')
        del self.fake.blobs[f'{LEDGER_RUN}-b07/C0/candidate.json']
        self.assertEqual(64, len(self.run_ledger_batch(1)))
        self.assertEqual([('B06', 'C0', True), ('B06', 'C1', False), ('B07', 'C0', False), ('B07', 'C1', True)],
                         [(entry['item'], entry['configuration'], entry['accepted'])
                          for entry in json.loads((self.artifacts / 'phase-status.json').read_text())['candidates']])
        self.assertEqual({'B06-C1-gap.json': 'candidate_contract', 'B07-C0-gap.json': 'download_failed'}, self.ledger_gaps())
        for stem in ('B06-C1', 'B07-C0'):
            self.assertFalse((self.candidate_dir / f'{stem}-candidate.json').exists())

    # The admission cap records every skipped configuration without starting its Jobs.
    def test_ledger_batch_skips_configurations_past_the_admission_cap(self):
        self.prepare_ledger_batch_candidates()
        jobs = self.run_ledger_batch(1, patch.object(phase.Phase, 'admission_allowed', side_effect=[True, True, False, False]))
        self.assertEqual(32, len(jobs))
        self.assertTrue(all(job.startswith(f'{LEDGER_RUN}-b06-') for job in jobs))
        self.assertEqual({'B07-C0-gap.json': 'start_cap', 'B07-C1-gap.json': 'start_cap'}, self.ledger_gaps())

    # The separate orchestration module shares the phase's caps and repeat contract.
    def test_ledger_batch_constants_match_phase(self):
        spec = importlib.util.spec_from_file_location('ledger_batch_constants', REPO / 'infra/scripts/phase/ledger_batch.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual((phase.BATCH_START_CAP, phase.CANDIDATE_MAXIMUM, phase.SLOTS, phase.BAD_OUTCOMES),
                         (module.ADMISSION_SECONDS, module.CANDIDATE_MAXIMUM, module.SLOTS, set(module.BAD_OUTCOMES)))

    def mocked(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=self.delays.append))
        return stack

    def records(self):
        return json.loads((self.artifacts / 'phase-status.json').read_text())['modes']

    def name(self, mode, repeat=1):
        return phase.job_name(self.run_id, self.selected, mode, repeat)

    def wait(self, mode, repeat=1):
        return ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', self.name(mode, repeat), str(DEADLINES[mode]))

    def collect(self, mode, repeat=1):
        return ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job', self.name(mode, repeat))

    def delete(self, mode, repeat=1):
        return ('kubectl', 'delete', 'job', self.name(mode, repeat), '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground', '--wait=true', '--timeout=90s', '--request-timeout=30s')

    def confirm(self, mode, repeat=1):
        return ('kubectl', 'get', 'pods', '-n', 'parchwell', '-l', f'job-name={self.name(mode, repeat)}', '-o', 'json', '--request-timeout=30s')

    def candidate(self, gate='pass'):
        return {'schema_version': 1, 'synthetic': True, 'scenario_id': 'A01', 'run_id': self.run_id, 'phase': self.selected, 'configuration_id': 'C3' if self.selected == 'C3' else 'C0', 'source_commit': SHA, 'status': 'complete_valid', 'gate': gate, 'image_digests': dict(DIGESTS), 'repeats': [{'repeat': n, 'status': 'complete_valid'} for n in range(1, 6)]}

    def test_producer_subject_values_need_the_scenario_the_mode_and_both_keys(self):
        """S3 of plan k03-producer-smoke: every other combination raises before any command runs; the valid one reaches the runtime values."""
        private, artifacts = self.root / 'private', self.root / 'artifacts'
        private.mkdir()
        artifacts.mkdir()
        digest = 'sha256:' + '1' * 64
        accounts = {role: {'name': role, 'client_id': 'client', 'subject': 'subject'} for role in ('loadgen', 'verifier')}
        documents = {
            'phase.json': {'phase': 'C0', 'configuration': 'C0', 'run_id': 'k03p-1-1', 'source_commit': SHA,
                           'images': {worker: {'reference': f'registry.invalid/{worker}@{digest}'} for worker in ('loadgen', 'verifier')}},
            'ephemeral-output.json': {'eventhubs': {}, 'blob': {}, 'private_endpoint_ips': {'eventhubs': '10.0.0.1', 'blob': '10.0.0.2'}},
            'persistent-output.json': {'application_insights_connection_string': 'synthetic'},
            'cluster-output.json': {'workload_identity': {'service_accounts': accounts}}}
        subject = {'memory_limit_mib': 512, 'stall_mode': 'from_start'}
        os.environ.update(PARCHWELL_PRIVATE_DIRECTORY=str(private), PARCHWELL_ARTIFACT_DIRECTORY=str(artifacts))

        def instance(scenario):
            for name, document in documents.items():
                (private / name).write_text(json.dumps({**document, 'scenario': scenario} if name == 'phase.json' else document))
            found = phase.Phase()
            found.run = lambda *args, **options: self.fail('a command ran')
            return found

        self.assertEqual(subject, instance('K03-producer').values('producer-subject', 1, producer_subject=subject)['runtime']['producer_subject'])
        self.assertNotIn('producer_subject', instance('K03-producer').values('loadgen', 1)['runtime'])
        for scenario, mode, given in (('K03-producer', 'loadgen', subject), ('K03', 'producer-subject', subject),
                                      ('K03', 'loadgen', subject), ('K03-producer', 'producer-subject', None),
                                      ('K03-producer', 'producer-subject', {'memory_limit_mib': 512}),
                                      ('K03-producer', 'producer-subject', {**subject, 'extra': 1})):
            with self.subTest(scenario=scenario, mode=mode, given=given):
                with self.assertRaisesRegex(phase.Failure, 'producer_subject_unsupported'):
                    instance(scenario).render(mode, 1, producer_subject=given)

    def test_producer_subject_values_of_each_scenario(self):
        private, artifacts = self.root / 'private', self.root / 'artifacts'
        private.mkdir()
        artifacts.mkdir()
        digest = 'sha256:' + '1' * 64
        accounts = {role: {'name': role, 'client_id': 'client', 'subject': 'subject'} for role in ('loadgen', 'verifier')}
        documents = {
            'phase.json': {'phase': 'C0', 'configuration': 'C0', 'run_id': 'k03h-1-1', 'source_commit': SHA,
                           'images': {worker: {'reference': f'registry.invalid/{worker}@{digest}'} for worker in ('loadgen', 'verifier')}},
            'ephemeral-output.json': {'eventhubs': {}, 'blob': {}, 'private_endpoint_ips': {'eventhubs': '10.0.0.1', 'blob': '10.0.0.2'}},
            'persistent-output.json': {'application_insights_connection_string': 'synthetic'},
            'cluster-output.json': {'workload_identity': {'service_accounts': accounts}}}
        producer = {'memory_limit_mib': 512, 'stall_mode': 'after_warmup'}
        heap = {**producer, 'queue_limit_kbytes': 212992, 'heap_limit_percent': 46}
        os.environ.update(PARCHWELL_PRIVATE_DIRECTORY=str(private), PARCHWELL_ARTIFACT_DIRECTORY=str(artifacts))

        def instance(scenario):
            for name, document in documents.items():
                (private / name).write_text(json.dumps({**document, 'scenario': scenario} if name == 'phase.json' else document))
            found = phase.Phase()
            found.run = lambda *args, **options: self.fail('a command ran')
            return found

        def values(scenario, given):
            return instance(scenario).values('producer-subject', 1, producer_subject=given)['runtime']['producer_subject']

        self.assertEqual(producer, values('K03-producer', producer))
        self.assertEqual(heap, values('K03-heap-limit', heap))
        self.assertEqual({**producer, 'queue_limit_kbytes': 212992}, values('K03-heap-limit', {**heap, 'heap_limit_percent': None}))
        for scenario, mode, given in (('K03-producer', 'producer-subject', heap), ('K03-heap-limit', 'producer-subject', producer),
                                      ('K03-heap-limit', 'producer-subject', {**heap, 'extra': 1}),
                                      ('K03-heap-limit', 'producer-subject', None), ('K03-heap-limit', 'loadgen', heap),
                                      ('K03', 'producer-subject', heap)):
            with self.subTest(scenario=scenario, mode=mode, given=given):
                with self.assertRaisesRegex(phase.Failure, 'producer_subject_unsupported'):
                    instance(scenario).render(mode, 1, producer_subject=given)
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['K03-heap-limit'])
        smoke_commands = phase._REGISTRY.smoke_commands()
        for command in ('prepare', 'run', 'collect', 'cleanup'):
            self.assertIn(f'{command}-k03-heap-cluster-trial', smoke_commands)

    def test_producer_smoke_has_its_scenario_and_four_commands(self):
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['K03-producer'])
        smoke_commands = phase._REGISTRY.smoke_commands()
        for command in ('prepare', 'run', 'collect', 'cleanup'):
            self.assertIn(f'{command}-k03-producer-smoke', smoke_commands)

    def test_names(self):
        self.assertEqual('a01-1-1-c0-r1-loadgen', phase.job_name('a01-1-1', 'C0', 'loadgen', 1))
        self.assertEqual('a01-1-1-probe-r5-verify', phase.job_name('a01-1-1', 'probe', 'verify', 5))
        self.assertEqual('a01-1-1-c3-judge', phase.job_name('a01-1-1', 'C3', 'judge'))
        self.assertEqual('a01-1-1/C3/candidate.json', phase.candidate_blob('a01-1-1', 'C3'))

    def test_validate_scenario_allowlist(self):
        for selected in ('A01', 'B04'):
            with self.subTest(scenario=selected), patch.dict(os.environ, {'PARCHWELL_SCENARIO': selected}):
                self.assertEqual(0, self.main('validate-scenario'))
        for selected in ('A02', 'b04', ''):
            with self.subTest(scenario=selected), patch.dict(os.environ, {'PARCHWELL_SCENARIO': selected}):
                self.assertEqual(2, self.main('validate-scenario'))
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(0, self.main('validate-scenario'))

    def test_allow_images_requires_both_immutable_digests(self):
        cases = [(DIGESTS['loadgen'], DIGESTS['verifier'], True)]
        invalid = [None, '', 'sha256:bad', 'sha256:' + 'a' * 63]
        cases.extend((value, DIGESTS['verifier'], False) for value in invalid)
        cases.extend((DIGESTS['loadgen'], value, False) for value in invalid)
        for loadgen, verifier, allowed in cases:
            with self.subTest(loadgen=loadgen, verifier=verifier):
                self.output_file.write_text('')
                env = {'GITHUB_OUTPUT': str(self.output_file)}
                if loadgen is not None:
                    env['LOADGEN_DIGEST'] = loadgen
                if verifier is not None:
                    env['VERIFIER_DIGEST'] = verifier
                with patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(0, phase.main(['allow-images']))
                expected = 'workload=' + str(allowed).lower() + '\n'
                self.assertEqual(expected, output.getvalue())
                self.assertEqual(expected, self.output_file.read_text())

    def test_scenario_commands_reject_extra_arguments_without_output(self):
        for command in ('validate-scenario', 'allow-images', 'archive'):
            with self.subTest(command=command), contextlib.redirect_stdout(io.StringIO()) as output:
                self.output_file.write_text('')
                self.assertEqual(2, phase.main([command, 'extra']))
                self.assertEqual('', output.getvalue())
                self.assertEqual('', self.output_file.read_text())

    def test_prepare_probe(self):
        self.assertEqual(0, self.main('prepare', 'probe'))
        exported = dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())
        self.assertEqual('a01-40121134428-1', exported['PARCHWELL_RUN_ID'])
        self.assertEqual('A01', json.loads((Path(exported['PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())['scenario'])
        self.assertEqual({'PARCHWELL_PRIVATE_DIRECTORY', 'PARCHWELL_CANDIDATE_DIRECTORY', 'PARCHWELL_ARTIFACT_DIRECTORY', 'PARCHWELL_CLUSTER_BACKEND_CONFIG', 'PARCHWELL_CLUSTER_TFVARS_PATH', 'PARCHWELL_EPHEMERAL_BACKEND_CONFIG', 'PARCHWELL_EPHEMERAL_TFVARS_PATH', 'PARCHWELL_RUN_ID', 'KUBECONFIG', 'PARCHWELL_ARCHIVE_DIRECTORY', 'PARCHWELL_ARCHIVE_MANIFEST_DIRECTORY', 'PARCHWELL_ARCHIVE_MANIFEST_PATH'}, set(exported))
        directories = [Path(exported[key]) for key in ('PARCHWELL_PRIVATE_DIRECTORY', 'PARCHWELL_CANDIDATE_DIRECTORY', 'PARCHWELL_ARTIFACT_DIRECTORY')]
        self.assertEqual(3, len(set(directories)))
        for directory in directories:
            self.assertEqual(0o700, directory.stat().st_mode & 0o777)
            self.assertFalse(any(directory in other.parents for other in directories))
        for name in ('cluster_backend.hcl', 'cluster_tfvars.tfvars.json', 'ephemeral_backend.hcl', 'ephemeral_tfvars.tfvars.json', 'persistent-output.json'):
            self.assertEqual(0o600, (directories[0] / name).stat().st_mode & 0o777)
        self.assertEqual({'phase': 'probe', 'run_id': 'a01-40121134428-1', 'modes': [], 'candidate': None, 'safety_stop': False}, json.loads((directories[2] / 'phase-status.json').read_text()))

    def test_archive_deadline_is_start_plus_1800(self):
        module = phase.Phase().archive_module()
        calls = []
        module.execute = lambda *args, **kwargs: calls.append((args, kwargs)) or 0
        with patch.object(phase.Phase, 'archive_module', return_value=module), \
                patch.object(phase.time, 'monotonic', return_value=1000.0):
            phase.Phase().archive()
        self.assertEqual(1, len(calls))
        self.assertEqual(2800.0, calls[0][1]['deadline'])

    def test_archive_rejects_invalid_config_before_side_effects(self):
        invalid = [None, {}, {**PERSISTENT['evidence_archive']['value'], 'retention_days': True},
                   {**PERSISTENT['evidence_archive']['value'], 'blob_service_uri': 'https://archive123.blob.core.windows.net/?sig=secret'},
                   {**PERSISTENT['evidence_archive']['value'], 'container_id': 'other'}]
        for value in invalid:
            with self.subTest(value=value):
                os.environ['S_PERSISTENT_OUTPUTS'] = json.dumps({**PERSISTENT, 'evidence_archive': {'value': value}})
                before = set(self.root.iterdir())
                self.assertEqual(2, self.main('prepare', 'probe'))
                self.assertEqual(before, set(self.root.iterdir()))
                self.assertEqual('', self.env_file.read_text())

    def test_prepare_rejections(self):
        cases = [('c0', {}), ('probe', {'S_CLUSTER_BACKEND': ''}), ('probe', {'S_PERSISTENT_OUTPUTS': '{"acr": {}, "acr": {}}'}), ('probe', {'S_PERSISTENT_OUTPUTS': 'x' * 4194305}), ('probe', {'GITHUB_SHA': 'A' * 40}), ('probe', {'GITHUB_RUN_ID': '1' * 30}), ('probe', {'S_PERSISTENT_OUTPUTS': json.dumps({**PERSISTENT, 'acr': {'name': 'Parchwell', 'login_server': 'parchwellacr.azurecr.io'}})})]
        for selected, overrides in cases:
            with self.subTest(phase=selected, overrides=list(overrides)), patch.dict(os.environ, overrides):
                self.assertEqual(2, self.main('prepare', selected))
                self.assertEqual('', self.env_file.read_text())

    def test_prepare_b04_c0_and_c1(self):
        os.environ['PARCHWELL_SCENARIO'] = 'B04'
        for selected in ('C0', 'C1'):
            with self.subTest(phase=selected):
                self.env_file.write_text('')
                self.assertEqual(0, self.main('prepare', selected))
                exported = dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())
                os.environ.update(exported)
                private = Path(exported['PARCHWELL_PRIVATE_DIRECTORY'])
                state = json.loads((private / 'phase.json').read_text())
                self.assertEqual({'scenario': 'B04', 'phase': selected, 'configuration': selected,
                                  'run_id': f'b04-40121134428-1', 'source_commit': SHA, 'evidence_archive': PERSISTENT['evidence_archive']['value']}, state)
                self.assertEqual('B04', state['scenario'])
                self.assertEqual(selected, state['configuration'])
                self.assertEqual('b04-40121134428-1', state['run_id'])
                self.private = private
                self.artifacts = Path(exported['PARCHWELL_ARTIFACT_DIRECTORY'])
                self.candidate_dir = Path(exported['PARCHWELL_CANDIDATE_DIRECTORY'])
                state['images'] = {worker: {'digest': digest, 'reference': f'parchwellacr.azurecr.io/parchwell/{worker}@{digest}'} for worker, digest in DIGESTS.items()}
                (private / 'phase.json').write_text(json.dumps(state))
                (private / 'cluster-output.json').write_text(json.dumps({'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': ACCOUNTS}}}))
                (private / 'ephemeral-output.json').write_text(json.dumps(EPHEMERAL))
                values = phase.Phase().values('loadgen', 1)
                self.assertEqual('B04', values['scenario_id'])
                self.assertEqual(selected, values['configuration_id'])

    def test_prepare_b04_rejections(self):
        cases = [('B04', 'probe'), ('B04', 'C3'), ('A01', 'C1'), ('b04', 'C0')]
        for selected_scenario, selected_phase in cases:
            with self.subTest(scenario=selected_scenario, phase=selected_phase):
                self.env_file.write_text('')
                with patch.dict(os.environ, {'PARCHWELL_SCENARIO': selected_scenario}, clear=False):
                    if selected_scenario == 'A01':
                        os.environ.pop('PARCHWELL_SCENARIO', None)
                    self.assertEqual(2, self.main('prepare', selected_phase))
                self.assertEqual('', self.env_file.read_text())

    def test_b04_candidate_scenario_matches_phase(self):
        os.environ['PARCHWELL_SCENARIO'] = 'B04'
        self.prepare('C1')
        candidate = self.candidate(gate=None)
        candidate.update(scenario_id='B04', configuration_id='C1')
        content = json.dumps(candidate).encode()
        self.assertEqual(candidate, phase.Phase().check_candidate(content))
        candidate['scenario_id'] = 'A01'
        with self.assertRaises(phase.Failure):
            phase.Phase().check_candidate(json.dumps(candidate).encode())

    def test_v2_stop_rejects_case_variants_and_invalid_selection_before_private_or_azure_work(self):
        rejected = [('probe-batch-2', 'batch', 'b08'), ('probe-batch-2', 'batch', 'B08,e01'),
                    ('probe-batch-2', 'batch', 'F06,B08'), ('probe-batch-2', 'Batch', 'B08'),
                    ('probe-batch-2', 'smoke', 'ALL'), ('PROBE-BATCH-2', 'batch', 'B08')]
        rejected += [('probe-batch-3', kind, items) for kind in ('smoke', 'batch') for items in ('all', 'A05,D01')]
        for selected, kind, items in rejected:
            with self.subTest(selected=selected, kind=kind, items=items), patch.dict(os.environ,
                    PARCHWELL_SCENARIO=selected, PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items):
                before = set(self.root.iterdir())
                environment_before, output_before = self.env_file.read_bytes(), self.output_file.read_bytes()
                with patch.object(phase.Phase, 'run') as run:
                    self.assertEqual(2, self.main('prepare-stop'))
                    run.assert_not_called()
                self.assertEqual(before, set(self.root.iterdir()))
                self.assertEqual(environment_before, self.env_file.read_bytes())
                self.assertEqual(output_before, self.output_file.read_bytes())

    def test_probe_batch_3_stop_accepts_admitted_selection(self):
        with patch.dict(phase.probe_v2_module().BATCHES['probe-batch-3'], batch_3_rows('A05')):
            for kind, items in [(kind, items) for kind in ('smoke', 'batch') for items in ('A05', 'D01', 'D03', 'D01,D03')]:
                with self.subTest(kind=kind, items=items), patch.dict(os.environ, PARCHWELL_SCENARIO='probe-batch-3',
                                                                     PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items):
                    self.output_file.write_text('')
                    with patch.object(phase.Phase, 'run') as run:
                        self.assertEqual(0, self.main('prepare-stop'))
                        run.assert_not_called()
                    self.assertIn('private_directory=', self.output_file.read_text())

    def test_v2_stop_accepts_each_admitted_selector_independently_of_workload_failure(self):
        for kind, items in [('smoke', 'all'), *[('batch', v) for v in
                ('all', 'B08', 'E01', 'F06', 'B08,E01', 'B08,F06', 'E01,F06', 'B08,E01,F06')]]:
            with self.subTest(kind=kind, items=items), patch.dict(os.environ,
                    PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items):
                with patch.object(phase.Phase, 'run') as run:
                    self.assertEqual(0, self.main('prepare-stop'))
                    run.assert_not_called()
                self.assertIn('private_directory=', self.output_file.read_text())

    def test_handler_refresh_flag_requires_exact_tuple_before_prepare_or_stop_side_effects(self):
        valid = {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': 'smoke',
                 'PARCHWELL_BATCH_ITEMS': 'authentication-controls',
                 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'true',
                 'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'true'}
        with patch.dict(os.environ, valid):
            self.assertEqual(0, self.main('validate-batch'))
            with self.mocked():
                self.assertEqual(0, self.main('prepare-batch'))
                saved = json.loads((Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())[
                    'PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
                self.assertIs(True, saved['test_handler_refresh_path'])

        rejected = [
            {'PARCHWELL_SCENARIO': 'probe-batch', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all'},
            {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': 'batch', 'PARCHWELL_BATCH_ITEMS': 'F06'},
            {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all'},
            {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'authentication-controls', 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'false'},
            {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'authentication-controls'},
        ]
        for case in rejected:
            env = {**case, 'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'true'}
            with self.subTest(env=env), patch.dict(os.environ, env, clear=False):
                before = set(self.root.iterdir())
                self.env_file.write_text('')
                self.assertEqual(2, self.main('validate-batch') if env['PARCHWELL_SCENARIO'].startswith('probe-') else self.main('validate-scenario'))
                with patch.object(phase.Phase, 'run') as run:
                    self.assertEqual(2, self.main('prepare-stop'))
                    run.assert_not_called()
                self.assertEqual('', self.env_file.read_text())
                self.assertLessEqual(set(self.root.iterdir()), before | {self.env_file, self.output_file, self.summary_file})

    def test_handler_refresh_preparation_rejects_requested_vs_frozen_flag_mismatch_before_side_effects(self):
        env = {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': 'smoke',
               'PARCHWELL_BATCH_ITEMS': 'authentication-controls',
               'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'true',
               'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'true'}
        metadata = {'run_kind': 'smoke', 'items': ['F06'], 'probe_v2_selection': 'authentication-controls',
                    'capture_authentication_metadata': True, 'test_handler_refresh_path': False}
        with patch.dict(os.environ, env):
            before = set(self.root.iterdir())
            with self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                phase.Phase().prepare_shared('probe-batch-2', 'single-action', None, 'probe', **metadata)
            self.assertEqual('', self.env_file.read_text())
            self.assertEqual(before, set(self.root.iterdir()))

    def test_handler_refresh_parser_is_strict_and_old_absence_defaults_false(self):
        for value, expected in [(None, False), ('false', False), ('true', True)]:
            with self.subTest(value=value), patch.dict(os.environ, {}, clear=False):
                os.environ.pop('PARCHWELL_TEST_HANDLER_REFRESH_PATH', None)
                if value is not None:
                    os.environ['PARCHWELL_TEST_HANDLER_REFRESH_PATH'] = value
                self.assertIs(expected, phase.test_handler_refresh_path())
        for value in ('TRUE', 'True', 'yes', '', '1'):
            with self.subTest(value=value), patch.dict(os.environ, {'PARCHWELL_TEST_HANDLER_REFRESH_PATH': value}):
                with self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                    phase.test_handler_refresh_path()

    def test_native_authentication_flag_requires_exact_tuple_before_prepare_or_stop_side_effects(self):
        valid = {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': 'smoke',
                 'PARCHWELL_BATCH_ITEMS': 'authentication-controls',
                 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'true',
                 'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'false',
                 'PARCHWELL_TEST_NATIVE_AUTHENTICATION': 'true'}
        with patch.dict(os.environ, valid):
            self.assertEqual(0, self.main('validate-batch'))
            with self.mocked():
                self.assertEqual(0, self.main('prepare-batch'))
                saved = json.loads((Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())[
                    'PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
                self.assertIs(True, saved['test_native_authentication'])

        rejected = [
            {'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'true'},
            {'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'false'},
            {'PARCHWELL_BATCH_ITEMS': 'all'},
            {'PARCHWELL_RUN_KIND': 'batch'},
            {'PARCHWELL_SCENARIO': 'probe-batch', 'PARCHWELL_BATCH_ITEMS': 'all', 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'false'},
            {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'false'},
        ]
        for change in rejected:
            env = {**valid, **change}
            with self.subTest(env=env), patch.dict(os.environ, env, clear=False):
                before = set(self.root.iterdir())
                self.env_file.write_text('')
                self.assertEqual(2, self.main('validate-batch') if env['PARCHWELL_SCENARIO'].startswith('probe-') else self.main('validate-scenario'))
                with patch.object(phase.Phase, 'run') as run:
                    self.assertEqual(2, self.main('prepare-stop'))
                    run.assert_not_called()
                self.assertEqual('', self.env_file.read_text())
                self.assertLessEqual(set(self.root.iterdir()), before | {self.env_file, self.output_file, self.summary_file})

    def test_native_authentication_preparation_rejects_requested_vs_frozen_flag_mismatch_before_side_effects(self):
        env = {'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': 'smoke',
               'PARCHWELL_BATCH_ITEMS': 'authentication-controls',
               'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'true'}
        for requested, frozen in [('true', False), ('false', True)]:
            metadata = {'run_kind': 'smoke', 'items': ['F06'], 'probe_v2_selection': 'authentication-controls',
                        'capture_authentication_metadata': True, 'test_handler_refresh_path': False,
                        'test_native_authentication': frozen}
            with self.subTest(requested=requested, frozen=frozen), patch.dict(
                    os.environ, {**env, 'PARCHWELL_TEST_NATIVE_AUTHENTICATION': requested}):
                os.environ.pop('PARCHWELL_TEST_HANDLER_REFRESH_PATH', None)
                before = set(self.root.iterdir())
                with self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                    phase.Phase().prepare_shared('probe-batch-2', 'single-action', None, 'probe', **metadata)
                self.assertEqual('', self.env_file.read_text())
                self.assertEqual(before, set(self.root.iterdir()))

    def test_native_authentication_preparation_rejects_other_scenarios_before_side_effects(self):
        with patch.dict(os.environ, {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_TEST_NATIVE_AUTHENTICATION': 'true'}):
            os.environ.pop('PARCHWELL_CAPTURE_AUTHENTICATION_METADATA', None)
            os.environ.pop('PARCHWELL_TEST_HANDLER_REFRESH_PATH', None)
            before = set(self.root.iterdir())
            with self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                phase.Phase().prepare('probe')
            self.assertEqual('', self.env_file.read_text())
            self.assertEqual(before, set(self.root.iterdir()))

    def test_native_authentication_parser_is_strict_and_old_absence_defaults_false(self):
        for value, expected in [(None, False), ('false', False), ('true', True)]:
            with self.subTest(value=value), patch.dict(os.environ, {}, clear=False):
                os.environ.pop('PARCHWELL_TEST_NATIVE_AUTHENTICATION', None)
                if value is not None:
                    os.environ['PARCHWELL_TEST_NATIVE_AUTHENTICATION'] = value
                self.assertIs(expected, phase.test_native_authentication())
        for value in ('True', '1', ''):
            with self.subTest(value=value), patch.dict(os.environ, {'PARCHWELL_TEST_NATIVE_AUTHENTICATION': value}):
                with self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                    phase.test_native_authentication()

    def test_prepare_stop(self):
        env = {key: os.environ[key] for key in ('RUNNER_TEMP', 'GITHUB_ENV', 'GITHUB_OUTPUT', 'PARCHWELL_CLUSTER_RESOURCE_ID')}
        with patch.dict(os.environ, env, clear=True):
            self.assertEqual(0, self.main('prepare-stop'))
            directory = dict(line.split('=', 1) for line in self.output_file.read_text().splitlines())['private_directory']
            self.assertEqual(0o700, Path(directory).stat().st_mode & 0o777)
            os.environ['PARCHWELL_CLUSTER_RESOURCE_ID'] = 'invalid'
            self.assertEqual(2, self.main('prepare-stop'))

    def test_allow_c3(self):
        for probe, allowed, full, expected in [('success', 'true', 'success', 'true'), ('success', 'false', 'skipped', 'false'), ('failure', '', 'skipped', 'false'), ('success', 'true', 'failure', 'false')]:
            with self.subTest(probe=probe, allowed=allowed, full=full):
                self.output_file.write_text('')
                os.environ.update(PROBE_RESULT=probe, FULL_ALLOWED=allowed, FULL_C0_RESULT=full)
                self.assertEqual(0, self.main('allow-c3'))
                self.assertEqual(f'workload={expected}\n', self.output_file.read_text())

    def test_values_exact(self):
        self.prepare(run='a01-1-1')
        expected = {'scenario_id': 'A01', 'configuration_id': 'C0', 'runtime': {'run_id': 'a01-1-1', 'phase': 'C0', 'mode': 'loadgen', 'repeat': 1, 'loadgen_job_name': 'a01-1-1-c0-r1-loadgen', 'source_commit': SHA, 'loadgen_image': 'parchwellacr.azurecr.io/parchwell/loadgen@' + DIGESTS['loadgen'], 'verifier_image': 'parchwellacr.azurecr.io/parchwell/verifier@' + DIGESTS['verifier'], 'service_accounts': {'loadgen': ACCOUNTS['loadgen'], 'verifier': ACCOUNTS['verifier']}, 'eventhubs': EPHEMERAL['eventhubs']['value'], 'blob': EPHEMERAL['blob']['value'], 'eventhubs_ip': '10.0.0.4', 'blob_ip': '10.0.0.5', 'application_insights_connection_string': 'InstrumentationKey=00000000-0000-0000-0000-000000000001'}}
        self.assertEqual(expected, phase.Phase().values('loadgen', 1))
        judge = phase.Phase().values('judge', None)['runtime']
        self.assertNotIn('repeat', judge)
        self.assertNotIn('loadgen_job_name', judge)
        self.assertNotIn('enrichment-consumer', judge['service_accounts'])

    def test_run_repeats_happy(self):
        self.prepare()
        with self.mocked():
            self.assertEqual(0, self.main('run-repeats'))
        expected = []
        for repeat in range(1, 6):
            for mode in ('start-line', 'loadgen', 'verify'):
                name = self.name(mode, repeat)
                expected.extend([['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(self.private / f'values-{name}.json')], ['kubectl', 'apply', '-f', str(self.private / f'rendered-{name}.yaml'), '--request-timeout=30s'], list(self.wait(mode, repeat)), list(self.collect(mode, repeat))])
        self.assertEqual(expected, [call[0] for call in self.fake.calls])
        self.assertEqual([self.name(mode, repeat) for repeat in range(1, 6) for mode in ('start-line', 'loadgen', 'verify')], [record['job'] for record in self.records()])
        self.assertEqual(['complete'] * 15, [record['outcome'] for record in self.records()])

    def test_failed_mode_continues(self):
        for mode in ('start-line', 'loadgen', 'verify'):
            with self.subTest(mode=mode):
                self.prepare()
                self.fake = ScriptedCommands()
                self.fake.responses[self.wait(mode, 2)] = (1, '')
                with self.mocked():
                    self.assertEqual(0, self.main('run-repeats'))
                self.assertEqual(15, len(self.records()))
                self.assertEqual('failed', next(r for r in self.records() if r['job'] == self.name(mode, 2))['outcome'])

    def test_unknown_wait_deletes_then_continues(self):
        self.prepare()
        self.fake.responses[self.wait('loadgen')] = (124, '')
        with self.mocked():
            self.assertEqual(1, self.main('run-repeats'))
        calls = [tuple(c[0]) for c in self.fake.calls]
        index = calls.index(self.delete('loadgen'))
        self.assertEqual(self.confirm('loadgen'), calls[index + 1])
        self.assertEqual(15, len(self.records()))
        self.assertEqual('unknown', self.records()[1]['outcome'])

    def test_safety_stop(self):
        self.prepare()
        self.fake.responses[self.wait('loadgen')] = (124, '')
        self.fake.responses[self.confirm('loadgen')] = (0, '{"items": [{"metadata": {"name": "p"}}]}')
        with self.mocked():
            self.assertEqual(1, self.main('run-repeats'))
            before = len(self.fake.calls)
            self.assertEqual(1, self.main('judge'))
            self.assertEqual(before, len(self.fake.calls))
        self.assertEqual(['complete', 'unknown'] + ['not_attempted'] * 14, [r['outcome'] for r in self.records()])
        self.assertEqual(self.name('judge', None), self.records()[-1]['job'])
        self.assertEqual(2, sum(c[0][0] == 'helm' for c in self.fake.calls))

    def test_render_failures(self):
        for code, text in [(1, ''), (0, 'kind: Job\nkind: Job\n  name: "{name}"\n  activeDeadlineSeconds: 750\n'), (0, 'kind: Job\n  activeDeadlineSeconds: 750\n'), (0, 'kind: Job\n  name: "{name}"\n  activeDeadlineSeconds: 0\n')]:
            with self.subTest(code=code, text=text):
                self.prepare()
                self.fake = ScriptedCommands()
                name = self.name('verify', 3)
                args = ('helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(self.private / f'values-{name}.json'))
                self.fake.responses[args] = (code, text.format(name=name))
                with self.mocked():
                    self.assertEqual(1, self.main('run-repeats'))
                self.assertEqual(15, len(self.records()))
                self.assertEqual('render_failed', self.records()[8]['outcome'])
                self.assertFalse(any(c[0][:2] == ['kubectl', 'apply'] and name in c[0][3] for c in self.fake.calls))

    def test_apply_failure_deletes(self):
        self.prepare()
        args = ('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.name("start-line")}.yaml'), '--request-timeout=30s')
        self.fake.responses[args] = (1, '')
        with self.mocked():
            self.assertEqual(1, self.main('run-repeats'))
        calls = [tuple(c[0]) for c in self.fake.calls]
        self.assertNotIn(self.wait('start-line'), calls)
        self.assertIn(self.delete('start-line'), calls)
        self.assertIn(self.confirm('start-line'), calls)
        self.assertEqual(15, len(self.records()))
        self.assertEqual('apply_failed', self.records()[0]['outcome'])

    def test_collect_codes(self):
        self.prepare()
        self.fake.responses[self.collect('start-line')] = (1, '')
        with self.mocked():
            self.assertEqual(0, self.main('run-repeats'))
        self.assertTrue(self.records()[0]['collect_gap'])
        self.prepare()
        self.fake = ScriptedCommands()
        self.fake.responses[self.collect('start-line')] = (2, '')
        with self.mocked():
            self.assertEqual(1, self.main('run-repeats'))
        self.assertEqual('collect_error', self.records()[0]['outcome'])

    def test_judge_failed_is_recorded(self):
        self.prepare()
        self.fake.responses[self.wait('judge', None)] = (1, '')
        with self.mocked():
            self.assertEqual(0, self.main('judge'))
        self.assertEqual('failed', self.records()[0]['outcome'])

    def test_candidate_gates(self):
        for gate in ('pass', 'untestable_at_build_scale', 'inconclusive'):
            with self.subTest(gate=gate):
                self.prepare('probe')
                self.output_file.write_text('')
                self.fake.download = (json.dumps(self.candidate(gate), indent=2) + '\n').encode()
                with self.mocked():
                    self.assertEqual(0, self.main('candidate'))
                self.assertEqual(self.fake.download, (self.candidate_dir / 'candidate.json').read_bytes())
                self.assertEqual(f'full_allowed={str(gate == "pass").lower()}\n', self.output_file.read_text())

    def test_candidate_duplicate_observation_transports_exact_bytes_with_historical_omission(self):
        for recorded in (False, True):
            with self.subTest(recorded=recorded):
                self.prepare('probe')
                candidate = self.candidate()
                candidate['counts'] = {'ok': 5, 'loss': 0, 'phantom': 0, 'reported_failure': 0,
                                       'duplicate': 20, 'reorder': 0}
                for repeat in candidate['repeats']:
                    repeat['counts'] = {'ok': 1, 'loss': 0, 'phantom': 0, 'reported_failure': 0,
                                        'duplicate': 4, 'reorder': 0}
                    if recorded:
                        repeat['duplicate_breakdown'] = {'duplicate_same_attempt': 3,
                                                         'duplicate_different_attempt': 1}
                if recorded:
                    candidate['duplicate_breakdown'] = {'duplicate_same_attempt': 15,
                                                        'duplicate_different_attempt': 5}
                self.fake.download = (json.dumps(candidate, indent=2) + '\n').encode()
                with self.mocked():
                    self.assertEqual(0, self.main('candidate'))
                transported = (self.candidate_dir / 'candidate.json').read_bytes()
                self.assertEqual(self.fake.download, transported)
                self.assertEqual(candidate, json.loads(transported))
                self.assertEqual(recorded, 'duplicate_breakdown' in json.loads(transported))
                self.assertTrue(all(('duplicate_breakdown' in repeat) == recorded
                                    for repeat in json.loads(transported)['repeats']))

    def test_candidate_rejections(self):
        self.prepare('probe')
        base = self.candidate()
        cases = [('duplicate', b'{"a":1,"a":2}'), ('constant', b'{"a": NaN}')]
        for key, value in [('schema_version', True), ('schema_version', 2), ('synthetic', False), ('run_id', 'wrong'), ('phase', 'C3'), ('configuration_id', 'C3'), ('source_commit', 'f' * 40), ('image_digests', {**DIGESTS, 'loadgen': 'sha256:' + 'd' * 64}), ('image_digests', {**DIGESTS, 'extra': 'x'}), ('repeats', base['repeats'][:4]), ('repeats', [base['repeats'][i] for i in (0, 1, 2, 4, 3)]), ('status', 'complete')]:
            cases.append((key, json.dumps({**base, key: value}).encode()))
        cases.extend([('C0 gate', json.dumps({**base, 'phase': 'C0'}).encode()), ('oversize', b' ' * 16777217)])
        for label, content in cases:
            with self.subTest(case=label):
                self.output_file.write_text('')
                self.fake.download = content
                self.delays.clear()
                if label == 'C0 gate':
                    state = json.loads((self.private / 'phase.json').read_text())
                    state['phase'] = 'C0'
                    (self.private / 'phase.json').write_text(json.dumps(state))
                with self.mocked():
                    self.assertEqual(1, self.main('candidate'))
                self.assertEqual('full_allowed=false\n', self.output_file.read_text())
                self.assertFalse((self.candidate_dir / 'candidate.json').exists())
                self.assertEqual([], self.delays)

    def test_candidate_retry(self):
        self.prepare('probe')
        self.fake.download = json.dumps(self.candidate()).encode()
        self.fake.properties = [(1, '')]
        with self.mocked():
            self.assertEqual(0, self.main('candidate'))
        self.assertEqual([1], self.delays)

    def test_candidate_exhausted(self):
        self.prepare('probe')
        self.fake.download = json.dumps(self.candidate()).encode()
        self.fake.properties = [(0, json.dumps({'etag': 'synthetic', 'contentLength': len(self.fake.download) + 1}))] * 3
        with self.mocked():
            self.assertEqual(1, self.main('candidate'))
        self.assertEqual([1, 2], self.delays)
        self.assertFalse((self.candidate_dir / 'candidate.json').exists())
        self.fake.calls.clear()
        self.delays.clear()
        self.fake.properties = [(0, '{"etag": "synthetic", "contentLength": 16777217}')]
        with self.mocked():
            self.assertEqual(1, self.main('candidate'))
        self.assertEqual([], self.delays)
        self.assertFalse(any(c[0][:4] == ['az', 'storage', 'blob', 'download'] for c in self.fake.calls))

    def test_v2_image_readback_timeout_recovers_without_republishing(self):
        self.prepare('probe')
        state = phase.Phase().read('phase.json')
        state['scenario'] = 'probe-batch-2'
        state.pop('images')
        phase.write_json(self.private / 'phase.json', state)
        commands = self.root / 'commands'
        commands.mkdir()
        script = '''import json, os, sys, time
from pathlib import Path
root = Path(os.environ['IMAGE_FIXTURE_ROOT'])
name, args = Path(sys.argv[0]).name, sys.argv[1:]
with (root / 'image-calls.jsonl').open('a') as stream:
    stream.write(json.dumps([name, args]) + '\\n')
if name == 'az' and args[:3] == ['acr', 'repository', 'show']:
    verifier = 'parchwell/verifier' in args[args.index('--image') + 1]
    marker = root / 'first-verifier-read'
    if verifier and not marker.exists():
        marker.touch()
        print('sha256:' + 'd' * 64, flush=True)
        time.sleep(30)
    print('sha256:' + ('c' if verifier else 'b') * 64)
'''
        for name in ('az', 'dotnet'):
            executable = commands / name
            executable.write_text('#!' + sys.executable + '\n' + script)
            executable.chmod(0o700)
        real_run = phase.Phase.run
        def bounded(instance, args, seconds, output=None, maximum=4 * phase.MIB):
            if args[:4] == ['az', 'acr', 'repository', 'show']:
                seconds = 1
            return real_run(instance, args, seconds, output, maximum)
        with patch.dict(os.environ, {'PATH': str(commands) + os.pathsep + os.environ['PATH'],
                                     'IMAGE_FIXTURE_ROOT': str(self.root)}), patch.object(
                phase.Phase, 'run', autospec=True, side_effect=bounded):
            self.assertEqual(0, self.main('publish-images'))
        calls = [json.loads(line) for line in (self.root / 'image-calls.jsonl').read_text().splitlines()]
        self.assertEqual(2, sum(name == 'dotnet' for name, _ in calls))
        reads = [args for name, args in calls if name == 'az' and args[:3] == ['acr', 'repository', 'show']]
        self.assertEqual(3, len(reads))
        self.assertEqual(reads[1], reads[2])
        self.assertEqual(DIGESTS['verifier'], (self.private / 'verifier-digest.txt').read_text().strip())
        self.assertFalse((self.private / 'verifier-digest.txt.incomplete').exists())
        self.assertEqual(DIGESTS, {worker: value['digest'] for worker, value in phase.Phase().read('phase.json')['images'].items()})
        self.assertEqual(f'loadgen_digest={DIGESTS["loadgen"]}\nverifier_digest={DIGESTS["verifier"]}\n', self.output_file.read_text())

    def test_publish_images_argv(self):
        self.prepare('probe')
        with self.mocked():
            self.assertEqual(0, self.main('publish-images'))
        expected = [['az', 'acr', 'login', '--name', 'parchwellacr']]
        for worker, project in [('loadgen', 'LoadGen'), ('verifier', 'Verifier')]:
            expected.extend([['dotnet', 'publish', f'src/Parchwell.{project}/Parchwell.{project}.csproj', '--configuration', 'Release', '-p:RestoreLockedMode=true', '-p:NuGetLockFilePath=packages.linux-x64.lock.json', '-r', 'linux-x64', '--self-contained', 'false', '/t:PublishContainer', '-p:ContainerRegistry=parchwellacr.azurecr.io', '-p:ContainerImageTag=' + SHA], ['az', 'acr', 'repository', 'show', '--name', 'parchwellacr', '--image', f'parchwell/{worker}:{SHA}', '--query', 'digest', '--output', 'tsv']])
        self.assertEqual(expected, [c[0] for c in self.fake.calls])
        self.assertEqual(f'loadgen_digest={DIGESTS["loadgen"]}\nverifier_digest={DIGESTS["verifier"]}\n', self.output_file.read_text())
        self.fake.responses[tuple(expected[2])] = (0, 'sha256:XYZ\n')
        with self.mocked():
            self.assertEqual(1, self.main('publish-images'))

    def test_v2_image_readback_failure_retries_only_the_read(self):
        for status in (1, 124):
            with self.subTest(status=status):
                self.prepare('probe')
                state = phase.Phase().read('phase.json')
                state['scenario'] = 'probe-batch-2'
                state.pop('images')
                phase.write_json(self.private / 'phase.json', state)
                self.fake.calls.clear()
                reads = []
                def command(instance, args, seconds, output=None, maximum=4 * phase.MIB):
                    if args[:4] == ['az', 'acr', 'repository', 'show'] and 'verifier' in args[7]:
                        reads.append(list(args))
                        if len(reads) == 1:
                            self.fake.responses[tuple(args)] = (status, 'sha256:' + 'd' * 64)
                            result = self.fake(instance, args, seconds, output, maximum)
                            del self.fake.responses[tuple(args)]
                            return result
                    return self.fake(instance, args, seconds, output, maximum)
                with patch.object(phase.Phase, 'run', autospec=True, side_effect=command):
                    self.assertEqual(0, self.main('publish-images'))
                self.assertEqual(2, len(reads))
                self.assertEqual(reads[0], reads[1])
                self.assertEqual(2, sum(call[0][:2] == ['dotnet', 'publish'] for call in self.fake.calls))
                self.assertTrue(all(call[1] == 60 and call[3] == 4096 for call in self.fake.calls if call[0][:4] == ['az', 'acr', 'repository', 'show']))
                self.assertEqual(DIGESTS['verifier'], phase.Phase().read('phase.json')['images']['verifier']['digest'])

    def test_image_readback_exhaustion_preserves_status_and_never_publishes_partial_map(self):
        for scenario, status, attempts in (('probe-batch-2', 1, 2), ('probe-batch-2', 124, 2),
                                            ('probe-batch-2', 125, 1), ('probe-batch-2', 127, 1),
                                            ('probe-batch-2', 130, 1), ('probe-batch-2', 143, 1),
                                            ('A01', 124, 1), ('probe-batch', 124, 1),
                                            ('probe-batch-3', 1, 2), ('probe-batch-3', 124, 2)):
            with self.subTest(scenario=scenario, status=status):
                self.prepare('probe')
                state = phase.Phase().read('phase.json')
                state['scenario'] = scenario
                state.pop('images')
                phase.write_json(self.private / 'phase.json', state)
                self.fake.calls.clear()
                key = tuple(phase.Phase().image_command('verifier', ':' + SHA, PERSISTENT['acr']['value']))
                self.fake.responses[key] = (status, 'partial')
                self.output_file.write_text('')
                diagnostics = io.StringIO()
                with self.mocked(), contextlib.redirect_stderr(diagnostics):
                    with self.assertRaisesRegex(phase.Failure, f'image readback failed: verifier.*exit={status}'):
                        phase.Phase().publish_images()
                del self.fake.responses[key]
                self.assertEqual(attempts, sum(tuple(call[0]) == key for call in self.fake.calls))
                self.assertEqual(2, sum(call[0][:2] == ['dotnet', 'publish'] for call in self.fake.calls))
                self.assertNotIn('images', phase.Phase().read('phase.json'))
                self.assertEqual('', self.output_file.read_text())
                self.assertNotIn('partial', diagnostics.getvalue())

    def test_v2_invalid_digest_or_publication_failure_does_not_retry(self):
        for operation, content in (('read', ''), ('read', 'sha256:bad'), ('publish', '')):
            with self.subTest(operation=operation, content=content):
                self.prepare('probe')
                state = phase.Phase().read('phase.json')
                state['scenario'] = 'probe-batch-2'
                state.pop('images')
                phase.write_json(self.private / 'phase.json', state)
                self.fake.calls.clear()
                key = tuple(phase.Phase().image_command('loadgen', ':' + SHA, PERSISTENT['acr']['value']))
                if operation == 'read':
                    self.fake.responses[key] = (0, content)
                else:
                    def command(instance, args, seconds, output=None, maximum=4 * phase.MIB):
                        result = self.fake(instance, args, seconds, output, maximum)
                        return 1 if args[:2] == ['dotnet', 'publish'] else result
                with self.mocked() if operation == 'read' else patch.object(phase.Phase, 'run', autospec=True, side_effect=command):
                    self.assertEqual(1, self.main('publish-images'))
                self.fake.responses.pop(key, None)
                self.assertEqual(1 if operation == 'read' else 0, sum(tuple(call[0]) == key for call in self.fake.calls))
                self.assertEqual(1, sum(call[0][:2] == ['dotnet', 'publish'] for call in self.fake.calls))
                self.assertNotIn('images', phase.Phase().read('phase.json'))

    def test_use_images(self):
        self.prepare()
        with self.mocked():
            self.assertEqual(2, self.main('use-images', 'sha256:' + 'b' * 63, DIGESTS['verifier']))
            self.assertEqual([], self.fake.calls)
            self.assertEqual(0, self.main('use-images', DIGESTS['loadgen'], DIGESTS['verifier']))
        state = json.loads((self.private / 'phase.json').read_text())
        self.assertEqual('parchwellacr.azurecr.io/parchwell/loadgen@' + DIGESTS['loadgen'], state['images']['loadgen']['reference'])
        self.assertEqual('parchwellacr.azurecr.io/parchwell/verifier@' + DIGESTS['verifier'], state['images']['verifier']['reference'])
        self.fake.responses[tuple(self.fake.calls[0][0])] = (0, DIGESTS['verifier'])
        with self.mocked():
            self.assertEqual(1, self.main('use-images', DIGESTS['loadgen'], DIGESTS['verifier']))

    # Plan consumer-jobs T5
    def test_validate_scenario_admits_consumer_scenarios(self):
        for selected, expected in (('C03', 0), ('C10', 0), ('C01', 0), ('C18', 0), ('C02', 0), ('C07', 0), ('C05', 2), ('c03', 2)):
            with self.subTest(scenario=selected), patch.dict(os.environ, {'PARCHWELL_SCENARIO': selected}):
                self.assertEqual(expected, self.main('validate-scenario'))

    # Plan consumer-jobs T6
    def test_prepare_consumer_scenario_phases(self):
        os.environ['PARCHWELL_SCENARIO'] = 'C03'
        for selected in ('C0', 'C1'):
            with self.subTest(phase=selected):
                self.assertEqual(0, self.main('prepare', selected))
                private = Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())['PARCHWELL_PRIVATE_DIRECTORY'])
                state = json.loads((private / 'phase.json').read_text())
                self.assertEqual(('C03', selected, selected, 'c03-40121134428-1'), (state['scenario'], state['phase'], state['configuration'], state['run_id']))
        for selected in ('C3', 'probe'):
            with self.subTest(phase=selected):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(2, phase.main(['prepare', selected]))
                self.assertEqual('unsupported phase\n', stderr.getvalue())

    # Plan consumer-jobs T7
    def test_allow_images_for_consumer_scenarios_needs_three_digests(self):
        enrichment = BATCH_DIGESTS['enrichment']
        cases = [('C03', enrichment, True), ('C03', '', False), ('C03', None, False), ('C03', 'sha256:' + 'a' * 63, False),
                 ('C10', enrichment, True), ('C01', enrichment, True), ('C18', enrichment, True), ('C18', '', False), ('C02', enrichment, True), ('C02', '', False), ('C07', enrichment, True), ('C07', '', False), ('B04', '', True), ('B04', None, True), ('A01', None, True)]
        for selected, value, allowed in cases:
            with self.subTest(scenario=selected, enrichment=value):
                self.output_file.write_text('')
                env = {'GITHUB_OUTPUT': str(self.output_file), 'PARCHWELL_SCENARIO': selected,
                       'LOADGEN_DIGEST': DIGESTS['loadgen'], 'VERIFIER_DIGEST': DIGESTS['verifier']}
                if value is not None:
                    env['ENRICHMENT_DIGEST'] = value
                with patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(0, phase.main(['allow-images']))
                self.assertEqual('workload=' + str(allowed).lower() + '\n', self.output_file.read_text())

    def readback(self, worker, digest):
        return ('az', 'acr', 'repository', 'show', '--name', 'parchwellacr', '--image', f'parchwell/{worker}:{SHA}', '--query', 'digest', '--output', 'tsv'), (0, digest + '\n')

    # Plan consumer-jobs T7a
    def test_publish_images_for_consumer_scenarios(self):
        digests = {'loadgen': 'sha256:' + '1' * 64, 'verifier': 'sha256:' + '2' * 64, 'enrichment': 'sha256:' + '3' * 64}
        for selected, workers in (('C03', ('loadgen', 'verifier', 'enrichment')), ('C18', ('loadgen', 'verifier', 'enrichment')), ('B04', ('loadgen', 'verifier'))):
            with self.subTest(scenario=selected):
                os.environ['PARCHWELL_SCENARIO'] = selected
                self.prepare('C0')
                self.fake = ScriptedCommands()
                self.output_file.write_text('')
                for worker in digests:
                    key, value = self.readback(worker, digests[worker])
                    self.fake.responses[key] = value
                with self.mocked():
                    self.assertEqual(0, self.main('publish-images'))
                projects = [call[0][2] for call in self.fake.calls if call[0][:2] == ['dotnet', 'publish']]
                names = {'loadgen': 'LoadGen', 'verifier': 'Verifier', 'enrichment': 'Enrichment'}
                self.assertEqual([f'src/Parchwell.{names[w]}/Parchwell.{names[w]}.csproj' for w in workers], projects)
                self.assertEqual(''.join(f'{w}_digest={digests[w]}\n' for w in workers), self.output_file.read_text())

    # Plan c18-workflow R2
    def test_run_repeats_for_c18_routes_to_consumer_repeats(self):
        digests = {'loadgen': 'sha256:' + '1' * 64, 'verifier': 'sha256:' + '2' * 64, 'enrichment': 'sha256:' + '3' * 64}
        os.environ['PARCHWELL_SCENARIO'] = 'C18'
        self.prepare('C0')
        self.fake = ScriptedCommands()
        self.output_file.write_text('')
        for worker in digests:
            key, value = self.readback(worker, digests[worker])
            self.fake.responses[key] = value
        with self.mocked():
            self.assertEqual(0, self.main('publish-images'))
        projects = [call[0][2] for call in self.fake.calls if call[0][:2] == ['dotnet', 'publish']]
        self.assertEqual(['src/Parchwell.LoadGen/Parchwell.LoadGen.csproj', 'src/Parchwell.Verifier/Parchwell.Verifier.csproj',
                          'src/Parchwell.Enrichment/Parchwell.Enrichment.csproj'], projects)
        repeats = Mock()
        repeats.run.return_value = 0
        with patch.object(phase.Phase, 'consumer_repeats', return_value=repeats) as route:
            self.assertEqual(0, self.main('run-repeats'))
        route.assert_called_once_with()
        repeats.run.assert_called_once_with()

    def prepare_consumer_values(self, selected, phase_name='C0'):
        os.environ['PARCHWELL_SCENARIO'] = selected
        self.prepare(phase_name)
        state = json.loads((self.private / 'phase.json').read_text())
        state['images']['enrichment'] = {'digest': BATCH_DIGESTS['enrichment'],
                                         'reference': 'parchwellacr.azurecr.io/parchwell/enrichment@' + BATCH_DIGESTS['enrichment']}
        (self.private / 'phase.json').write_text(json.dumps(state))
        accounts = {**ACCOUNTS, 'enrichment-consumer': {'name': 'enrichment-consumer', 'client_id': 'synthetic-enrichment',
                                                        'subject': 'system:serviceaccount:parchwell:enrichment-consumer'}}
        (self.private / 'cluster-output.json').write_text(json.dumps({'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': accounts}}}))

    # Plan k03-memory-smoke 3B.1 and S2: the subject memory limit reaches runtime for K03 consumer-subject only, and is refused elsewhere
    # before any command runs.
    def test_subject_memory_limit_reaches_runtime_for_the_k03_subject_only(self):
        self.prepare_consumer_values('K03')
        self.assertEqual(256, phase.Phase().values('consumer-subject', 1, subject_memory_limit_mib=256)['runtime']['consumer_memory_limit_mib'])
        self.assertNotIn('consumer_memory_limit_mib', phase.Phase().values('consumer-subject', 1)['runtime'])
        for mode in ('consumer-witness', 'loadgen'):
            with self.subTest(mode=mode), patch.object(phase.Phase, 'run', side_effect=AssertionError('no command may run')):
                with self.assertRaises(phase.Failure) as caught:
                    phase.Phase().values(mode, 1, subject_memory_limit_mib=256)
                self.assertEqual('subject_memory_limit_unsupported', str(caught.exception))
                with self.assertRaises(phase.Failure) as caught:
                    phase.Phase().render(mode, 1, subject_memory_limit_mib=256)
                self.assertEqual('subject_memory_limit_unsupported', str(caught.exception))

    def test_subject_memory_limit_is_refused_for_another_consumer_scenario(self):
        for selected in ('K02', 'C02'):
            with self.subTest(scenario=selected), patch.object(phase.Phase, 'run', side_effect=AssertionError('no command may run')):
                self.prepare_consumer_values(selected)
                with self.assertRaises(phase.Failure) as caught:
                    phase.Phase().values('consumer-subject', 1, subject_memory_limit_mib=256)
                self.assertEqual('subject_memory_limit_unsupported', str(caught.exception))
                with self.assertRaises(phase.Failure):
                    phase.Phase().render('consumer-subject', 1, subject_memory_limit_mib=256)

    # Plan c18-workflow R11, with c18-verifier V13 for the C18 verify Job, and c06-run 3C.1 for the C06 verify Job
    def test_consumer_values_carry_no_consumer_subject_keys(self):
        for selected in ('C01', 'C03', 'C10', 'C18', 'C06', 'C02', 'C07', 'C14', 'C09'):
            for mode in ('start-line', 'loadgen', 'verify'):
                with self.subTest(scenario=selected, mode=mode):
                    self.prepare_consumer_values(selected)
                    carries = selected in ('C18', 'C06', 'C02', 'C07', 'C09') and mode == 'verify'
                    if carries:
                        self.write_pod_stop({'pod_uid': '00000000-0000-0000-0000-000000000018',
                                             'terminated': {'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z'}})
                    if carries and selected == 'C07':
                        self.write_overlap_start({'confirmed': True, 'apply_started_at': '2026-11-28T10:02:40.0000000Z',
                                                  'scheduled_at': '2026-11-28T10:02:40.0000000Z'})
                    values = phase.Phase().values(mode, 1)
                    runtime = values['runtime']
                    self.assertEqual(selected, values['scenario_id'])
                    # Only the C18 verify Job carries the pair (plan c18-verifier V13); every other case carries none.
                    self.assertEqual(['consumer_subject_pod_uid', 'consumer_subject_process_end_utc'] if carries else [],
                                     sorted(key for key in runtime if key.startswith('consumer_subject')))

    def write_pod_stop(self, document):
        subject = phase.Phase().mode_job(json.loads((self.private / 'phase.json').read_text()), 'consumer-subject', 1)
        directory = self.artifacts / subject
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'pod-stop.json').write_text(document if isinstance(document, str) else json.dumps(document))

    def write_overlap_start(self, document):
        subject = phase.Phase().mode_job(json.loads((self.private / 'phase.json').read_text()), 'consumer-subject', 1)
        directory = self.artifacts / subject
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'overlap-start.json').write_text(document if isinstance(document, str) else json.dumps(document))

    # Plan c07-run 3C.2 O5: the C07 verify Job carries the two overlap values, and only that Job does
    def test_c07_verify_values_carry_the_overlap_start(self):
        self.prepare_consumer_values('C07')
        self.write_pod_stop({'pod_uid': '00000000-0000-0000-0000-000000000007',
                             'terminated': {'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z'}})
        cases = (({'confirmed': True, 'apply_started_at': '2026-11-28T10:01:40.1230000Z', 'scheduled_at': '2026-11-28T10:01:40.0000000Z'},
                  'true', '2026-11-28T10:01:40.1230000Z'),
                 ({'confirmed': False, 'apply_started_at': None, 'scheduled_at': '2026-11-28T10:01:40.0000000Z'}, 'false', '2026-11-28T10:01:40.0000000Z'))
        for document, confirmed, started in cases:
            with self.subTest(confirmed=confirmed):
                self.write_overlap_start(document)
                runtime = phase.Phase().values('verify', 1)['runtime']
                self.assertEqual({'consumer_overlap_confirmed': confirmed, 'consumer_overlap_started_utc': started},
                                 {key: value for key, value in runtime.items() if key.startswith('consumer_overlap')})
        for mode in ('start-line', 'loadgen'):
            self.assertEqual([], [key for key in phase.Phase().values(mode, 1)['runtime'] if key.startswith('consumer_overlap')])

    def test_c07_verify_values_fail_without_readable_overlap_evidence(self):
        self.prepare_consumer_values('C07')
        self.write_pod_stop({'pod_uid': '00000000-0000-0000-0000-000000000007',
                             'terminated': {'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z'}})
        for label, document in (('missing', None), ('not json', 'not json'), ('no confirmed', {'apply_started_at': None, 'scheduled_at': 'x'}),
                                ('confirmed not boolean', {'confirmed': 'true', 'apply_started_at': 'x', 'scheduled_at': 'x'}),
                                ('no time', {'confirmed': False, 'apply_started_at': None, 'scheduled_at': None})):
            with self.subTest(label):
                directory = self.artifacts / phase.Phase().mode_job(json.loads((self.private / 'phase.json').read_text()), 'consumer-subject', 1)
                (directory / 'overlap-start.json').unlink(missing_ok=True)
                if document is not None:
                    self.write_overlap_start(document)
                with self.assertRaises(phase.Failure):
                    phase.Phase().values('verify', 1)

    # Plan c14-run 3C.2 V2 and test T3-6: the C14 phase C1 verify Job carries the overlap pair from a written file, as C07's does, and no stop pair
    def test_c14_c1_verify_values_carry_the_overlap_start(self):
        self.prepare_consumer_values('C14', 'C1')
        cases = (({'confirmed': True, 'apply_started_at': '2026-11-28T10:01:40.1230000Z', 'scheduled_at': '2026-11-28T10:01:40.0000000Z'},
                  'true', '2026-11-28T10:01:40.1230000Z'),
                 ({'confirmed': False, 'apply_started_at': None, 'scheduled_at': '2026-11-28T10:01:40.0000000Z'}, 'false', '2026-11-28T10:01:40.0000000Z'))
        for document, confirmed, started in cases:
            with self.subTest(confirmed=confirmed):
                self.write_overlap_start(document)
                runtime = phase.Phase().values('verify', 1)['runtime']
                self.assertEqual({'consumer_overlap_confirmed': confirmed, 'consumer_overlap_started_utc': started},
                                 {key: value for key, value in runtime.items() if key.startswith('consumer_overlap')})
                self.assertEqual([], [key for key in runtime if key.startswith('consumer_subject')])
        for mode in ('start-line', 'loadgen'):
            self.assertEqual([], [key for key in phase.Phase().values(mode, 1)['runtime'] if key.startswith('consumer_overlap')])

    def test_c14_c1_unreadable_overlap_evidence_fails_the_verify_render(self):
        self.prepare_consumer_values('C14', 'C1')
        for label, document in (('missing', None), ('not json', 'not json'), ('confirmed not boolean', {'confirmed': 'true', 'apply_started_at': 'x', 'scheduled_at': 'x'}),
                                ('no time', {'confirmed': False, 'apply_started_at': None, 'scheduled_at': None})):
            with self.subTest(label):
                directory = self.artifacts / phase.Phase().mode_job(json.loads((self.private / 'phase.json').read_text()), 'consumer-subject', 1)
                (directory / 'overlap-start.json').unlink(missing_ok=True)
                if document is not None:
                    self.write_overlap_start(document)
                with self.assertRaises(phase.Failure) as caught:
                    phase.Phase().values('verify', 1)
                self.assertIn('C14 overlap evidence', str(caught.exception))
                with self.mocked():
                    instance = phase.Phase()
                    self.assertIsNone(instance.render('verify', 1))
                    self.assertEqual(1, instance.render_code)

    def test_c14_c0_verify_values_carry_no_overlap_pair(self):
        self.prepare_consumer_values('C14', 'C0')
        runtime = phase.Phase().values('verify', 1)['runtime']
        self.assertEqual([], [key for key in runtime if key.startswith('consumer_overlap') or key.startswith('consumer_subject')])

    def write_pods(self, role, document):
        job = phase.Phase().mode_job(json.loads((self.private / 'phase.json').read_text()), role, 1)
        directory = self.artifacts / job
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'pods.json').write_text(document if isinstance(document, str) else json.dumps(document))

    @staticmethod
    def container_status(name, reason, exit_code=137):
        return {'status': {'containerStatuses': [{'name': name, 'state': {'terminated': {'reason': reason, 'exitCode': exit_code}}}]}}

    # Plan k03-run 3C.4 and test W4: the K03 verify Job carries the two OOM values from the members' pods.json, and no other mode does
    def test_k03_verify_values_carry_the_two_oom_values(self):
        for configuration in ('C0', 'C1'):
            self.prepare_consumer_values('K03', configuration)
            killed = {'items': [self.container_status('enrichment-consumer', 'OOMKilled')]}
            completed = {'items': [self.container_status('enrichment-consumer', 'Completed', 0)]}
            for subject, witness, expected in ((killed, completed, ('true', 'false')), (completed, killed, ('false', 'true')),
                                               (completed, completed, ('false', 'false')), (killed, killed, ('true', 'true'))):
                with self.subTest(configuration=configuration, expected=expected):
                    self.write_pods('consumer-subject', subject)
                    self.write_pods('consumer-witness', witness)
                    runtime = phase.Phase().values('verify', 1)['runtime']
                    self.assertEqual({'consumer_subject_oom_killed': expected[0], 'consumer_witness_oom_killed': expected[1]},
                                     {key: value for key, value in runtime.items() if 'oom_killed' in key})
            for mode in ('start-line', 'loadgen', 'consumer-subject', 'consumer-witness'):
                self.assertEqual([], [key for key in phase.Phase().values(mode, 1)['runtime'] if 'oom_killed' in key])

    def test_k03_oom_values_read_the_killed_container_only(self):
        self.prepare_consumer_values('K03', 'C1')
        two = {'items': [{'status': {'phase': 'Failed'}}, self.container_status('enrichment-consumer', 'OOMKilled')]}
        cases = (('other container', {'items': [self.container_status('other', 'OOMKilled')]}, 'false'),
                 ('reason Error', {'items': [self.container_status('enrichment-consumer', 'Error', 1)]}, 'false'),
                 ('running', {'items': [{'status': {'containerStatuses': [{'name': 'enrichment-consumer', 'state': {'running': {}}}]}}]}, 'false'),
                 ('a pod without statuses before the killed one', two, 'true'),
                 ('items not a list', {'items': 'x'}, 'false'), ('no items', {}, 'false'), ('not json', 'not json', 'false'),
                 ('duplicate key', '{"items": [], "items": []}', 'false'), ('nesting too deep', '[' * 200000 + ']' * 200000, 'false'), ('non-finite number', '{"items": [], "x": NaN}', 'false'))
        for label, document, expected in cases:
            with self.subTest(label):
                self.write_pods('consumer-subject', document)
                self.write_pods('consumer-witness', {'items': []})
                runtime = phase.Phase().values('verify', 1)['runtime']
                self.assertEqual((expected, 'false'), (runtime['consumer_subject_oom_killed'], runtime['consumer_witness_oom_killed']))
        directory = self.artifacts / phase.Phase().mode_job(json.loads((self.private / 'phase.json').read_text()), 'consumer-subject', 1)
        (directory / 'pods.json').unlink()
        runtime = phase.Phase().values('verify', 1)['runtime']
        self.assertEqual(('false', 'false'), (runtime['consumer_subject_oom_killed'], runtime['consumer_witness_oom_killed']))

    def test_other_verify_values_carry_no_oom_values(self):
        for selected in ('K02', 'C01', 'C07'):
            with self.subTest(selected):
                self.prepare_consumer_values(selected)
                if selected == 'C07':
                    self.write_pod_stop({'pod_uid': '00000000-0000-0000-0000-000000000007',
                                         'terminated': {'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z'}})
                    self.write_overlap_start({'confirmed': True, 'apply_started_at': '2026-11-28T10:02:40.0000000Z',
                                              'scheduled_at': '2026-11-28T10:02:40.0000000Z'})
                self.write_pods('consumer-subject', {'items': [self.container_status('enrichment-consumer', 'OOMKilled')]})
                runtime = phase.Phase().values('verify', 1)['runtime']
                self.assertEqual([], [key for key in runtime if 'oom_killed' in key])

    # Plan c18-verifier V13
    def test_c18_verify_values_carry_the_subject_stop(self):
        self.prepare_consumer_values('C18')
        self.write_pod_stop({'pod_uid': '00000000-0000-0000-0000-000000000018',
                             'terminated': {'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z'}})
        runtime = phase.Phase().values('verify', 1)['runtime']
        self.assertEqual({'consumer_subject_process_end_utc': '2026-11-28T10:00:02Z',
                          'consumer_subject_pod_uid': '00000000-0000-0000-0000-000000000018'},
                         {key: value for key, value in runtime.items() if key.startswith('consumer_subject')})
        for mode in ('start-line', 'loadgen'):
            self.assertEqual([], [key for key in phase.Phase().values(mode, 1)['runtime'] if key.startswith('consumer_subject')])

    # Plan c06-run 3C.1: the C06 verify Job reads the first instance's pod-stop.json, in the subject Job's own directory
    def test_c06_verify_values_carry_the_first_instances_stop(self):
        self.prepare_consumer_values('C06')
        self.write_pod_stop({'pod_uid': '00000000-0000-0000-0000-000000000006',
                             'terminated': {'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z'}})
        # The successor's directory has its own pod-stop.json-free evidence; a file there is never read.
        subject = phase.Phase().mode_job(json.loads((self.private / 'phase.json').read_text()), 'consumer-subject', 1)
        (self.artifacts / (subject + '.successor')).mkdir(parents=True, exist_ok=True)
        (self.artifacts / (subject + '.successor') / 'pod-stop.json').write_text('not json')
        runtime = phase.Phase().values('verify', 1)['runtime']
        self.assertEqual({'consumer_subject_process_end_utc': '2026-11-28T10:00:02Z',
                          'consumer_subject_pod_uid': '00000000-0000-0000-0000-000000000006'},
                         {key: value for key, value in runtime.items() if key.startswith('consumer_subject')})

    # Plan c09-run W2: the C09 verify Job reads both stop values from pod-stop.json, and a render without that file fails.
    def test_c09_verify_values_carry_the_subject_stop(self):
        self.prepare_consumer_values('C09')
        instance = phase.Phase()
        with self.assertRaises(phase.Failure):
            instance.values('verify', 1)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(instance.render('verify', 1))
        self.assertEqual(1, instance.render_code)
        self.write_pod_stop({'pod_uid': '00000000-0000-0000-0000-000000000009',
                             'terminated': {'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z'}})
        runtime = phase.Phase().values('verify', 1)['runtime']
        self.assertEqual({'consumer_subject_process_end_utc': '2026-11-28T10:00:02Z',
                          'consumer_subject_pod_uid': '00000000-0000-0000-0000-000000000009'},
                         {key: value for key, value in runtime.items() if key.startswith('consumer_subject')})

    # Plan c06-run, plan check P2-1: a C06 verify whose stop evidence is unreadable is a render failure, as for C18, not a crash
    def test_c06_verify_render_without_stop_evidence_is_render_failed(self):
        self.prepare_consumer_values('C06')
        instance = phase.Phase()
        with self.assertRaises(phase.Failure):
            instance.values('verify', 1)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(instance.render('verify', 1))
        self.assertEqual(1, instance.render_code)

    # Plan c18-verifier V13: a missing or incomplete file never reaches the chart
    def test_c18_verify_values_refuse_unreadable_subject_stop(self):
        self.prepare_consumer_values('C18')
        with self.assertRaises(phase.Failure):
            phase.Phase().values('verify', 1)
        for document in ('not json', '{"pod_uid": "u", "terminated": null}', '{"pod_uid": "u", "terminated": {"finished_at": null}}',
                         '{"pod_uid": null, "terminated": {"finished_at": "2026-11-28T10:00:02Z"}}'):
            with self.subTest(document=document):
                self.write_pod_stop(document)
                with self.assertRaises(phase.Failure):
                    phase.Phase().values('verify', 1)
        self.assertEqual(None, phase.Phase().render('verify', 1))

    # Plan consumer-jobs T7b
    def test_use_images_for_consumer_scenarios(self):
        os.environ['PARCHWELL_SCENARIO'] = 'C03'
        digests = {'loadgen': 'sha256:' + '1' * 64, 'verifier': 'sha256:' + '2' * 64, 'enrichment': 'sha256:' + '3' * 64}
        for readback_enrichment, code in ((digests['enrichment'], 0), ('sha256:' + '4' * 64, 1)):
            with self.subTest(readback=readback_enrichment):
                self.prepare('C0')
                self.fake = ScriptedCommands()
                for worker in digests:
                    key, value = self.readback(worker, digests[worker])
                    self.fake.responses[(key[:7] + (f'parchwell/{worker}@{digests[worker]}',) + key[8:])] = value
                self.fake.responses[('az', 'acr', 'repository', 'show', '--name', 'parchwellacr', '--image',
                                     'parchwell/enrichment@' + digests['enrichment'], '--query', 'digest', '--output', 'tsv')] = (0, readback_enrichment + '\n')
                os.environ['ENRICHMENT_DIGEST'] = digests['enrichment']
                stderr = io.StringIO()
                with self.mocked(), contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(code, phase.main(['use-images', digests['loadgen'], digests['verifier']]))
                if code:
                    self.assertIn('image digest mismatch: enrichment', stderr.getvalue())
                else:
                    state = json.loads((self.private / 'phase.json').read_text())
                    self.assertEqual(['loadgen', 'verifier', 'enrichment'], list(state['images']))
        del os.environ['ENRICHMENT_DIGEST']

    def test_check_dns(self):
        for code, response, expected in [(0, '["10.0.0.4"]', 0), (0, '["10.0.0.4", "20.1.1.1"]', 1), (124, '', 1)]:
            with self.subTest(code=code, response=response):
                self.prepare()
                self.fake = ScriptedCommands()
                self.fake.responses[(os.sys.executable, 'infra/scripts/phase/phase.py', 'resolve', 'eh-synthetic.servicebus.windows.net')] = (code, response)
                with self.mocked():
                    self.assertEqual(expected, self.main('check-dns'))

    def test_check_dns_takes_the_storage_account_from_outputs_only(self):
        self.prepare()
        cases = (('stparchwelloffline1x7k2q', 0, 'valid'), ('stparchwelloffline1x7k2q9', 2, 'invalid blob host'))
        for account, expected, label in cases:
            with self.subTest(account=account):
                outputs = json.loads(json.dumps(EPHEMERAL))
                outputs['blob']['value']['account_url'] = f'https://{account}.blob.core.windows.net'
                (self.private / 'ephemeral-output.json').write_text(json.dumps(outputs))
                resolved = []
                sleeps = []
                errors = io.StringIO()

                def run(instance, args, *arguments, **keywords):
                    if tuple(args[1:3]) == ('infra/scripts/phase/phase.py', 'resolve'):
                        resolved.append(args[3])
                    return self.fake(instance, args, *arguments, **keywords)

                with patch.object(phase.Phase, 'run', autospec=True, side_effect=run), \
                        patch.object(phase.Phase, 'sleep', side_effect=sleeps.append), \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
                    code = phase.main(['check-dns'])
                self.assertEqual(expected, code)
                if label == 'valid':
                    self.assertEqual(['eh-synthetic.servicebus.windows.net', f'{account}.blob.core.windows.net'], resolved)
                else:
                    self.assertIn('invalid blob host', errors.getvalue())
                    self.assertEqual([], resolved)
                    self.assertEqual([], sleeps)

    def test_check_dns_answers_then_fixed_storage_readiness_wait(self):
        self.prepare()
        for label, environment in STORAGE_READINESS_ENVIRONMENTS:
            with self.subTest(environment=label), patch.dict(os.environ, environment):
                events = []
                output = io.StringIO()

                def run(instance, args, *arguments, **keywords):
                    events.append(('run', tuple(args[1:3])))
                    return self.fake(instance, args, *arguments, **keywords)

                with patch.object(phase.Phase, 'run', autospec=True, side_effect=run), \
                        patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: events.append(('sleep', seconds))), \
                        contextlib.redirect_stdout(output):
                    code = phase.main(['check-dns'])
                self.assertEqual(STORAGE_READINESS_EVENTS, events)
                self.assertEqual(0, code)
                self.assertEqual([STORAGE_READINESS_LINE],
                                 [line for line in output.getvalue().splitlines() if line.startswith('storage_readiness_wait')])

    def test_check_dns_failure_fails_without_storage_readiness_wait(self):
        self.prepare()
        self.fake.responses[(sys.executable, 'infra/scripts/phase/phase.py', 'resolve',
                             'eh-synthetic.servicebus.windows.net')] = (0, '["10.0.0.4", "20.1.1.1"]')
        events = []
        output = io.StringIO()

        def run(instance, args, *arguments, **keywords):
            events.append(('run', tuple(args[1:3])))
            return self.fake(instance, args, *arguments, **keywords)

        with patch.object(phase.Phase, 'run', autospec=True, side_effect=run), \
                patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: events.append(('sleep', seconds))), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = phase.main(['check-dns'])
        self.assertEqual(1, code)
        self.assertEqual([('run', ('infra/scripts/phase/phase.py', 'resolve'))], events)
        self.assertNotIn('storage_readiness_wait', output.getvalue())

    def test_storage_readiness_wait_is_the_policy_constant(self):
        self.assertEqual(STORAGE_READINESS_WAIT_SECONDS, phase.STORAGE_READINESS_WAIT_SECONDS)

    def test_check_dns_storage_readiness_wait_reaches_the_process_sleep(self):
        self.prepare()
        for label, environment in STORAGE_READINESS_ENVIRONMENTS:
            with self.subTest(environment=label), patch.dict(os.environ, environment):
                with patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake), \
                        patch.object(phase.time, 'sleep') as sleep, contextlib.redirect_stdout(io.StringIO()):
                    code = phase.main(['check-dns'])
                self.assertEqual(0, code)
                sleep.assert_called_once_with(STORAGE_READINESS_WAIT_SECONDS)

    def test_check_dns_storage_readiness_line_is_flushed_before_the_wait(self):
        self.prepare()
        output = FlushedOutput()
        flushed_at_wait = []
        with patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake), \
                patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: flushed_at_wait.append(output.flushed_text)), \
                contextlib.redirect_stdout(output):
            code = phase.main(['check-dns'])
        self.assertEqual(0, code)
        self.assertEqual(1, len(flushed_at_wait))
        self.assertIn(STORAGE_READINESS_LINE + '\n', flushed_at_wait[0])

    def test_delete_workload_argv(self):
        self.prepare()
        with self.mocked():
            self.assertEqual(0, self.main('delete-workload'))
        self.assertEqual([['kubectl', 'delete', 'jobs', '-n', 'parchwell', '-l', f'app.kubernetes.io/instance={self.run_id}', '--ignore-not-found', '--wait=false', '--request-timeout=30s']], [c[0] for c in self.fake.calls])

    def test_report(self):
        os.environ.update(STEP_RESULTS=json.dumps({'guard': {'outcome': 'success'}, 'stop': {'outcome': 'success'}}, indent=2), JOB_STATUS='success', REQUIRED_STEPS='guard stop', WORKLOAD_STEPS='destroy', WORKLOAD='false', PARCHWELL_PHASE='C3')
        self.assertEqual(0, self.main('report'))
        os.environ.update(STEP_RESULTS=json.dumps({'guard': {'outcome': 'success'}, 'stop': {'outcome': 'success'}, 'destroy': {'outcome': 'failure'}}), WORKLOAD='true')
        self.assertEqual(1, self.main('report'))
        self.assertIn('destroy: failure', self.summary_file.read_text())

    def test_b04_report(self):
        os.environ.update(PARCHWELL_SCENARIO='B04', PARCHWELL_PHASE='C1', STEP_RESULTS='{}',
                          JOB_STATUS='success', WORKLOAD='true', REQUIRED_STEPS='', WORKLOAD_STEPS='')
        self.assertEqual(0, self.main('report'))
        self.assertTrue(self.summary_file.read_text().startswith('## B04 C1: passed'))

    def test_selected_metadata_summary_line(self):
        self.prepare_v2_batch('authentication-controls', 'true')
        os.environ.update(STEP_RESULTS='{}', JOB_STATUS='success', WORKLOAD='false', REQUIRED_STEPS='',
                          WORKLOAD_STEPS='', PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_PHASE='single-action')
        self.assertEqual(0, self.main('report'))
        self.assertIn('Selected authentication controls: F06-C6,F06-C9', self.summary_file.read_text())

    def prepare_batch(self, items='all'):
        os.environ.update(PARCHWELL_SCENARIO='probe-batch', PARCHWELL_RUN_KIND='smoke', PARCHWELL_BATCH_ITEMS=items)
        self.assertEqual(0, self.main('prepare-batch'))
        os.environ.update(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines()))
        self.private = Path(os.environ['PARCHWELL_PRIVATE_DIRECTORY'])
        self.artifacts = Path(os.environ['PARCHWELL_ARTIFACT_DIRECTORY'])
        self.candidate_dir = Path(os.environ['PARCHWELL_CANDIDATE_DIRECTORY'])
        state = json.loads((self.private / 'phase.json').read_text())
        state['images'] = {worker: {'digest': digest, 'reference': f'parchwellacr.azurecr.io/parchwell/{worker}@{digest}'} for worker, digest in BATCH_DIGESTS.items()}
        (self.private / 'phase.json').write_text(json.dumps(state))
        accounts = copy.deepcopy(ACCOUNTS)
        for role in ('probe', 'enrichment-consumer'):
            accounts[role] = {'name': role, 'client_id': 'synthetic-' + role, 'subject': 'system:serviceaccount:parchwell:' + role}
        (self.private / 'cluster-output.json').write_text(json.dumps({'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': accounts}}}))
        ephemeral = copy.deepcopy(EPHEMERAL)
        ephemeral['blob']['value']['containers']['single_action'] = 'single-action'
        (self.private / 'ephemeral-output.json').write_text(json.dumps(ephemeral))
        self.run_id = state['run_id']
        phase.Phase().start_batch_clock()

    def batch_name(self, mode, item='B01', configuration='C0'):
        suffix = 'single-judge' if mode == 'single-action-judge' else 'single'
        return self.run_id + ('-f04-seed' if mode == 'single-action-seed' else f'-{item.lower()}-{configuration.lower()}-{suffix}')

    def prepare_v2_batch(self, items='all', capture='false', run_kind='smoke', refresh='false'):
        os.environ.update(PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_RUN_KIND=run_kind,
                          PARCHWELL_BATCH_ITEMS=items, PARCHWELL_CAPTURE_AUTHENTICATION_METADATA=capture,
                          PARCHWELL_TEST_HANDLER_REFRESH_PATH=refresh)
        self.assertEqual(0, self.main('prepare-batch'))
        self.env_file_contents = self.env_file.read_text()
        os.environ.update(dict(line.split('=', 1) for line in self.env_file_contents.splitlines()))
        self.private = Path(os.environ['PARCHWELL_PRIVATE_DIRECTORY'])
        self.artifacts = Path(os.environ['PARCHWELL_ARTIFACT_DIRECTORY'])
        self.candidate_dir = Path(os.environ['PARCHWELL_CANDIDATE_DIRECTORY'])
        phase_data = json.loads((self.private / 'phase.json').read_text())
        phase_data['images'] = {worker: {'digest': digest, 'reference': f'parchwellacr.azurecr.io/parchwell/{worker}@{digest}'} for worker, digest in BATCH_DIGESTS.items() if worker in ('loadgen', 'verifier')}
        (self.private / 'phase.json').write_text(json.dumps(phase_data))
        accounts = copy.deepcopy(ACCOUNTS)
        for role in ('probe', 'enrichment-consumer'):
            accounts[role] = {'name': role, 'client_id': 'synthetic-' + role, 'subject': 'system:serviceaccount:parchwell:' + role}
        (self.private / 'cluster-output.json').write_text(json.dumps({'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': accounts}}}))
        ephemeral = copy.deepcopy(EPHEMERAL)
        ephemeral['blob']['value']['containers']['single_action'] = 'single-action'
        ephemeral['probe_v2_role_scope'] = {'value': {'namespace_id': 'synthetic', 'topics': {}, 'accounts': {}, 'assignments': {}, 'probe_namespace_data_roles': True}}
        (self.private / 'ephemeral-output.json').write_text(json.dumps(ephemeral))
        self.run_id = phase_data['run_id']
        phase.Phase().start_batch_clock()

    def test_v2_selection_values_are_frozen_and_exact(self):
        with self.mocked():
            for items, capture, expected in [('all', 'false', ['B08', 'E01', 'F06']),
                                             ('authentication-controls', 'true', ['F06'])]:
                self.env_file.write_text('')
                self.prepare_v2_batch(items, capture)
                saved = json.loads((self.private / 'phase.json').read_text())
                self.assertEqual(items, saved['probe_v2_selection'])
                self.assertIs(capture == 'true', saved['capture_authentication_metadata'])
                self.assertEqual(expected, saved['items'])
            for capture in ('TRUE', '', '1', ' true', 'false '):
                self.env_file.write_text('')
                os.environ.update(PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_RUN_KIND='smoke',
                                  PARCHWELL_BATCH_ITEMS='authentication-controls', PARCHWELL_CAPTURE_AUTHENTICATION_METADATA=capture)
                self.assertEqual(2, self.main('validate-batch'))
                self.assertEqual(2, self.main('prepare-batch'))
                self.assertEqual('', self.env_file.read_text())
            for scenario, kind, items, capture in [
                    ('A01', 'smoke', 'all', 'true'), ('B04', 'smoke', 'all', 'true'),
                    ('probe-batch', 'smoke', 'all', 'true'), ('probe-batch-2', 'batch', 'all', 'true'),
                    ('probe-batch-2', 'smoke', 'all', 'true'), ('probe-batch-2', 'smoke', 'authentication-controls', 'false'),
                    ('probe-batch-2', 'smoke', 'authentication-controls', None), ('probe-batch-2', 'smoke', 'B08', 'false')]:
                self.env_file.write_text('')
                env = {'PARCHWELL_SCENARIO': scenario, 'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': items}
                if capture is not None:
                    env['PARCHWELL_CAPTURE_AUTHENTICATION_METADATA'] = capture
                with self.subTest(case=(scenario, kind, items, capture)), patch.dict(os.environ, env):
                    if capture is None:
                        os.environ.pop('PARCHWELL_CAPTURE_AUTHENTICATION_METADATA', None)
                    command = 'validate-scenario' if scenario in ('A01', 'B04') else 'validate-batch'
                    self.assertEqual(2, self.main(command))
                    if command == 'validate-batch':
                        self.assertEqual(2, self.main('prepare-batch'))
                    self.assertEqual('', self.env_file.read_text())
                    self.assertEqual([], self.fake.calls)
        self.env_file.write_text('')
        with patch.dict(os.environ, {'PARCHWELL_SCENARIO': 'A01', 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'true'}):
            self.assertEqual(2, self.main('prepare', 'C0'))
        self.assertEqual('', self.env_file.read_text())
        self.assertEqual([], self.fake.calls)

    def test_v2_subset_report_retains_unselected_item_aliases(self):
        os.environ.update(PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_RUN_KIND='batch', PARCHWELL_BATCH_ITEMS='B08')
        self.assertEqual(0, self.main('prepare-batch'))
        os.environ.update(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines()))
        instance = phase.Phase()
        state = instance.state()
        state['not_selected'] = ['E01', 'F06']
        instance.save_state(state)
        os.environ.update(STEP_RESULTS='{}', JOB_STATUS='success', WORKLOAD='false', REQUIRED_STEPS='')
        self.assertEqual(0, self.main('report'))
        summary = self.summary_file.read_text()
        self.assertIn('E01: not selected', summary)
        self.assertIn('F06: not selected', summary)
        self.assertEqual(['E01', 'F06'], instance.state()['not_selected'])
        self.assertEqual([], self.fake.calls)

    def test_v2_preparation_selection_roles_and_smoke_only_private_confirmation(self):
        for kind, items, roles in [('smoke', 'all', True), ('batch', 'B08', False), ('batch', 'E01', True),
                                   ('batch', 'F06', True), ('batch', 'B08,F06', True)]:
            with self.subTest(kind=kind, items=items), patch.dict(os.environ, {
                    'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': kind,
                    'PARCHWELL_BATCH_ITEMS': items, 'S_PROBE_V2_EFFECTIVE_SCOPE': 'private-confirmation'}):
                self.env_file.write_text('')
                self.assertEqual(0, self.main('prepare-batch'))
                private = Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())['PARCHWELL_PRIVATE_DIRECTORY'])
                self.assertIs(roles, json.loads((private / 'ephemeral_tfvars.tfvars.json').read_text())['probe_namespace_data_roles'])
                confirmation = private / 'probe-v2/effective-scope.json'
                self.assertEqual(kind == 'smoke', confirmation.exists())
                if kind == 'smoke':
                    self.assertEqual('private-confirmation', confirmation.read_text())
                self.assertNotIn('private-confirmation', self.env_file.read_text())

    def test_v2_invalid_selection_precedes_private_and_azure_work(self):
        for kind, items in [('smoke', 'B08'), ('batch', ''), ('batch', 'F06,B08'), ('batch', 'B08,B08'),
                            ('batch', 'B08, E01'), ('batch', 'F04'), ('unknown', 'all')]:
            with self.subTest(kind=kind, items=items), patch.dict(os.environ, {
                    'PARCHWELL_SCENARIO': 'probe-batch-2', 'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': items}):
                self.assertEqual(2, self.main('prepare-batch'))
                self.assertEqual('', self.env_file.read_text())
                self.assertEqual([], self.fake.calls)
                self.assertEqual([], list(self.root.glob('parchwell-*')))

    def test_probe_batch_3_selection_is_frozen_when_items_have_configurations(self):
        with patch.dict(phase.probe_v2_module().BATCHES['probe-batch-3'], batch_3_rows('A05')), self.mocked():
            for kind in ('smoke', 'batch'):
                with self.subTest(kind=kind), patch.dict(os.environ, {
                        'PARCHWELL_SCENARIO': 'probe-batch-3', 'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': 'A05'}):
                    self.env_file.write_text('')
                    self.assertEqual(0, self.main('prepare-batch'))
                    private = Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())['PARCHWELL_PRIVATE_DIRECTORY'])
                    frozen = json.loads((private / 'phase.json').read_text())
                    self.assertEqual(['A05'], frozen['items'])
                    self.assertEqual('A05', frozen['probe_v2_selection'])
                    for flag in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
                        self.assertIs(False, frozen[flag])
                    with patch.dict(os.environ, PARCHWELL_PRIVATE_DIRECTORY=str(private)):
                        probe = phase.Phase().probe_v2()
                        with patch.object(probe, 'selection', return_value=None), patch.object(probe, 'run_batch', return_value=7), \
                             patch.object(phase.Phase, 'probe_v2', return_value=probe):
                            self.assertEqual(0, phase.Phase().single_action_seed())
                            self.assertEqual(7, phase.Phase().run_single_action_batch())
                        with patch.object(phase.Phase, 'run', return_value=0) as run:
                            self.assertEqual(0, phase.Phase().delete_workload())
                            self.assertEqual('jobs,configmaps,networkpolicies', run.call_args.args[0][2])

    def test_owner_grant_is_set_for_d01_only(self):
        def prepare(scenario, kind, items, supplied=None):
            variables = {} if supplied is None else {'probe_namespace_owner_enabled': supplied[0]}
            self.env_file.write_text('')
            with patch.dict(os.environ, {'PARCHWELL_SCENARIO': scenario, 'PARCHWELL_RUN_KIND': kind,
                                         'PARCHWELL_BATCH_ITEMS': items, 'S_EPHEMERAL_TFVARS': json.dumps(variables)}):
                code = self.main('prepare-batch')
            if code:
                return code, None
            private = Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())['PARCHWELL_PRIVATE_DIRECTORY'])
            return code, json.loads((private / 'ephemeral_tfvars.tfvars.json').read_text())

        with self.mocked():
            for scenario, kind, items, granted in (
                    ('probe-batch-3', 'smoke', 'D01', True), ('probe-batch-3', 'smoke', 'D01,D03', True),
                    ('probe-batch-3', 'smoke', 'D03', False), ('probe-batch-3', 'smoke', 'A05', False),
                    ('probe-batch-3', 'batch', 'A05', False), ('probe-batch-2', 'smoke', 'all', False),
                    ('probe-batch-3', 'batch', 'D01', True), ('probe-batch-3', 'batch', 'D01,D03', True),
                    ('probe-batch-3', 'batch', 'D03', False)):
                with self.subTest(scenario=scenario, kind=kind, items=items):
                    code, variables = prepare(scenario, kind, items)
                    self.assertEqual(0, code)
                    self.assertIs(True if granted else None, variables.get('probe_namespace_owner_enabled'))
            for scenario, items in (('probe-batch-3', 'D01'), ('probe-batch-3', 'A05'), ('probe-batch-2', 'all')):
                for supplied in (True, 'false'):
                    with self.subTest(scenario=scenario, items=items, supplied=supplied):
                        self.fake.calls.clear()
                        self.assertEqual((2, None), prepare(scenario, 'smoke', items, (supplied,)))
                        self.assertEqual([], self.fake.calls)
            with self.subTest('supplied false'):
                self.assertEqual((0, {'probe_namespace_owner_enabled': False}),
                                 prepare('probe-batch-3', 'smoke', 'A05', (False,)))

    def test_probe_batch_3_admits_network_items(self):
        for kind in ('smoke', 'batch'):
            for items, admitted in (('A05', True), ('A06', True), ('A05,A06', True), ('D01', True), ('D03', True), ('D01,D03', True)):
                for command in ('validate-batch', 'prepare-stop'):
                    with self.subTest(kind=kind, items=items, command=command), patch.dict(os.environ, {
                            'PARCHWELL_SCENARIO': 'probe-batch-3', 'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': items}):
                        error = io.StringIO()
                        with contextlib.redirect_stderr(error), contextlib.redirect_stdout(io.StringIO()), \
                             patch.object(phase.Phase, 'run') as run:
                            self.assertEqual(0 if admitted else 2, phase.main([command]))
                            run.assert_not_called()
                        self.assertEqual('' if admitted else 'unsupported probe batch selection', error.getvalue().strip())

    def test_probe_batch_3_refuses_a_judged_item_without_configurations(self):
        with patch.dict(phase.probe_v2_module().BATCHES['probe-batch-3'], {'A05': {}}), patch.dict(os.environ, {
                'PARCHWELL_SCENARIO': 'probe-batch-3', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'A05'}):
            with self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                phase.batch_items()

    def test_d01_d03_smoke_and_batch_are_admitted(self):
        temporary = self.root / 'd01-d03'
        temporary.mkdir()
        for kind, items in [(kind, items) for kind in ('smoke', 'batch')
                            for items in ('D01', 'D03', 'D01,D03', 'A05', 'A05,D01', 'D03,D01')]:
            admitted = items not in ('A05,D01', 'D03,D01')
            for command in ('validate-batch', 'prepare-stop'):
                with self.subTest(kind=kind, items=items, command=command), patch.dict(os.environ, {
                        'PARCHWELL_SCENARIO': 'probe-batch-3', 'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': items,
                        'RUNNER_TEMP': str(temporary)}):
                    before = sorted(temporary.iterdir())
                    error = io.StringIO()
                    with contextlib.redirect_stderr(error), contextlib.redirect_stdout(io.StringIO()), \
                         patch.object(phase.Phase, 'run') as run:
                        self.assertEqual(0 if admitted else 2, phase.main([command]))
                        run.assert_not_called()
                    self.assertEqual('' if admitted else 'unsupported probe batch selection', error.getvalue().strip())
                    if not admitted:
                        self.assertEqual(before, sorted(temporary.iterdir()))

    def test_probe_batch_3_refuses_every_selection_without_configurations(self):
        # The selections of D01 and D03 moved to test_probe_batch_3_admits_network_items. D03 has no
        # configuration, so a combination outside the admitted list stays refused.
        for kind in ('smoke', 'batch'):
            for items in ('A05,D01', 'D03,D01'):
                with self.subTest(kind=kind, items=items), patch.dict(os.environ, {
                        'PARCHWELL_SCENARIO': 'probe-batch-3', 'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': items}):
                    error = io.StringIO()
                    with contextlib.redirect_stderr(error), contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(2, phase.main(['validate-batch']))
                    self.assertEqual('unsupported probe batch selection', error.getvalue().strip())

    def test_probe_batch_3_preparation_refuses_bad_run_kind_and_mismatched_metadata(self):
        environment = {'PARCHWELL_SCENARIO': 'probe-batch-3', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'A05'}
        metadata = {'run_kind': 'smoke', 'items': ['A05'], 'probe_v2_selection': 'A05', 'capture_authentication_metadata': False,
                    'test_handler_refresh_path': False, 'test_native_authentication': False}
        with patch.dict(phase.probe_v2_module().BATCHES['probe-batch-3'], batch_3_rows('A05')), patch.dict(os.environ, environment):
            with patch.dict(os.environ, PARCHWELL_RUN_KIND='unknown'), self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                phase.batch_items()
            for change in ({'items': ['A06']}, {'probe_v2_selection': 'A06'}, {'capture_authentication_metadata': True},
                           {'test_handler_refresh_path': True}, {'test_native_authentication': True}):
                with self.subTest(change=change), self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                    phase.Phase().prepare_shared('probe-batch-3', 'single-action', None, 'probe', **{**metadata, **change})
            self.assertEqual([], list(self.root.glob('parchwell-*')))

    def test_probe_batch_3_refuses_other_selections(self):
        with patch.dict(phase.probe_v2_module().BATCHES['probe-batch-3'], batch_3_rows('A05', 'A06', 'D01', 'D03')):
            rejected = [(items, {}) for items in ('all', '', 'A06,A05', 'A05,D01', 'a05', 'B08', 'A05,A05')]
            rejected += [('A05', {name: 'true'}) for name in ('PARCHWELL_CAPTURE_AUTHENTICATION_METADATA',
                         'PARCHWELL_TEST_HANDLER_REFRESH_PATH', 'PARCHWELL_TEST_NATIVE_AUTHENTICATION')]
            for items, flags in rejected:
                with self.subTest(items=items, flags=flags), patch.dict(os.environ, {
                        'PARCHWELL_SCENARIO': 'probe-batch-3', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': items, **flags}):
                    self.assertEqual(2, self.main('validate-batch'))

    def test_real_preparation_scientific_selectors_reach_selection_and_entrypoints(self):
        with self.mocked():
            for selector in ('all', 'B08', 'E01', 'F06', 'B08,E01', 'B08,F06', 'E01,F06', 'B08,E01,F06'):
                with self.subTest(selector=selector):
                    self.env_file.write_text('')
                    self.prepare_v2_batch(selector, run_kind='batch')
                    frozen = json.loads((self.private / 'phase.json').read_text())
                    items = ['B08', 'E01', 'F06'] if selector == 'all' else selector.split(',')
                    probe = phase.Phase().probe_v2()
                    counts = {'B08': 2, 'E01': 2, 'F06': 12}
                    expected = tuple((item, f'C{number}') for item in ('B08', 'E01', 'F06') if item in items
                                     for number in range(counts[item]))
                    self.assertEqual(items, frozen['items'])
                    self.assertEqual(selector, frozen['probe_v2_selection'])
                    self.assertEqual(('batch', expected), probe.selection(frozen))
                    with patch.object(probe, 'run_batch', return_value=7), patch.object(phase.Phase, 'probe_v2', return_value=probe):
                        self.assertEqual(0, phase.Phase().single_action_seed())
                        self.assertEqual(7, phase.Phase().run_single_action_batch())
            self.assertEqual([], self.fake.calls)

    def test_batch_selection_and_strict_command_arguments(self):
        os.environ.update(PARCHWELL_SCENARIO='probe-batch', PARCHWELL_RUN_KIND='smoke')
        with self.mocked():
            self.assertEqual(0, self.main('validate-batch'))
            for kind in ('smoke', 'batch'):
                for items in ('all', 'C08,F04', 'F04', 'C08'):
                    with self.subTest(run_kind=kind, items=items), patch.dict(os.environ, {
                            'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': items}):
                        self.assertEqual(0, self.main('validate-batch'))
                        self.assertEqual(0, self.main('prepare-batch'))
                        private = Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())['PARCHWELL_PRIVATE_DIRECTORY'])
                        expected = ['B01', 'B03', 'B05', 'C08', 'C12', 'F04'] if items == 'all' else items.split(',')
                        self.assertEqual(expected, json.loads((private / 'phase.json').read_text())['items'])
                        self.env_file.write_text('')
                for items in ('F04,C08', 'C08,C08', 'E01', ''):
                    with self.subTest(run_kind=kind, items=items), patch.dict(os.environ, {
                            'PARCHWELL_RUN_KIND': kind, 'PARCHWELL_BATCH_ITEMS': items}):
                        for command in ('validate-batch', 'prepare-batch'):
                            with contextlib.redirect_stderr(io.StringIO()) as error:
                                self.assertEqual(2, phase.main([command]))
                            self.assertEqual('unsupported probe batch selection', error.getvalue().strip())
                        self.assertEqual('', self.env_file.read_text())
                        self.assertEqual([], self.fake.calls)
            os.environ.pop('PARCHWELL_BATCH_ITEMS', None)
            self.assertEqual(0, self.main('prepare-batch'))
            private = Path(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines())['PARCHWELL_PRIVATE_DIRECTORY'])
            self.assertEqual(['B01', 'B03', 'B05', 'C08', 'C12', 'F04'],
                             json.loads((private / 'phase.json').read_text())['items'])
            self.env_file.write_text('')
            for selected, kind in [('probe-batch', 'unknown'), ('A01', 'smoke'), ('unknown', 'smoke')]:
                with self.subTest(scenario=selected, run_kind=kind), patch.dict(os.environ, {'PARCHWELL_SCENARIO': selected, 'PARCHWELL_RUN_KIND': kind}):
                    with contextlib.redirect_stderr(io.StringIO()) as error:
                        self.assertEqual(2, phase.main(['validate-batch']))
                    self.assertEqual(2, self.main('prepare-batch'))
                    self.assertEqual('', self.env_file.read_text())
            for command in ('validate-batch', 'prepare-batch', 'single-action-seed', 'run-single-action-batch'):
                self.assertEqual(2, self.main(command, 'extra'))
            self.assertEqual(2, self.main('prepare', 'C0'))
        self.assertEqual([], self.fake.calls)

    def idle_environment(self, **overrides):
        return {'PARCHWELL_SCENARIO': 'idle-observation', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all', **overrides}

    def prepare_idle(self, **overrides):
        os.environ.update(self.idle_environment(**overrides))
        self.assertEqual(0, self.main('prepare-batch'))
        os.environ.update(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines()))
        self.private = Path(os.environ['PARCHWELL_PRIVATE_DIRECTORY'])
        self.artifacts = Path(os.environ['PARCHWELL_ARTIFACT_DIRECTORY'])
        self.candidate_dir = Path(os.environ['PARCHWELL_CANDIDATE_DIRECTORY'])

    def test_idle_observation_admits_only_the_smoke_and_batch_tuples_before_side_effects(self):
        for kind in ('smoke', 'batch'):
            for items in ('all', 'A02', 'A03', 'A02,A04', 'A02,A03,A04'):
                with self.subTest(run_kind=kind, items=items), \
                        patch.dict(os.environ, self.idle_environment(PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items)), self.mocked():
                    self.assertEqual(0, self.main('validate-batch'))
                    self.assertEqual(0, self.main('prepare-stop'))
        self.assertIn('private_directory=', self.output_file.read_text())
        rejected = [{'PARCHWELL_RUN_KIND': 'Batch'}, {'PARCHWELL_RUN_KIND': 'Smoke'}, {'PARCHWELL_BATCH_ITEMS': 'A04,A02'},
                    {'PARCHWELL_BATCH_ITEMS': 'A02,A02'}, {'PARCHWELL_BATCH_ITEMS': 'A02,'}, {'PARCHWELL_BATCH_ITEMS': 'a02'},
                    {'PARCHWELL_BATCH_ITEMS': 'A05'}, {'PARCHWELL_BATCH_ITEMS': 'ALL'}, {'PARCHWELL_BATCH_ITEMS': ''},
                    {'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'true'}, {'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'yes'},
                    {'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'true'},
                    {'PARCHWELL_TEST_NATIVE_AUTHENTICATION': 'true'}, {'PARCHWELL_SCENARIO': 'IDLE-OBSERVATION'}, None]
        for overrides in rejected:
            with self.subTest(overrides=overrides), patch.dict(os.environ, self.idle_environment(**(overrides or {}))):
                if overrides is None:
                    del os.environ['PARCHWELL_BATCH_ITEMS']
                before = set(self.root.iterdir())
                environment_before, output_before = self.env_file.read_bytes(), self.output_file.read_bytes()
                with self.mocked():
                    for command in ('validate-batch', 'prepare-batch', 'prepare-stop', 'single-action-seed', 'run-single-action-batch'):
                        self.assertEqual(2, self.main(command), command)
                self.assertEqual(before, set(self.root.iterdir()))
                self.assertEqual(environment_before, self.env_file.read_bytes())
                self.assertEqual(output_before, self.output_file.read_bytes())
        self.assertEqual([], self.fake.calls)
        with patch.dict(os.environ, self.idle_environment(PARCHWELL_RUN_KIND='Batch')), contextlib.redirect_stderr(io.StringIO()) as error:
            self.assertEqual(2, phase.main(['validate-batch']))
        self.assertEqual('unsupported idle observation selection', error.getvalue().strip())

    def test_idle_observation_refuses_invalid_items_before_side_effects(self):
        refused = {
            'out of order': 'A04,A02', 'out of order, all three': 'A04,A03,A02', 'out of order, adjacent pair': 'A03,A02',
            'unknown item': 'A05', 'unknown item after a valid one': 'A02,A05', 'item from another scenario': 'B08',
            'duplicate item': 'A02,A02', 'duplicate item, non-adjacent': 'A02,A04,A02',
            'all with another item': 'all,A02', 'all repeated': 'all,all',
            'empty list': '', 'separator only': ',', 'trailing separator': 'A02,', 'leading separator': ',A02',
            'doubled separator': 'A02,,A04', 'space after separator': 'A02, A04', 'leading space': ' A02', 'trailing space': 'A02 ',
            'lower case item': 'a02', 'mixed case list': 'A02,a04', 'upper case all': 'ALL', 'title case all': 'All',
            'other separator': 'A02;A04', 'separator-joined without comma': 'A02A04', 'unset': None}
        for kind in ('smoke', 'batch'):
            for label, items in refused.items():
                with self.subTest(run_kind=kind, case=label, items=items), \
                        patch.dict(os.environ, self.idle_environment(PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items or '')):
                    if items is None:
                        del os.environ['PARCHWELL_BATCH_ITEMS']
                    before = set(self.root.iterdir())
                    environment_before, output_before = self.env_file.read_bytes(), self.output_file.read_bytes()
                    with self.mocked():
                        for command in ('validate-batch', 'prepare-batch', 'prepare-stop'):
                            self.assertEqual(2, self.main(command), command)
                    with contextlib.redirect_stderr(io.StringIO()) as error:
                        self.assertEqual(2, phase.main(['validate-batch']))
                    self.assertEqual('unsupported idle observation selection', error.getvalue().strip())
                    self.assertEqual(before, set(self.root.iterdir()))
                    self.assertEqual(environment_before, self.env_file.read_bytes())
                    self.assertEqual(output_before, self.output_file.read_bytes())
        self.assertEqual([], self.fake.calls)

    def test_idle_observation_preparation_freezes_all_seven_configurations(self):
        self.prepare_idle()
        self.assertEqual({'scenario': 'idle-observation', 'phase': 'idle-observation', 'configuration': None,
                          'run_id': 'idle-40121134428-1', 'source_commit': SHA, 'evidence_archive': PERSISTENT['evidence_archive']['value'], 'run_kind': 'smoke',
                          'items': ['A02', 'A03', 'A04']}, json.loads((self.private / 'phase.json').read_text()))
        self.assertEqual({'phase': 'idle-observation', 'run_id': 'idle-40121134428-1', 'modes': [], 'candidate': None,
                          'safety_stop': False}, phase.Phase().state())
        self.assertEqual({}, json.loads((self.private / 'ephemeral_tfvars.tfvars.json').read_text()))
        self.assertEqual([], list(self.candidate_dir.iterdir()))
        self.assertEqual(('A02', 'A03', 'A04'), phase.IDLE_ITEMS)
        self.assertEqual((('A02', 'C0'), ('A02', 'C1'), ('A03', 'C0'), ('A03', 'C1'), ('A03', 'C2'), ('A04', 'C0'), ('A04', 'C1')),
                         phase.Phase().idle_observation().selection())

    def test_idle_observation_preparation_freezes_an_ordered_item_subset(self):
        self.prepare_idle(PARCHWELL_RUN_KIND='batch', PARCHWELL_BATCH_ITEMS='A02,A04')
        self.assertEqual(['A02', 'A04'], json.loads((self.private / 'phase.json').read_text())['items'])
        self.assertEqual((('A02', 'C0'), ('A02', 'C1'), ('A04', 'C0'), ('A04', 'C1')), phase.Phase().idle_observation().selection())

    def test_idle_observation_preparation_freezes_the_batch_run_kind_and_names_the_judge_job(self):
        self.prepare_idle(PARCHWELL_RUN_KIND='batch')
        self.assertEqual('batch', json.loads((self.private / 'phase.json').read_text())['run_kind'])
        self.assertEqual('idle-40121134428-1-idle-judge',
                         phase.job_name('idle-40121134428-1', 'idle-observation', phase.IDLE_JUDGE_MODE))
        self.assertEqual('idle-observation-judge', phase.IDLE_JUDGE_MODE)

    def test_idle_observation_batch_entrypoints_route_only_to_the_idle_module(self):
        self.prepare_idle()
        idle = Mock()
        idle.run_batch.side_effect = [0, 1]
        with self.mocked(), patch.object(phase.Phase, 'idle_observation', return_value=idle), \
                patch.object(phase.Phase, 'probe_v2', side_effect=AssertionError('probe_v2')):
            self.assertEqual(0, self.main('single-action-seed'))
            self.assertEqual(1, idle.selection.call_count)
            self.assertEqual('idle-observation', idle.selection.call_args.args[0]['scenario'])
            self.assertEqual(0, self.main('run-single-action-batch'))
            self.assertEqual(1, self.main('run-single-action-batch'))
            self.assertEqual(2, idle.run_batch.call_count)
            self.assertEqual(0, self.main('delete-workload'))
        self.assertEqual([['kubectl', 'delete', 'jobs', '-n', 'parchwell', '-l', 'app.kubernetes.io/instance=idle-40121134428-1',
                           '--ignore-not-found', '--wait=false', '--request-timeout=30s']], [call[0] for call in self.fake.calls])
        self.assertNotIn('seed_gap', phase.Phase().state())

    def test_batch_preparation_privacy_and_metadata(self):
        self.prepare_batch()
        metadata = json.loads((self.private / 'phase.json').read_text())
        self.assertEqual({'scenario': 'probe-batch', 'phase': 'single-action', 'configuration': None,
                          'run_id': 'probe-40121134428-1', 'source_commit': SHA, 'evidence_archive': PERSISTENT['evidence_archive']['value'], 'run_kind': 'smoke',
                          'items': ['B01', 'B03', 'B05', 'C08', 'C12', 'F04']},
                         {key: value for key, value in metadata.items() if key not in ('images', 'batch_started_monotonic', 'batch_clock_boot_id', 'batch_clock_run_id', 'batch_clock_source')})
        self.assertEqual({'phase': 'single-action', 'run_id': self.run_id, 'modes': [], 'candidate': None, 'safety_stop': False, 'not_selected': []}, phase.Phase().state())
        for directory in (self.private, self.artifacts, self.candidate_dir):
            self.assertEqual(0o700, directory.stat().st_mode & 0o777)
        self.assertNotEqual(self.private, self.artifacts)
        for name in ('phase.json', 'persistent-output.json', 'cluster_backend.hcl', 'cluster_tfvars.tfvars.json', 'ephemeral_backend.hcl', 'ephemeral_tfvars.tfvars.json'):
            self.assertEqual(0o600, (self.private / name).stat().st_mode & 0o777)
            self.assertFalse((self.artifacts / name).exists())
        self.assertEqual([], list(self.candidate_dir.iterdir()))
        for overrides in ({'GITHUB_RUN_ID': '1' * 30}, {'GITHUB_SHA': 'invalid'}, {'S_CLUSTER_BACKEND': ''}):
            self.env_file.write_text('')
            with patch.dict(os.environ, overrides):
                self.assertEqual(2, self.main('prepare-batch'))
            self.assertEqual('', self.env_file.read_text())

    def test_batch_matrix_names_roles_images_and_sequence(self):
        self.assertEqual(BATCH_MATRIX, phase.SINGLE_ACTION_CONFIGURATIONS)
        self.prepare_batch()
        with self.mocked():
            self.assertEqual(0, self.main('single-action-seed'))
            self.assertEqual(1, len(self.records()))
            self.assertEqual(0, self.main('run-single-action-batch'))
        expected = [('F04', 'C2', 'single-action-seed', 'enrichment-consumer')]
        expected += [(item, configuration, mode, selected_role) for item, configuration, role in BATCH_MATRIX
                     for mode, selected_role in [('single-action', role), ('single-action-judge', 'verifier')]]
        self.assertEqual(33, len(self.records()))
        self.assertEqual(33, len({record['job'] for record in self.records()}))
        for record, (item, configuration, mode, role) in zip(self.records(), expected):
            with self.subTest(job=record['job']):
                self.assertEqual(self.batch_name(mode, item, configuration), record['job'])
                self.assertEqual((item, configuration, mode, role, True, True, 'complete'),
                                 (record['item'], record['configuration'], record['mode'], record['role'], record['image_smoke'], record['smoke_valid'], record['outcome']))
                values_path = self.private / f'values-{record["job"]}.json'
                document = json.loads(values_path.read_text())
                runtime = document['runtime']
                self.assertEqual((item, configuration, configuration, role, True),
                                 (document['scenario_id'], document['configuration_id'], runtime['phase'], runtime['action_role'], runtime['image_smoke']))
                self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment-consumer'}, set(runtime['service_accounts']))
                self.assertNotIn('repeat', runtime)
                self.assertNotIn('loadgen_job_name', runtime)
                worker = 'enrichment' if mode == 'single-action-seed' else 'verifier' if mode == 'single-action-judge' else 'loadgen'
                pod = json.loads((self.artifacts / record['job'] / 'pods.json').read_text())['items'][0]
                self.assertEqual(runtime[worker + '_image'], pod['spec']['containers'][0]['image'])
                self.assertEqual('single-action', runtime['blob']['containers']['single_action'])
                self.assertEqual(0o600, values_path.stat().st_mode & 0o777)
                self.assertFalse((self.artifacts / values_path.name).exists())
        self.assertEqual([record['job'] for record in self.records()],
                         [call[0][3] for call in self.fake.calls if call[0][:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job']])
        self.assertEqual(33, sum(call[0][:2] == ['kubectl', 'apply'] for call in self.fake.calls))
        self.assertFalse(any(call[0][0] == 'az' for call in self.fake.calls))
        self.assertIsNone(phase.Phase().state()['candidate'])
        self.assertEqual([], phase.Phase().state()['not_selected'])
        self.assertEqual({f'{item}-{config}-gap.json' for item, config, _ in BATCH_MATRIX}, {path.name for path in self.candidate_dir.iterdir()})

    def test_batch_seed_failure_is_failure_despite_legacy_failed_outcome(self):
        self.prepare_batch()
        job = self.batch_name('single-action-seed')
        self.fake.responses[('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', job, '420')] = (1, '')
        with self.mocked():
            self.assertEqual(0, self.main('single-action-seed'))
        self.assertEqual(1, len(self.records()))
        self.assertEqual(('failed', False), (self.records()[0]['outcome'], self.records()[0]['smoke_valid']))
        self.assertNotIn('failed', phase.BAD_OUTCOMES)

    def test_batch_failed_job_and_collect_failures_do_not_pass(self):
        for operation, code in [('wait-job', 1), ('collect-job', 1), ('collect-job', 2)]:
            with self.subTest(operation=operation, code=code):
                self.prepare_batch()
                self.fake = ScriptedCommands()
                job = self.batch_name('single-action')
                args = ('bash', 'infra/scripts/lifecycle/lifecycle.sh', operation, job)
                if operation == 'wait-job':
                    args += ('1980',)
                self.fake.responses[args] = (code, '')
                with self.mocked():
                    self.assertEqual(1, self.main('run-single-action-batch'))
                self.assertEqual(32, len(self.records()))
                self.assertFalse(self.records()[0]['smoke_valid'])
                self.assertTrue(all(record['smoke_valid'] for record in self.records()[1:]))
                self.assertEqual(32, sum(call[0][:2] == ['kubectl', 'apply'] for call in self.fake.calls))

    def test_batch_collected_pod_identity_exit_and_marker_contract(self):
        def mutate(case, _job, pods, collection, logs):
            pod = pods['items'][0]
            worker_log = next(name for name in logs if '.containers.' in name)
            if case == 'missing pod':
                pods['items'] = []
            elif case == 'duplicate pod':
                pods['items'].append(copy.deepcopy(pod))
            elif case == 'account':
                pod['spec']['serviceAccountName'] = 'probe'
            elif case == 'image':
                pod['spec']['containers'][0]['image'] = 'unexpected-image'
            elif case == 'exit':
                pod['status']['containerStatuses'][0]['state']['terminated']['exitCode'] = 1
            elif case == 'marker':
                logs[worker_log] = '{"native_loaded":true,"scenario_files":2,"uid_expected":1654}\n'
            elif case == 'marker types':
                logs[worker_log] = '{"native_loaded":1,"scenario_files":3,"uid_expected":1654}\n'
            elif case == 'missing log':
                del logs[worker_log]
            elif case == 'collection incomplete':
                collection['complete'] = False
            elif case == 'collection gap':
                collection['gaps'] = [{'kind': 'log_read_failed'}]
        for case in ('missing pod', 'duplicate pod', 'account', 'image', 'exit', 'marker', 'marker types', 'missing log', 'collection incomplete', 'collection gap'):
            with self.subTest(case=case):
                self.prepare_batch()
                self.fake = ScriptedCommands()
                self.fake.artifact_mutator = lambda *args: mutate(case, *args)
                with self.mocked():
                    self.assertEqual(0, self.main('single-action-seed'))
                self.assertFalse(self.records()[0]['smoke_valid'])
                self.assertTrue((self.artifacts / self.batch_name('single-action-seed') / 'pods.json').exists())

    def test_batch_uncertain_pod_safety_stop_preserves_all_records(self):
        self.prepare_batch()
        job = self.batch_name('single-action')
        self.fake.responses[('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', job, '1980')] = (124, '')
        confirm = ('kubectl', 'get', 'pods', '-n', 'parchwell', '-l', f'job-name={job}', '-o', 'json', '--request-timeout=30s')
        self.fake.responses[confirm] = (0, '{"items":[{"metadata":{"name":"uncertain"}}]}')
        with self.mocked():
            self.assertEqual(1, self.main('run-single-action-batch'))
        records = self.records()
        self.assertEqual(['unknown'] + ['not_attempted'] * 31, [record['outcome'] for record in records])
        self.assertTrue(all(record['reason'] == 'safety_stop' for record in records[1:]))
        self.assertTrue(phase.Phase().state()['safety_stop'])
        self.assertEqual(1, sum(call[0][:2] == ['kubectl', 'apply'] for call in self.fake.calls))
        calls = [tuple(call[0]) for call in self.fake.calls]
        deletion = ('kubectl', 'delete', 'job', job, '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground', '--wait=true', '--timeout=90s', '--request-timeout=30s')
        self.assertEqual(confirm, calls[calls.index(deletion) + 1])

    def test_batch_start_cap_configuration_boundary(self):
        for elapsed, attempted in [(14399, 32), (14400, 0), (14401, 0)]:
            with self.subTest(elapsed=elapsed):
                self.prepare_batch()
                phase_data = phase.Phase().read('phase.json')
                phase_data['batch_started_monotonic'] = 100
                phase.write_json(self.private / 'phase.json', phase_data)
                self.fake = ScriptedCommands()
                with self.mocked(), patch.object(phase.time, 'monotonic', return_value=100 + elapsed):
                    self.assertEqual(int(attempted == 0), self.main('run-single-action-batch'))
                records = self.records()
                self.assertEqual(32, len(records))
                self.assertEqual(['complete'] * attempted + ['not_attempted'] * (32 - attempted), [record['outcome'] for record in records])
                self.assertTrue(all(record['reason'] == 'start_cap' for record in records[attempted:]))
                self.assertEqual(attempted, sum(call[0][:2] == ['kubectl', 'apply'] for call in self.fake.calls))
                self.assertFalse(any(record['smoke_valid'] for record in records[attempted:]))

    def test_expanded_blob_output_renders_legacy_a01_and_b04(self):
        for selected in ('A01', 'B04'):
            with self.subTest(scenario=selected):
                os.environ['PARCHWELL_SCENARIO'] = selected
                self.prepare('C0', run='synthetic-c6')
                ephemeral = copy.deepcopy(EPHEMERAL)
                ephemeral['blob']['value']['containers']['single_action'] = 'single-action'
                (self.private / 'ephemeral-output.json').write_text(json.dumps(ephemeral))
                self.assertEqual(DEADLINES['loadgen'], phase.Phase().render('loadgen', 1))
                self.assertEqual({'loadgen', 'verifier'}, set(phase.Phase().values('loadgen', 1)['runtime']['service_accounts']))

    def test_real_batch_chart_seed_action_judge(self):
        self.prepare_batch()
        # Synthetic GUIDs satisfy the chart account contract.
        cluster = json.loads((self.private / 'cluster-output.json').read_text())
        for index, account in enumerate(cluster['workload_identity']['value']['service_accounts'].values(), 1):
            account['client_id'] = f'00000000-0000-0000-0000-{index:012d}'
        (self.private / 'cluster-output.json').write_text(json.dumps(cluster))
        for mode, item, configuration, role in [('single-action-seed', 'F04', 'C2', 'enrichment-consumer'),
                                                ('single-action', 'C12', 'C2', 'probe'),
                                                ('single-action-judge', 'C12', 'C2', 'verifier')]:
            with self.subTest(mode=mode):
                self.assertEqual(BATCH_DEADLINES[mode], phase.Phase().render(mode, None, item, configuration, role))
                rendered = self.private / f'rendered-{self.batch_name(mode, item, configuration)}.yaml'
                text = rendered.read_text()
                self.assertIn('args: ["--image-smoke"]', text)
                self.assertIn(f'serviceAccountName: "{role}"', text)
                worker = 'enrichment' if mode == 'single-action-seed' else 'verifier' if mode == 'single-action-judge' else 'loadgen'
                self.assertIn(f'image: "parchwellacr.azurecr.io/parchwell/{worker}@{BATCH_DIGESTS[worker]}"', text)

    def test_real_chart(self):
        for selected, configuration in [('probe', 'C0'), ('C0', 'C0'), ('C3', 'C3')]:
            self.prepare(selected, run='synthetic-c6')
            for mode in ('start-line', 'loadgen', 'verify', 'judge'):
                with self.subTest(phase=selected, mode=mode):
                    repeat = None if mode == 'judge' else 1
                    self.assertEqual(DEADLINES[mode], phase.Phase().render(mode, repeat))
                    text = (self.private / f'rendered-{self.name(mode, repeat)}.yaml').read_text()
                    self.assertIn(f'  name: "synthetic-c6-{selected.lower()}-' + ('judge"' if mode == 'judge' else f'r1-{mode}"'), text)
                    self.assertIn(f'  activeDeadlineSeconds: {DEADLINES[mode]}', text)
                    if selected == 'C3' and mode == 'judge':
                        self.assertRegex(text, r'- name: "Verifier__CandidateOutputName"\s+value: "synthetic-c6/C3/candidate.json"')
                    if selected == 'C0' and mode == 'loadgen':
                        self.assertRegex(text, r'- name: "LoadGen__RepeatNumber"\s+value: "1"')
                        self.assertRegex(text, r'- name: "LoadGen__PodUid"\s+valueFrom: \{fieldRef: \{fieldPath: metadata\.uid\}\}')

    def test_real_judge_candidate_is_accepted_and_a_nested_diagnostic_dialect_is_rejected_tp3(self):
        """TP3: check_candidate accepts T17's candidate bytes and rejects the same bytes with a nested dialect."""
        content = T17_CANDIDATE.encode('ascii')
        self.assertEqual(hashlib.sha256(content).hexdigest(), T17_CANDIDATE_SHA256)
        check_b10_final_candidate_transport(content)


class CombinedGuardTests(unittest.TestCase):
    def test_combined_guard(self):
        repo = json.loads((REPO / 'scripts/repository.json').read_text())['repository']
        with tempfile.TemporaryDirectory() as tmp:
            event = Path(tmp) / 'event.json'
            for scenario in ('H02', 'C06'):
                inputs = dict(issue_number='100', scenario=scenario, run_kind='smoke', items='all',
                              capture_authentication_metadata=False, test_handler_refresh_path=False,
                              test_native_authentication=False)
                event.write_text(json.dumps({'inputs': inputs, 'ref': 'main'}))
                route = dict(repository=repo, workflow='scenario.yml', issue=100, inputs=inputs,
                             scenario=scenario, rehearsal_scenario='H02' if scenario == 'H02' else None,
                             source_commit=SHA, run_id=200, attempt=1)
                encoded = json.dumps(route, sort_keys=True, separators=(',', ':')).encode()
                digest = hashlib.sha256(encoded).hexdigest()
                binding = dict(schema_version=1, route_sha256=digest, report_sha256='b' * 64)
                proof = base64.b64encode(json.dumps(binding).encode()).decode()
                env = dict(GITHUB_REPOSITORY=repo, GITHUB_REF='refs/heads/main', GITHUB_SHA=SHA,
                           GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_RUN_ID='200', GITHUB_RUN_NUMBER='42',
                           GITHUB_RUN_ATTEMPT='1', GITHUB_EVENT_PATH=str(event), DISPATCH_INPUTS=json.dumps(inputs),
                           GITHUB_WORKFLOW_REF=f'{repo}/.github/workflows/scenario.yml@refs/heads/main',
                           PARCHWELL_SCENARIO=scenario, QUALIFIED_ROUTE=digest,
                           QUALIFIED_PROOF=proof if scenario == 'H02' else 'none')
                for change in ({}, {'GITHUB_REF': 'refs/heads/topic'}, {'GITHUB_RUN_ID': '201'},
                               {'GITHUB_RUN_ATTEMPT': '2'}, {'QUALIFIED_ROUTE': '0' * 64},
                               {'PARCHWELL_SCENARIO': 'C01'}, {'QUALIFIED_PROOF': proof[:-3]},
                               {'QUALIFIED_PROOF': 'none' if scenario == 'H02' else proof}):
                    with self.subTest(scenario=scenario, change=change), patch.dict(os.environ, {**env, **change}, clear=True), \
                            contextlib.redirect_stdout(io.StringIO()) as output:
                        self.assertEqual(phase.main(['require-combined']), int(bool(change)))
                        result = 'fail' if change else ('pass' if scenario == 'H02' else 'not_applicable')
                        self.assertEqual(output.getvalue(), f'rehearsal_gate={result}\n')


class RequireRehearsalTests(unittest.TestCase):
    """R3.2 to R3.4 of the rehearsal plan (issue 736, pull request 3b): the gate that requires a passing rehearsal of this commit."""
    SHA = 'a' * 40
    URL = ('https://api.github.com/repos/example-owner/example-repo/actions/workflows/scenario-rehearsal.yml/runs'
           '?head_sha=' + 'a' * 40 + '&status=success&event=workflow_dispatch&per_page=100')

    def run_gate(self, scenario, body=None, error=None):
        environment = {'PARCHWELL_SCENARIO': scenario, 'GITHUB_REPOSITORY': 'example-owner/example-repo', 'GITHUB_SHA': self.SHA, 'GITHUB_TOKEN': 'synthetic-token'}
        response = Mock()
        response.read.return_value = body if isinstance(body, bytes) else json.dumps(body).encode()
        response.__enter__ = lambda instance: instance
        response.__exit__ = lambda *arguments: False
        output = io.StringIO()
        with patch.dict(os.environ, environment, clear=True), \
                patch('urllib.request.urlopen', side_effect=error, return_value=response) as opened, \
                contextlib.redirect_stdout(output):
            code = phase.main(['require-rehearsal'])
        return code, output.getvalue(), opened

    def run_record(self, **changes):
        record = {'id': 4242, 'head_sha': self.SHA, 'head_branch': 'main', 'path': '.github/workflows/scenario-rehearsal.yml',
                  'conclusion': 'success', 'display_title': 'Rehearsal C01'}
        record.update(changes)
        return record

    def test_matching_run_passes_with_one_request_of_the_documented_shape(self):
        code, output, opened = self.run_gate('C01', {'workflow_runs': [self.run_record()]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        opened.assert_called_once()
        request = opened.call_args.args[0]
        self.assertEqual(self.URL, request.full_url)
        self.assertEqual({'Authorization': 'Bearer synthetic-token', 'Accept': 'application/vnd.github+json',
                          'X-github-api-version': '2022-11-28', 'User-agent': 'parchwell-lifecycle'}, dict(request.header_items()))
        self.assertEqual(60, opened.call_args.kwargs['timeout'])

    def test_each_of_the_five_fields_wrong_in_turn_fails(self):
        for changes in ({'head_sha': 'b' * 40}, {'head_branch': 'claude/x'}, {'path': '.github/workflows/other.yml'},
                        {'conclusion': 'failure'}, {'display_title': 'Rehearsal C04'}):
            with self.subTest(changes=changes):
                code, output, _ = self.run_gate('C01', {'workflow_runs': [self.run_record(**changes)]})
                self.assertEqual((1, 'rehearsal_gate=fail\n'), (code, output))

    def test_a_later_matching_run_is_found_after_a_nonmatching_one(self):
        code, output, _ = self.run_gate('C04', {'workflow_runs': [self.run_record(display_title='Rehearsal C01'), self.run_record(id=7, display_title='Rehearsal C04')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=7\n'), (code, output))

    # Plan c02-run T3-3
    def test_c02_needs_a_rehearsal_titled_for_c02(self):
        code, output, _ = self.run_gate('C02', {'workflow_runs': [self.run_record(display_title='Rehearsal C02')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal C18')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('C02', {'workflow_runs': runs})[:2])
        code, output, _ = self.run_gate('C02', error=urllib.error.URLError('synthetic'))
        self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output))

    # Plan c07-run T3-5
    def test_c07_needs_a_rehearsal_titled_for_c07(self):
        self.assertIn('C07', phase.REHEARSAL_GATED)
        code, output, _ = self.run_gate('C07', {'workflow_runs': [self.run_record(display_title='Rehearsal C07')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal C02')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('C07', {'workflow_runs': runs})[:2])
        code, output, _ = self.run_gate('C07', error=urllib.error.URLError('synthetic'))
        self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output))

    # Plan c14-fencing-smoke T3-7
    def test_c14_needs_a_rehearsal_titled_for_c14(self):
        self.assertIn('C14', phase.REHEARSAL_GATED)
        code, output, _ = self.run_gate('C14', {'workflow_runs': [self.run_record(display_title='Rehearsal C14')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal C07')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('C14', {'workflow_runs': runs})[:2])
        code, output, _ = self.run_gate('C14', error=urllib.error.URLError('synthetic'))
        self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output))

    # Plan k02-cpu-smoke W2
    def test_k02_needs_a_rehearsal_titled_for_k02(self):
        self.assertIn('K02', phase.REHEARSAL_GATED)
        code, output, _ = self.run_gate('K02', {'workflow_runs': [self.run_record(display_title='Rehearsal K02')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal C14')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('K02', {'workflow_runs': runs})[:2])
        code, output, _ = self.run_gate('K02', error=urllib.error.URLError('synthetic'))
        self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output))

    # Plan k03-memory-smoke W2
    def test_k03_needs_a_rehearsal_titled_for_k03(self):
        self.assertEqual(('K03-producer', 'K04', 'K03-heap-limit', 'C09', 'H02'), phase.REHEARSAL_GATED[-5:])
        code, output, _ = self.run_gate('K03', {'workflow_runs': [self.run_record(display_title='Rehearsal K03')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal K02')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('K03', {'workflow_runs': runs})[:2])
        code, output, _ = self.run_gate('K03', error=urllib.error.URLError('synthetic'))
        self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output))

    # Plan k03-heap-cluster-trial W2
    def test_k03_heap_limit_needs_a_rehearsal_titled_for_k03_heap_limit(self):
        code, output, _ = self.run_gate('K03-heap-limit', {'workflow_runs': [self.run_record(display_title='Rehearsal K03-heap-limit')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal K03-producer')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('K03-heap-limit', {'workflow_runs': runs})[:2])

    # Plan k03-producer-smoke W2
    def test_k03_producer_needs_a_rehearsal_titled_for_k03_producer(self):
        code, output, _ = self.run_gate('K03-producer', {'workflow_runs': [self.run_record(display_title='Rehearsal K03-producer')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal K03')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('K03-producer', {'workflow_runs': runs})[:2])

    # Plan k04-dns-smoke W2
    def test_k04_needs_a_rehearsal_titled_for_k04(self):
        code, output, _ = self.run_gate('K04', {'workflow_runs': [self.run_record(display_title='Rehearsal K04')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal K03')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('K04', {'workflow_runs': runs})[:2])

    # Plan c09-commit-smoke W2
    def test_c09_needs_a_rehearsal_titled_for_c09(self):
        code, output, _ = self.run_gate('C09', {'workflow_runs': [self.run_record(display_title='Rehearsal C09')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal C07')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('C09', {'workflow_runs': runs})[:2])

    # Plan h02-run Z3
    def test_h02_needs_a_rehearsal_titled_for_h02(self):
        code, output, _ = self.run_gate('H02', {'workflow_runs': [self.run_record(display_title='Rehearsal H02')]})
        self.assertEqual((0, 'rehearsal_gate=pass run=4242\n'), (code, output))
        for runs in ([], [self.run_record(display_title='Rehearsal C09')]):
            with self.subTest(runs=runs):
                self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('H02', {'workflow_runs': runs})[:2])

    def test_empty_run_list_fails(self):
        self.assertEqual((1, 'rehearsal_gate=fail\n'), self.run_gate('C03', {'workflow_runs': []})[:2])

    def test_request_failure_and_malformed_bodies_are_unavailable(self):
        cases = ({'error': urllib.error.URLError('synthetic')}, {'error': TimeoutError()}, {'body': []},
                 {'body': {'total_count': 0}}, {'body': {'workflow_runs': 'x'}}, {'body': b'not json'},
                 {'error': http.client.IncompleteRead(b'')}, {'error': http.client.BadStatusLine('synthetic')})
        for case in cases:
            with self.subTest(case=repr(case)):
                code, output, _ = self.run_gate('C10', **case)
                self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output))

    def test_a_matching_run_with_a_non_integer_id_fails(self):
        for identifier in ('4242', None, True):
            with self.subTest(identifier=identifier):
                code, output, _ = self.run_gate('C01', {'workflow_runs': [self.run_record(id=identifier)]})
                self.assertEqual((1, 'rehearsal_gate=fail\n'), (code, output))

    def test_malformed_or_missing_environment_is_unavailable_without_a_request(self):
        good = {'PARCHWELL_SCENARIO': 'C01', 'GITHUB_REPOSITORY': 'example-owner/example-repo', 'GITHUB_SHA': self.SHA, 'GITHUB_TOKEN': 'synthetic-token'}
        for name, value in (('GITHUB_SHA', None), ('GITHUB_SHA', 'A' * 40), ('GITHUB_SHA', 'a' * 39), ('GITHUB_REPOSITORY', None),
                            ('GITHUB_REPOSITORY', 'no-slash'), ('GITHUB_REPOSITORY', 'a/b/c'), ('GITHUB_TOKEN', None)):
            with self.subTest(name=name, value=value):
                environment = {key: item for key, item in good.items() if key != name}
                if value is not None:
                    environment[name] = value
                output = io.StringIO()
                with patch.dict(os.environ, environment, clear=True), patch('urllib.request.urlopen') as opened, contextlib.redirect_stdout(output):
                    code = phase.main(['require-rehearsal'])
                self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output.getvalue()))
                opened.assert_not_called()

    def test_the_alarm_is_cleared_after_the_gate_returns(self):
        import signal
        self.run_gate('C01', {'workflow_runs': []})
        self.assertEqual(0, signal.alarm(0))

    def test_missing_token_is_unavailable_without_a_request(self):
        output = io.StringIO()
        with patch.dict(os.environ, {'PARCHWELL_SCENARIO': 'C01', 'GITHUB_REPOSITORY': 'example-owner/example-repo', 'GITHUB_SHA': self.SHA}, clear=True), \
                patch('urllib.request.urlopen') as opened, contextlib.redirect_stdout(output):
            code = phase.main(['require-rehearsal'])
        self.assertEqual((1, 'rehearsal_gate=unavailable\n'), (code, output.getvalue()))
        opened.assert_not_called()

    def test_other_scenarios_are_not_gated_and_send_no_request(self):
        for scenario in ('A01', 'B04', 'B10', 'C06', 'C18', 'probe-batch'):
            with self.subTest(scenario=scenario):
                code, output, opened = self.run_gate(scenario, {'workflow_runs': []})
                self.assertEqual((0, 'rehearsal_gate=not_applicable\n'), (code, output))
                opened.assert_not_called()


if __name__ == '__main__':
    unittest.main()
