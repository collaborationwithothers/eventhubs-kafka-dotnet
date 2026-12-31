# Published inputs smoke

The published inputs smoke checks the private container `published-inputs` before anything is kept in it. It also checks that one stored judge input of each older published phase can still be read, and that the runner has enough free disk space. It judges nothing and copies no evidence.

[ADR-020](../adr/ADR-020.md) owns the container and its retention. Hari [allowed this smoke](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/344#issuecomment-8064845009) before the plan for re-judging published results is approved, because a plan that changes live infrastructure needs a live smoke run first ([factory-planning.md](../agents/factory-planning.md)).

## Before the run

1. Hari merges the pull request that adds the container.
2. Hari plans and applies `infra/persistent`. The plan adds one container, one role assignment on it, and one output. It changes no deletion rule.
3. The run is authorized under [factory-control.md "Scenario workflow dispatch"](../agents/factory-control.md#scenario-workflow-dispatch).

`PARCHWELL_PERSISTENT_OUTPUTS` does not need to change, because this workflow does not read it.

## What runs

The workflow [Published inputs smoke](../../.github/workflows/published-inputs-smoke.yml) has one trigger, `workflow_dispatch`. Its only required input is `issue_number`, the number of the GitHub issue that authorizes the run. It runs on `main` only, in the environment `parchwell-scenarios`, with the login steps of the C18 extract. It starts no cluster and applies no Terraform.

[`infra/scripts/rejudge/smoke.py`](../../infra/scripts/rejudge/smoke.py) runs these checks:

| Check | It passes when |
|---|---|
| `free_disk_space` | The runner's temporary folder (`RUNNER_TEMP`) has at least 5 GB free. The 5 GB is a policy value. |
| `archive_account` | The public archive manifest of K03 phase C1 matches its pinned SHA-256 and names the archive account. |
| `create` | A small synthetic blob, `smoke/<run id>-<attempt>.json`, is created in `published-inputs`. |
| `second_create_refused` | Storage refuses to create the same blob again with other content. |
| `content_unchanged` | The blob still has its first content. |
| `delete` | The blob is deleted. |
| `old_input_<result>_<phase>` | One consumer record of repeat 1 of that phase is read from `run-evidence` and matches its pinned size and SHA-256. There are 22, two for each of the 11 consumer results that the re-judge plan covers. |

A failed `create` skips the checks that need the blob. When storage may have stored it anyway, `delete` still runs, and it also passes if there is no blob. A failed `archive_account` skips every Azure check. Any other failure lets the rest run. The job fails when a check fails.

## The public report

The artifact `published-inputs-smoke-<run id>-<attempt>` holds one file, `published-inputs-smoke.json`, for 90 days. It has each check's name, outcome, reason and duration, and the free disk space in bytes. A reason is a fixed word, with a known storage error code when there is one. The report never holds the account name, blob content or the Azure CLI's own error text.

| Reason | What to look at |
|---|---|
| `create_failed_ContainerNotFound` | The Terraform change is not applied. |
| `create_failed_AuthorizationPermissionMismatch` | The role assignment is missing or has not taken effect yet. |
| `create_failed_AuthorizationFailure` | The network rules or the private endpoint may block the runner. |
| any reason ending in `timed_out` | The call was stopped before it finished. |
| any reason ending in `unrecognized` | The Azure CLI gave an error the script does not know. |
| `second_create_accepted` | Kept files could be overwritten. Do not keep anything in the container. |
| `delete_failed_...` | The synthetic blob may still be in the container. No rule deletes it, so Hari deletes it by hand. |
| `download_failed_BlobNotFound` for an old input | That phase's evidence is gone, at least in part. Tell Hari which result it is. |

## What it does not show

- It reads one file per phase. That says nothing certain about the phase's other files.
- It does not show that the 90-day rule spares the container. That rests on the rule's prefix, `run-evidence/`, and on the [documented prefix behaviour](https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure).
- The oldest evidence, of C03, passes 90 days on 2027-02-17. A run after that date can fail for it without any fault in the container.
