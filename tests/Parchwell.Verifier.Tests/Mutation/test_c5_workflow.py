"""Synthetic workflow-contract checks; these fixtures never invoke Stryker."""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from collections import namedtuple
from decimal import Decimal
from fractions import Fraction
from unittest.mock import patch

import c5_workflow as workflow
import c5_projection as projection


COMMIT = "1" * 40
TREE = "2" * 40
RUN_ID = "12345"
ATTEMPT = "2"
STATUSES = ("Killed", "Timeout", "Survived", "NoCoverage", "CompileError", "RuntimeError", "Ignored")
SPAN_END = 2147483647
SOURCE = "".join(f"    void M{i}()\n    {{\n    }}\n" for i in range(8)).encode()
FILTERED = {"status": "Ignored", "statusReason": "Removed by mutate filter"}
REPEAT = "VerifyRun/SingleAction/SingleActionRepeatJudgement.cs"
CONFIGURATION = "VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs"
IDLE = "VerifyRun/IdleObservation/IdleObservationJudgement.cs"
BATCH = "VerifyRun/LedgerBatch/BatchingEvidenceRecorder.cs"
RESTART_MANIFEST = "VerifyRun/Input/RestartManifestReader.cs"
WORKLOAD = "VerifyRun/A01/WorkloadRecorder.cs"
STATIC_SOURCE = SOURCE + b"    private static readonly int[] A=[1];\n"
MUTATE_FILTER = "Removed by mutate filter"
STATIC_PHASE = b"    private static readonly int[] A=[1];\n    bool B() => true;\n"
STATIC_PHASE_TWO = b"    private static readonly int[] A=[1];\n    private static readonly int[] C=[2];\n    bool B() => true;\n"
RPC_BYTES = b"Synthetic assertion\nSynthetic stack\ntime.duration-ms: 55\n"
EXPECTED_COMPANION_TARGETS = {
    "Common/Phase/B10FinalRegistrationReader.cs",
    "Judge/B10JudgeChecks.cs",
    "VerifyRun/A01/A01EvidenceRecorder.cs",
    "VerifyRun/A01/WorkloadRecorder.cs",
    "VerifyRun/B10Final/B10FinalSweepHandler.cs",
    "VerifyRun/IdleObservation/IdleObservationJudgement.cs",
    "VerifyRun/Input/B10PhaseRegistrationReader.cs",
    "VerifyRun/Input/RestartManifestReader.cs",
    "VerifyRun/Judgement/B10IntakeChecks.cs",
    "VerifyRun/Judgement/B10RepeatChecks.cs",
    "VerifyRun/LedgerBatch/BatchingEvidenceRecorder.cs",
    "VerifyRun/Publication/PublicationAcceptance.cs",
    "VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs",
    "VerifyRun/SingleAction/SingleActionRepeatJudgement.cs",
    "VerifyRun/Consumer/Judgement/ConsumerJudgement.cs",
    "Judge/ConsumerPhaseEvidence.cs",
    "VerifyRun/Consumer/ConsumerRepeatExtension.cs",
}

EXPECTED_PRIMARY_CUTS = {'phase': (3694, 4477, 5458, 6568, 7631),
 'publication': (887, 2532, 3857, 5506, 7129, 8239),
 'a01': (3859,),
 'workload': (1418, 2624),
 'single-action-repeat': (2007,
                          3405,
                          4646,
                          6161,
                          7667,
                          9920,
                          10886,
                          11624,
                          12487,
                          13947,
                          15112,
                          16034,
                          16686,
                          17407,
                          18204,
                          19597,
                          21409,
                          23556),
 'single-action-configuration': (370,
                                 596,
                                 1545,
                                 2163,
                                 3319,
                                 4526,
                                 5336,
                                 6317,
                                 7549,
                                 8052,
                                 9450,
                                 9881,
                                 10452,
                                 11133,
                                 11241,
                                 11843,
                                 13100,
                                 13675,
                                 14042,
                                 15115,
                                 16017,
                                 17463,
                                 18976,
                                 20348,
                                 22916,
                                 24388,
                                 25941,
                                 26893,
                                 28138,
                                 28492,
                                 29340,
                                 30647,
                                 32479,
                                 33896,
                                 34921,
                                 36205,
                                 37446,
                                 38488,
                                 39271,
                                 41174,
                                 42912,
                                 44464,
                                 45471,
                                 47126,
                                 48201,
                                 50300,
                                 51776,
                                 53437),
 'idle-observation': (690, 3916, 4880, 6438, 8493, 10040, 11719, 13154, 13834, 14996, 15764),
 'batching': (5045,),
 'b10-restart-manifest': (516, 1435, 3637),
 'b10-intake': (3617, 6492),
 'b10-judge': (2599, 4113),
 'b10-repeat': (2712, 6191, 8313, 10971),
 'b10-phase-registrations': (2655,),
 'b10-late-write': (3695,),
 'b10-sweep-judge': (1946,),
 'b10-sweep-codec': (1798, 4471, 6331, 7821, 9935, 11888, 13828),
 'b10-final-sweep-handler': (4089, 8487, 10895),
 'b10-final-repeat-evidence': (13730,
                               15324,
                               16296,
                               17422,
                               20361,
                               22478,
                               25224,
                               26614,
                               28409,
                               29913,
                               31154,
                               32878,
                               34482,
                               35179,
                               37216,
                               39112,
                               40810,
                               42757,
                               44239,
                               45854,
                               48255),
 'b10-final-classification': (2787,
                              3812,
                              5710,
                              6809,
                              8963,
                              10893,
                              13167,
                              14783,
                              15546,
                              16310,
                              17909,
                              19068,
                              21015,
                              22118,
                              23214,
                              24591,
                              25567),
 'b10-final-projection-codec': (1109,
                                1747,
                                2198,
                                4005,
                                5039,
                                6477,
                                8642,
                                9715,
                                11070,
                                12368,
                                13301,
                                14683,
                                16272,
                                18344),
 'b10-final-registrations': (2583,
                             3605,
                             4457,
                             5849,
                             6950,
                             7723,
                             8267,
                             8642,
                             9104,
                             9585,
                             10137,
                             10605,
                             11771,
                             12180,
                             12745,
                             13162),
 'b10-final-judge': (3948, 6323, 10104, 12877, 15548, 17395, 20266, 23166, 24193, 25909, 27568),
 'abrupt-classification': (3807, 5153, 6193, 7969),
 'verifier-result-codec': (476,
                           807,
                           1133,
                           1376,
                           4456,
                           8349,
                           11870,
                           15788,
                           19401,
                           23344,
                           25714,
                           28131,
                           30037,
                           31698,
                           33675,
                           36075,
                           39804,
                           43029,
                           45907,
                           48370,
                           50715,
                           53404,
                           56963,
                           62006,
                           66513),
 'phase-candidate-codec': (2079,
                           3805,
                           5485,
                           6693,
                           8413,
                           9726,
                           10997,
                           12555,
                           13813,
                           15353,
                           16570,
                           17810,
                           19087,
                           21228,
                           22888,
                           24451,
                           25778,
                           27935,
                           29526,
                           31841,
                           33010,
                           34509,
                           35970,
                           37319,
                           39193,
                           40654,
                           42498,
                           44343,
                           45572,
                           46398,
                           47533,
                           48862),
 'verify-run-handler': (4393, 10512, 15405, 19641, 23497, 26909),
 'consumer-judgement': (2984, 3413, 3800, 4217, 5362, 6681, 7171, 7896, 8390, 8746, 9654, 10797, 11244, 11759, 11965, 12441, 12970, 13999, 14530, 15260, 16228, 17711, 19034, 19514, 20614, 21348, 21899, 22397, 22858, 23762, 24640, 25570, 26825, 28413, 28734, 30232, 31898, 32428, 34366, 36087, 36992, 38310, 39266, 40164, 41364, 42843, 44168, 45113, 45807, 46421, 47175, 48447, 49145, 50157, 50658),
 'consumer-phase-evidence': (2081, 2413, 2740, 2961, 3253, 3775, 3986, 5592, 7148, 9498, 10375, 10850, 11269, 11706, 12639, 13193, 13705, 14999, 15650, 16587, 17294, 17671, 18251, 18930, 19713, 20829, 21428, 21834, 22348, 23394, 24123, 24541, 25715, 26313, 27317, 27983, 28750, 29837, 30530, 31203, 32219, 33102, 33562, 34128, 34540, 35092, 36298, 37562, 38179, 38669),
 'consumer-c14': (1016, 2132, 3274, 4361, 5503, 6563, 7696, 8815, 9927)}
NEW_CONSUMER_SHARDS = [
    'consumer-judgement-p1',
    'consumer-judgement-p2',
    'consumer-judgement-p3',
    'consumer-judgement-p4',
    'consumer-judgement-p5',
    'consumer-judgement-p6',
    'consumer-judgement-p7',
    'consumer-judgement-p8',
    'consumer-judgement-p9',
    'consumer-judgement-p10',
    'consumer-judgement-p11',
    'consumer-judgement-p12',
    'consumer-judgement-p13',
    'consumer-judgement-p14',
    'consumer-judgement-p15',
    'consumer-judgement-p16',
    'consumer-judgement-p17',
    'consumer-judgement-p18',
    'consumer-judgement-p19',
    'consumer-judgement-p20',
    'consumer-judgement-p21',
    'consumer-judgement-p22',
    'consumer-judgement-p23',
    'consumer-judgement-p24',
    'consumer-judgement-p25',
    'consumer-judgement-p26',
    'consumer-judgement-p27',
    'consumer-judgement-p28',
    'consumer-judgement-p29',
    'consumer-judgement-p30',
    'consumer-judgement-p31',
    'consumer-judgement-p32',
    'consumer-judgement-p33',
    'consumer-judgement-p34',
    'consumer-judgement-p35',
    'consumer-judgement-p36',
    'consumer-judgement-p37',
    'consumer-judgement-p38',
    'consumer-judgement-p39',
    'consumer-judgement-p40',
    'consumer-judgement-p41',
    'consumer-judgement-p42',
    'consumer-judgement-p43',
    'consumer-judgement-p44',
    'consumer-judgement-p45',
    'consumer-judgement-p46',
    'consumer-judgement-p47',
    'consumer-judgement-p48',
    'consumer-judgement-p49',
    'consumer-judgement-p50',
    'consumer-judgement-p51',
    'consumer-judgement-p52',
    'consumer-judgement-p53',
    'consumer-judgement-p54',
    'consumer-judgement-p55',
    'consumer-judgement-p56',
    'consumer-judgement-crossing',
    'consumer-phase-evidence-p1-a',
    'consumer-phase-evidence-p1-b',
    'consumer-phase-evidence-p1-c',
    'consumer-phase-evidence-p2-a',
    'consumer-phase-evidence-p2-b',
    'consumer-phase-evidence-p2-c',
    'consumer-phase-evidence-p3-a',
    'consumer-phase-evidence-p3-b',
    'consumer-phase-evidence-p4',
    'consumer-phase-evidence-p5',
    'consumer-phase-evidence-p6',
    'consumer-phase-evidence-p7',
    'consumer-phase-evidence-p8',
    'consumer-phase-evidence-p9',
    'consumer-phase-evidence-p10',
    'consumer-phase-evidence-p11',
    'consumer-phase-evidence-p12',
    'consumer-phase-evidence-p13',
    'consumer-phase-evidence-p14',
    'consumer-phase-evidence-p15',
    'consumer-phase-evidence-p16',
    'consumer-phase-evidence-p17',
    'consumer-phase-evidence-p18',
    'consumer-phase-evidence-p19',
    'consumer-phase-evidence-p20',
    'consumer-phase-evidence-p21',
    'consumer-phase-evidence-p22',
    'consumer-phase-evidence-p23',
    'consumer-phase-evidence-p24',
    'consumer-phase-evidence-p25',
    'consumer-phase-evidence-p26',
    'consumer-phase-evidence-p27',
    'consumer-phase-evidence-p28',
    'consumer-phase-evidence-p29',
    'consumer-phase-evidence-p30',
    'consumer-phase-evidence-p31',
    'consumer-phase-evidence-p32',
    'consumer-phase-evidence-p33',
    'consumer-phase-evidence-p34',
    'consumer-phase-evidence-p35',
    'consumer-phase-evidence-p36',
    'consumer-phase-evidence-p37',
    'consumer-phase-evidence-p38',
    'consumer-phase-evidence-p39',
    'consumer-phase-evidence-p40',
    'consumer-phase-evidence-p41',
    'consumer-phase-evidence-p42',
    'consumer-phase-evidence-p43',
    'consumer-phase-evidence-p44',
    'consumer-phase-evidence-p45',
    'consumer-phase-evidence-p46',
    'consumer-phase-evidence-p47',
    'consumer-phase-evidence-p48',
    'consumer-phase-evidence-p49',
    'consumer-phase-evidence-p50',
    'consumer-phase-evidence-p51',
    'consumer-phase-evidence-crossing',
    'consumer-repeat-extension',
    'consumer-c14-p1',
    'consumer-c14-p2',
    'consumer-c14-p3',
    'consumer-c14-p4',
    'consumer-c14-p5',
    'consumer-c14-p6',
    'consumer-c14-p7',
    'consumer-c14-p8',
    'consumer-c14-p9',
    'consumer-c14-p10',
    'consumer-c14-crossing']
C14_ADDED_NAMES = frozenset([
    'consumer-judgement-p54', 'consumer-judgement-p55', 'consumer-judgement-p56',
    *(f'consumer-phase-evidence-p{index}' for index in range(41, 52)),
    *(f'consumer-c14-p{index}' for index in range(1, 11)), 'consumer-c14-crossing'])
NEW_CONSUMER_MUTATE = [
    'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
    'Judge/ConsumerPhaseEvidence.cs',
    'VerifyRun/Consumer/ConsumerRepeatExtension.cs',
    'VerifyRun/Consumer/Judgement/C14Judgement.cs']
EXPECTED_JOB_NAMES = ('phase-p1',
 'phase-p2',
 'phase-p3',
 'phase-p4',
 'phase-p5',
 'phase-p6',
 'phase-crossing',
 'publication-p1',
 'publication-p2',
 'publication-p3',
 'publication-p4',
 'publication-p5',
 'publication-p6',
 'publication-p7',
 'publication-crossing',
 'a01-p1',
 'a01-p2',
 'a01-crossing',
 'workload-p1',
 'workload-p2',
 'workload-p3',
 'workload-crossing',
 'single-action-repeat-p1',
 'single-action-repeat-p2',
 'single-action-repeat-p3',
 'single-action-repeat-p4',
 'single-action-repeat-p5',
 'single-action-repeat-p6',
 'single-action-repeat-p7',
 'single-action-repeat-p8',
 'single-action-repeat-p9',
 'single-action-repeat-p10',
 'single-action-repeat-p11',
 'single-action-repeat-p12',
 'single-action-repeat-p13',
 'single-action-repeat-p14',
 'single-action-repeat-p15',
 'single-action-repeat-p16',
 'single-action-repeat-p17',
 'single-action-repeat-p18',
 'single-action-repeat-p19',
 'single-action-repeat-crossing',
 'single-action-configuration-p1',
 'single-action-configuration-p2',
 'single-action-configuration-p3',
 'single-action-configuration-p4',
 'single-action-configuration-p5',
 'single-action-configuration-p6',
 'single-action-configuration-p7',
 'single-action-configuration-p8',
 'single-action-configuration-p9',
 'single-action-configuration-p10',
 'single-action-configuration-p11',
 'single-action-configuration-p12',
 'single-action-configuration-p13',
 'single-action-configuration-p14',
 'single-action-configuration-p15',
 'single-action-configuration-p16',
 'single-action-configuration-p17',
 'single-action-configuration-p18',
 'single-action-configuration-p19',
 'single-action-configuration-p20',
 'single-action-configuration-p21',
 'single-action-configuration-p22',
 'single-action-configuration-p23',
 'single-action-configuration-p24',
 'single-action-configuration-p25',
 'single-action-configuration-p26',
 'single-action-configuration-p27',
 'single-action-configuration-p28',
 'single-action-configuration-p29',
 'single-action-configuration-p30',
 'single-action-configuration-p31',
 'single-action-configuration-p32',
 'single-action-configuration-p33',
 'single-action-configuration-p34',
 'single-action-configuration-p35',
 'single-action-configuration-p36',
 'single-action-configuration-p37',
 'single-action-configuration-p38',
 'single-action-configuration-p39',
 'single-action-configuration-p40',
 'single-action-configuration-p41',
 'single-action-configuration-p42',
 'single-action-configuration-p43',
 'single-action-configuration-p44',
 'single-action-configuration-p45',
 'single-action-configuration-p46',
 'single-action-configuration-p47',
 'single-action-configuration-p48',
 'single-action-configuration-p49',
 'single-action-configuration-crossing',
 'idle-observation-p1',
 'idle-observation-p2',
 'idle-observation-p3',
 'idle-observation-p4',
 'idle-observation-p5',
 'idle-observation-p6',
 'idle-observation-p7',
 'idle-observation-p8',
 'idle-observation-p9',
 'idle-observation-p10',
 'idle-observation-p11',
 'idle-observation-p12',
 'idle-observation-crossing',
 'batching-p1',
 'batching-p2',
 'batching-crossing',
 'b10-restart-manifest-p1',
 'b10-restart-manifest-p2',
 'b10-restart-manifest-p3',
 'b10-restart-manifest-p4',
 'b10-restart-manifest-crossing',
 'b10-intake-p1',
 'b10-intake-p2',
 'b10-intake-p3',
 'b10-intake-crossing',
 'b10-judge-p1',
 'b10-judge-p2',
 'b10-judge-p3',
 'b10-judge-crossing',
 'b10-repeat-p1',
 'b10-repeat-p2',
 'b10-repeat-p3',
 'b10-repeat-p4',
 'b10-repeat-p5',
 'b10-repeat-crossing',
 'b10-phase-registrations-p1',
 'b10-phase-registrations-p2',
 'b10-phase-registrations-crossing',
 'b10-late-write-p1',
 'b10-late-write-p2',
 'b10-late-write-crossing',
 'b10-sweep',
 'b10-sweep-judge-p1',
 'b10-sweep-judge-p2',
 'b10-sweep-judge-crossing',
 'b10-sweep-codec-p1',
 'b10-sweep-codec-p2',
 'b10-sweep-codec-p3',
 'b10-sweep-codec-p4',
 'b10-sweep-codec-p5',
 'b10-sweep-codec-p6',
 'b10-sweep-codec-p7',
 'b10-sweep-codec-p8',
 'b10-sweep-codec-crossing',
 'b10-final-sweep-handler-p1',
 'b10-final-sweep-handler-p2',
 'b10-final-sweep-handler-p3',
 'b10-final-sweep-handler-p4',
 'b10-final-sweep-handler-crossing',
 'b10-final-repeat-evidence-p1',
 'b10-final-repeat-evidence-p2',
 'b10-final-repeat-evidence-p3',
 'b10-final-repeat-evidence-p4',
 'b10-final-repeat-evidence-p5',
 'b10-final-repeat-evidence-p6',
 'b10-final-repeat-evidence-p7',
 'b10-final-repeat-evidence-p8',
 'b10-final-repeat-evidence-p9',
 'b10-final-repeat-evidence-p10',
 'b10-final-repeat-evidence-p11',
 'b10-final-repeat-evidence-p12',
 'b10-final-repeat-evidence-p13',
 'b10-final-repeat-evidence-p14',
 'b10-final-repeat-evidence-p15',
 'b10-final-repeat-evidence-p16',
 'b10-final-repeat-evidence-p17',
 'b10-final-repeat-evidence-p18',
 'b10-final-repeat-evidence-p19',
 'b10-final-repeat-evidence-p20',
 'b10-final-repeat-evidence-p21',
 'b10-final-repeat-evidence-p22',
 'b10-final-repeat-evidence-crossing',
 'b10-final-classification-p1',
 'b10-final-classification-p2',
 'b10-final-classification-p3',
 'b10-final-classification-p4',
 'b10-final-classification-p5',
 'b10-final-classification-p6',
 'b10-final-classification-p7',
 'b10-final-classification-p8',
 'b10-final-classification-p9',
 'b10-final-classification-p10',
 'b10-final-classification-p11',
 'b10-final-classification-p12',
 'b10-final-classification-p13',
 'b10-final-classification-p14',
 'b10-final-classification-p15',
 'b10-final-classification-p16',
 'b10-final-classification-p17',
 'b10-final-classification-p18',
 'b10-final-classification-crossing',
 'b10-final-projection',
 'b10-final-projection-codec-p1-a',
 'b10-final-projection-codec-p1-b',
 'b10-final-projection-codec-p2-a',
 'b10-final-projection-codec-p2-b',
 'b10-final-projection-codec-p3-a',
 'b10-final-projection-codec-p3-b',
 'b10-final-projection-codec-p4',
 'b10-final-projection-codec-p5',
 'b10-final-projection-codec-p6',
 'b10-final-projection-codec-p7',
 'b10-final-projection-codec-p8',
 'b10-final-projection-codec-p9',
 'b10-final-projection-codec-p10',
 'b10-final-projection-codec-p11',
 'b10-final-projection-codec-p12',
 'b10-final-projection-codec-p13',
 'b10-final-projection-codec-p14',
 'b10-final-projection-codec-p15',
 'b10-final-projection-codec-crossing',
 'b10-final-registrations-p1',
 'b10-final-registrations-p2',
 'b10-final-registrations-p3',
 'b10-final-registrations-p4',
 'b10-final-registrations-p5',
 'b10-final-registrations-p6',
 'b10-final-registrations-p7',
 'b10-final-registrations-p8',
 'b10-final-registrations-p9',
 'b10-final-registrations-p10',
 'b10-final-registrations-p11',
 'b10-final-registrations-p12',
 'b10-final-registrations-p13',
 'b10-final-registrations-p14',
 'b10-final-registrations-p15',
 'b10-final-registrations-p16',
 'b10-final-registrations-p17',
 'b10-final-registrations-crossing',
 'b10-final-judge-p1',
 'b10-final-judge-p2',
 'b10-final-judge-p3',
 'b10-final-judge-p4',
 'b10-final-judge-p5',
 'b10-final-judge-p6',
 'b10-final-judge-p7',
 'b10-final-judge-p8',
 'b10-final-judge-p9',
 'b10-final-judge-p10',
 'b10-final-judge-p11',
 'b10-final-judge-p12',
 'b10-final-judge-crossing',
 'duplicate-breakdown',
 'duplicate-classifier',
 'outcome-classifier',
 'abrupt-classification-p1',
 'abrupt-classification-p2',
 'abrupt-classification-p3',
 'abrupt-classification-p4',
 'abrupt-classification-p5',
 'abrupt-classification-crossing',
 'verifier-result-codec-p1',
 'verifier-result-codec-p2-a',
 'verifier-result-codec-p2-b',
 'verifier-result-codec-p3',
 'verifier-result-codec-p4-a',
 'verifier-result-codec-p4-b',
 'verifier-result-codec-p5',
 'verifier-result-codec-p6',
 'verifier-result-codec-p7',
 'verifier-result-codec-p8',
 'verifier-result-codec-p9',
 'verifier-result-codec-p10',
 'verifier-result-codec-p11',
 'verifier-result-codec-p12',
 'verifier-result-codec-p13',
 'verifier-result-codec-p14',
 'verifier-result-codec-p15',
 'verifier-result-codec-p16',
 'verifier-result-codec-p17',
 'verifier-result-codec-p18',
 'verifier-result-codec-p19',
 'verifier-result-codec-p20',
 'verifier-result-codec-p21',
 'verifier-result-codec-p22',
 'verifier-result-codec-p23',
 'verifier-result-codec-p24',
 'verifier-result-codec-p25',
 'verifier-result-codec-p26',
 'verifier-result-codec-crossing',
 'phase-candidate-codec-p1',
 'phase-candidate-codec-p2',
 'phase-candidate-codec-p3',
 'phase-candidate-codec-p4',
 'phase-candidate-codec-p5',
 'phase-candidate-codec-p6',
 'phase-candidate-codec-p7',
 'phase-candidate-codec-p8',
 'phase-candidate-codec-p9',
 'phase-candidate-codec-p10',
 'phase-candidate-codec-p11',
 'phase-candidate-codec-p12',
 'phase-candidate-codec-p13',
 'phase-candidate-codec-p14',
 'phase-candidate-codec-p15',
 'phase-candidate-codec-p16',
 'phase-candidate-codec-p17',
 'phase-candidate-codec-p18',
 'phase-candidate-codec-p19',
 'phase-candidate-codec-p20',
 'phase-candidate-codec-p21',
 'phase-candidate-codec-p22',
 'phase-candidate-codec-p23',
 'phase-candidate-codec-p24',
 'phase-candidate-codec-p25',
 'phase-candidate-codec-p26',
 'phase-candidate-codec-p27',
 'phase-candidate-codec-p28',
 'phase-candidate-codec-p29',
 'phase-candidate-codec-p30',
 'phase-candidate-codec-p31',
 'phase-candidate-codec-p32',
 'phase-candidate-codec-p33',
 'phase-candidate-codec-crossing',
 'verify-run-handler-p1',
 'verify-run-handler-p2',
 'verify-run-handler-p3',
 'verify-run-handler-p4',
 'verify-run-handler-p5',
 'verify-run-handler-p6',
 'verify-run-handler-p7',
 'verify-run-handler-crossing',
 'consumer-judgement-p1',
 'consumer-judgement-p2',
 'consumer-judgement-p3',
 'consumer-judgement-p4',
 'consumer-judgement-p5',
 'consumer-judgement-p6',
 'consumer-judgement-p7',
 'consumer-judgement-p8',
 'consumer-judgement-p9',
 'consumer-judgement-p10',
 'consumer-judgement-p11',
 'consumer-judgement-p12',
 'consumer-judgement-p13',
 'consumer-judgement-p14',
 'consumer-judgement-p15',
 'consumer-judgement-p16',
 'consumer-judgement-p17',
 'consumer-judgement-p18',
 'consumer-judgement-p19',
 'consumer-judgement-p20',
 'consumer-judgement-p21',
 'consumer-judgement-p22',
 'consumer-judgement-p23',
 'consumer-judgement-p24',
 'consumer-judgement-p25',
 'consumer-judgement-p26',
 'consumer-judgement-p27',
 'consumer-judgement-p28',
 'consumer-judgement-p29',
 'consumer-judgement-p30',
 'consumer-judgement-p31',
 'consumer-judgement-p32',
 'consumer-judgement-p33',
 'consumer-judgement-p34',
 'consumer-judgement-p35',
 'consumer-judgement-p36',
 'consumer-judgement-p37',
 'consumer-judgement-p38',
 'consumer-judgement-p39',
 'consumer-judgement-p40',
 'consumer-judgement-p41',
 'consumer-judgement-p42',
 'consumer-judgement-p43',
 'consumer-judgement-p44',
 'consumer-judgement-p45',
 'consumer-judgement-p46',
 'consumer-judgement-p47',
 'consumer-judgement-p48',
 'consumer-judgement-p49',
 'consumer-judgement-p50',
 'consumer-judgement-p51',
 'consumer-judgement-p52',
 'consumer-judgement-p53',
 'consumer-judgement-p54',
 'consumer-judgement-p55',
 'consumer-judgement-p56',
 'consumer-judgement-crossing',
 'consumer-phase-evidence-p1-a',
 'consumer-phase-evidence-p1-b',
 'consumer-phase-evidence-p1-c',
 'consumer-phase-evidence-p2-a',
 'consumer-phase-evidence-p2-b',
 'consumer-phase-evidence-p2-c',
 'consumer-phase-evidence-p3-a',
 'consumer-phase-evidence-p3-b',
 'consumer-phase-evidence-p4',
 'consumer-phase-evidence-p5',
 'consumer-phase-evidence-p6',
 'consumer-phase-evidence-p7',
 'consumer-phase-evidence-p8',
 'consumer-phase-evidence-p9',
 'consumer-phase-evidence-p10',
 'consumer-phase-evidence-p11',
 'consumer-phase-evidence-p12',
 'consumer-phase-evidence-p13',
 'consumer-phase-evidence-p14',
 'consumer-phase-evidence-p15',
 'consumer-phase-evidence-p16',
 'consumer-phase-evidence-p17',
 'consumer-phase-evidence-p18',
 'consumer-phase-evidence-p19',
 'consumer-phase-evidence-p20',
 'consumer-phase-evidence-p21',
 'consumer-phase-evidence-p22',
 'consumer-phase-evidence-p23',
 'consumer-phase-evidence-p24',
 'consumer-phase-evidence-p25',
 'consumer-phase-evidence-p26',
 'consumer-phase-evidence-p27',
 'consumer-phase-evidence-p28',
 'consumer-phase-evidence-p29',
 'consumer-phase-evidence-p30',
 'consumer-phase-evidence-p31',
 'consumer-phase-evidence-p32',
 'consumer-phase-evidence-p33',
 'consumer-phase-evidence-p34',
 'consumer-phase-evidence-p35',
 'consumer-phase-evidence-p36',
 'consumer-phase-evidence-p37',
 'consumer-phase-evidence-p38',
 'consumer-phase-evidence-p39',
 'consumer-phase-evidence-p40',
 'consumer-phase-evidence-p41',
 'consumer-phase-evidence-p42',
 'consumer-phase-evidence-p43',
 'consumer-phase-evidence-p44',
 'consumer-phase-evidence-p45',
 'consumer-phase-evidence-p46',
 'consumer-phase-evidence-p47',
 'consumer-phase-evidence-p48',
 'consumer-phase-evidence-p49',
 'consumer-phase-evidence-p50',
 'consumer-phase-evidence-p51',
 'consumer-phase-evidence-crossing',
 'consumer-repeat-extension',
 'consumer-c14-p1',
 'consumer-c14-p2',
 'consumer-c14-p3',
 'consumer-c14-p4',
 'consumer-c14-p5',
 'consumer-c14-p6',
 'consumer-c14-p7',
 'consumer-c14-p8',
 'consumer-c14-p9',
 'consumer-c14-p10',
 'consumer-c14-crossing')

def legacy_layout(test_case):
    counts = (1, 1, 1, 1, 3, 8, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)
    targets = {key: (target, count) for (key, (target, _)), count
               in zip(list(workflow.TARGETS.items())[:17], counts, strict=True)}
    parts = {(key if count == 1 else f"{key}-p{index}"): (key, index, count)
             for key, (_, count) in targets.items() for index in range(1, count + 1)}
    shards = {shard: targets[key][0] for shard, (key, _, _) in parts.items()}
    for name, value in (("TARGETS", targets), ("PARTS", parts), ("SHARDS", shards), ("PRIMARY_CUTS", {}), ("COHORTS", {})):
        test_case.enterContext(patch.object(workflow, name, value))
    # The legacy layout has two workflows. The committed tree has a second companion workflow since issue 846, which a campaign
    # takes as a third role, so these fixtures name a path that does not exist.
    import c5_campaign
    test_case.enterContext(patch.object(c5_campaign, "COMPANION2_PATH", ".github/workflows/absent-second-companion.yml"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def mutant(identifier, status):
    return {
        "id": str(identifier), "mutatorName": "Synthetic mutation", "replacement": "false",
        "status": status, "location": {"start": {"line": 1, "column": 1},
                                         "end": {"line": 1, "column": 2}},
    }


class AggregateFixture:
    def __init__(self, directory, populations=None, sources=None):
        sources = sources or {}
        self.input = directory / "input"
        self.output = directory / "summary"
        self.input.mkdir()
        self.paths = {}
        self.receipts = {}
        self.reports = {}
        populations = populations or [["Killed"] for _ in workflow.TARGETS]
        for shard, target in workflow.SHARDS.items():
            artifact = self.input / f"c5-mutation-{RUN_ID}-{ATTEMPT}-{shard}"
            artifact.mkdir()
            self.paths[shard] = artifact
            write_json(artifact / "shard-config.json", workflow.shard_config(shard, sources.get(target, SOURCE)))
            (artifact / "command.log").write_bytes(b"synthetic output\n")
            report = {
                "schemaVersion": "2", "projectRoot": "/synthetic/src/Parchwell.Verifier",
                "thresholds": {"high": 80, "low": 60},
                "files": {
                    "/synthetic/src/Parchwell.Verifier/" + target: {
                        "language": "cs", "source": sources.get(target, SOURCE).decode(), "mutants": [],
                    },
                    "/synthetic/src/Parchwell.Verifier/Other.cs": {
                        "language": "none", "source": "File ignored by mutate filter", "mutants": [],
                    },
                },
            }
            self.reports[shard] = report
            original = {projection.VERIFIER + name: sources.get(name, SOURCE) for name in workflow.SHARDS.values()}
            original["tests/Parchwell.Verifier.Tests/SyntheticTests.cs"] = b"synthetic test source"
            source = {name: projection.digest(data) for name, data in original.items()}
            disabled = sorted(name for name in original if name.startswith(projection.VERIFIER) and name != projection.VERIFIER + target)
            transformed = {name: projection.prefixed(data) if name in disabled else data for name, data in original.items()}
            projected = {name: projection.digest(data) for name, data in transformed.items()}
            for name, data in transformed.items():
                if name.startswith(projection.VERIFIER):
                    path = artifact / "projection-src" / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
            write_json(artifact / "projection.json", {
                "policy": projection.POLICY, "target": target, "disabled": disabled,
                "original_sha256": source, "before_sha256": projected, "after_sha256": projected,
            })
            self.receipts[shard] = {
                "shard": shard, "target": target, "commit": COMMIT, "tree": TREE,
                "run_id": RUN_ID, "run_attempt": ATTEMPT,
                "argv": ["dotnet", "stryker", "--config-file", str(artifact / "shard-config.json"),
                         "--output", str(artifact / "stryker"), "--log-to-file", "--verbosity", "debug"],
                "cwd": "/synthetic/tests/Parchwell.Verifier.Tests",
                "environment_overrides": {"ParchwellVerifierMutationOnly": "true",
                                          "APPLICATIONINSIGHTS_STATSBEAT_DISABLED": "true"},
                "started_at_utc": "2026-10-25T18:00:00+00:00",
                "finished_at_utc": "2026-10-25T18:00:01+00:00", "elapsed_seconds": 1.0,
                "child_exit_code": 0,
                "termination_reason": None, "command_completed": True,
                "source_sha256_before": dict(source), "source_sha256_after": dict(source),
                "tracked_clean_before": True, "tracked_clean_after": True,
                "config_sha256_before": None, "config_sha256_after": None,
                "report_sha256": None, "command_log_sha256": None,
                "projection_manifest_sha256": digest(artifact / "projection.json"),
                "static_regions": [list(region) for region in
                                   workflow.shard_static_regions(shard, sources.get(target, SOURCE))],
                "isolated": [], "isolation_error": None,
            }
            self.save(shard)
        for (key, _), population in zip(workflow.TARGETS.items(), populations, strict=True):
            self.add_owned(key, [mutant(i, status) for i, status in enumerate(population)])
            for shard in self.members(key):
                self.receipts[shard]["child_exit_code"] = 0 if "Killed" in population else 2
                self.save(shard)

    def members(self, key):
        return [shard for shard, (part_key, _, _) in workflow.PARTS.items() if part_key == key]

    def add_owned(self, key, rows):
        members = self.members(key)
        for number, row in enumerate(rows):
            for index, shard in enumerate(members):
                self.target_rows(shard).append(copy.deepcopy(row) if index == number % len(members)
                                               else {**row, **FILTERED})
        for shard in members:
            self.save(shard)

    def add_shared(self, key, rows):
        for shard in self.members(key):
            self.target_rows(shard).extend(copy.deepcopy(row) for row in rows)
            self.save(shard)

    def isolate(self, shard, item, rows):
        """Retain one isolated invocation whose report lists rows, and record it in the shard's receipt."""
        target = workflow.SHARDS[shard]
        folder = self.paths[shard] / "isolated" / item["mutant_id"]
        write_json(folder / "config.json", workflow.isolated_config(target, item))
        report = copy.deepcopy(self.reports[shard])
        report["files"]["/synthetic/src/Parchwell.Verifier/" + target]["mutants"] = rows
        write_json(folder / "stryker/reports/mutation-report.json", report)
        (folder / "command.log").write_bytes(b"isolated output\n")
        self.receipts[shard]["isolated"].append({
            **item, "argv": ["dotnet", "stryker"], "started_at_utc": "2026-10-25T18:00:01+00:00",
            "finished_at_utc": "2026-10-25T18:00:02+00:00", "elapsed_seconds": 1.0, "child_exit_code": 0,
            "termination_reason": None, "command_completed": True,
            "config_sha256_before": digest(folder / "config.json"),
            "config_sha256_after": digest(folder / "config.json"),
            "report_sha256": digest(folder / "stryker/reports/mutation-report.json"),
            "command_log_sha256": digest(folder / "command.log")})
        self.save(shard)

    def target_rows(self, shard):
        target = workflow.SHARDS[shard]
        return self.reports[shard]["files"]["/synthetic/src/Parchwell.Verifier/" + target]["mutants"]

    def save(self, shard):
        artifact = self.paths[shard]
        report_path = artifact / "stryker/reports/mutation-report.json"
        write_json(report_path, self.reports[shard])
        receipt = self.receipts[shard]
        receipt["config_sha256_before"] = digest(artifact / "shard-config.json")
        receipt["config_sha256_after"] = receipt["config_sha256_before"]
        receipt["report_sha256"] = digest(report_path)
        receipt["command_log_sha256"] = digest(artifact / "command.log")
        write_json(artifact / "receipt.json", receipt)

    def invoke(self, **overrides):
        values = {"expected_commit": COMMIT, "run_id": RUN_ID, "run_attempt": ATTEMPT}
        values.update(overrides)
        result = workflow.aggregate(self.input, values["expected_commit"], values["run_id"],
                                    values["run_attempt"], self.output)
        summary = json.loads((self.output / "summary.json").read_text())
        return result, summary



class CommittedContractTests(unittest.TestCase):
    def test_literal_targets_parts_and_shards_match_code_config_and_workflow(self):
        targets = {'phase': ('Judge/PhaseJudge.cs', 6),
         'publication': ('VerifyRun/Publication/PublicationAcceptance.cs', 7),
         'a01': ('VerifyRun/A01/A01EvidenceRecorder.cs', 2),
         'workload': ('VerifyRun/A01/WorkloadRecorder.cs', 3),
         'single-action-repeat': ('VerifyRun/SingleAction/SingleActionRepeatJudgement.cs', 19),
         'single-action-configuration': ('VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
                                         49),
         'idle-observation': ('VerifyRun/IdleObservation/IdleObservationJudgement.cs', 12),
         'batching': ('VerifyRun/LedgerBatch/BatchingEvidenceRecorder.cs', 2),
         'b10-restart-manifest': ('VerifyRun/Input/RestartManifestReader.cs', 4),
         'b10-intake': ('VerifyRun/Judgement/B10IntakeChecks.cs', 3),
         'b10-judge': ('Judge/B10JudgeChecks.cs', 3),
         'b10-repeat': ('VerifyRun/Judgement/B10RepeatChecks.cs', 5),
         'b10-phase-registrations': ('VerifyRun/Input/B10PhaseRegistrationReader.cs', 2),
         'b10-late-write': ('VerifyRun/Judgement/B10LateWriteChecks.cs', 2),
         'b10-sweep': ('VerifyRun/B10SweepHandler.cs', 1),
         'b10-sweep-judge': ('Judge/B10SweepChecks.cs', 2),
         'b10-sweep-codec': ('Common/Phase/B10SweepEvidenceCodec.cs', 8),
         'b10-final-sweep-handler': ('VerifyRun/B10Final/B10FinalSweepHandler.cs', 4),
         'b10-final-repeat-evidence': ('VerifyRun/B10Final/B10FinalRepeatEvidence.cs', 22),
         'b10-final-classification': ('VerifyRun/B10Final/B10FinalClassification.cs', 18),
         'b10-final-projection': ('Common/Phase/B10FinalProjection.cs', 1),
         'b10-final-projection-codec': ('Common/Phase/B10FinalProjectionCodec.cs', 15),
         'b10-final-registrations': ('Common/Phase/B10FinalRegistrationReader.cs', 17),
         'b10-final-judge': ('Judge/B10FinalJudge.cs', 12),
         'duplicate-breakdown': ('Common/Results/DuplicateBreakdown.cs', 1),
         'duplicate-classifier': ('VerifyRun/Judgement/DuplicateClassifier.cs', 1),
         'outcome-classifier': ('VerifyRun/Judgement/OutcomeClassifier.cs', 1),
         'abrupt-classification': ('VerifyRun/Abrupt/AbruptClassification.cs', 5),
         'verifier-result-codec': ('Common/Results/VerifierResultCodec.cs', 26),
         'phase-candidate-codec': ('Judge/PhaseCandidateCodec.cs', 33),
         'verify-run-handler': ('VerifyRun/VerifyRunHandler.cs', 7),
         'consumer-judgement': ('VerifyRun/Consumer/Judgement/ConsumerJudgement.cs', 56),
         'consumer-phase-evidence': ('Judge/ConsumerPhaseEvidence.cs', 51),
         'consumer-repeat-extension': ('VerifyRun/Consumer/ConsumerRepeatExtension.cs', 1),
         'consumer-c14': ('VerifyRun/Consumer/Judgement/C14Judgement.cs', 10)}
        shards = {'phase-p1': 'Judge/PhaseJudge.cs',
         'phase-p2': 'Judge/PhaseJudge.cs',
         'phase-p3': 'Judge/PhaseJudge.cs',
         'phase-p4': 'Judge/PhaseJudge.cs',
         'phase-p5': 'Judge/PhaseJudge.cs',
         'phase-p6': 'Judge/PhaseJudge.cs',
         'phase-crossing': 'Judge/PhaseJudge.cs',
         'publication-p1': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'publication-p2': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'publication-p3': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'publication-p4': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'publication-p5': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'publication-p6': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'publication-p7': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'publication-crossing': 'VerifyRun/Publication/PublicationAcceptance.cs',
         'a01-p1': 'VerifyRun/A01/A01EvidenceRecorder.cs',
         'a01-p2': 'VerifyRun/A01/A01EvidenceRecorder.cs',
         'a01-crossing': 'VerifyRun/A01/A01EvidenceRecorder.cs',
         'workload-p1': 'VerifyRun/A01/WorkloadRecorder.cs',
         'workload-p2': 'VerifyRun/A01/WorkloadRecorder.cs',
         'workload-p3': 'VerifyRun/A01/WorkloadRecorder.cs',
         'workload-crossing': 'VerifyRun/A01/WorkloadRecorder.cs',
         'single-action-repeat-p1': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p2': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p3': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p4': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p5': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p6': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p7': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p8': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p9': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p10': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p11': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p12': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p13': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p14': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p15': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p16': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p17': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p18': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-p19': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-repeat-crossing': 'VerifyRun/SingleAction/SingleActionRepeatJudgement.cs',
         'single-action-configuration-p1': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p2': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p3': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p4': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p5': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p6': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p7': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p8': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p9': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p10': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p11': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p12': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p13': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p14': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p15': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p16': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p17': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p18': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p19': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p20': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p21': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p22': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p23': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p24': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p25': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p26': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p27': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p28': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p29': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p30': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p31': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p32': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p33': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p34': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p35': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p36': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p37': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p38': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p39': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p40': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p41': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p42': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p43': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p44': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p45': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p46': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p47': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p48': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-p49': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'single-action-configuration-crossing': 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs',
         'idle-observation-p1': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p2': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p3': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p4': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p5': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p6': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p7': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p8': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p9': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p10': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p11': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-p12': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'idle-observation-crossing': 'VerifyRun/IdleObservation/IdleObservationJudgement.cs',
         'batching-p1': 'VerifyRun/LedgerBatch/BatchingEvidenceRecorder.cs',
         'batching-p2': 'VerifyRun/LedgerBatch/BatchingEvidenceRecorder.cs',
         'batching-crossing': 'VerifyRun/LedgerBatch/BatchingEvidenceRecorder.cs',
         'b10-restart-manifest-p1': 'VerifyRun/Input/RestartManifestReader.cs',
         'b10-restart-manifest-p2': 'VerifyRun/Input/RestartManifestReader.cs',
         'b10-restart-manifest-p3': 'VerifyRun/Input/RestartManifestReader.cs',
         'b10-restart-manifest-p4': 'VerifyRun/Input/RestartManifestReader.cs',
         'b10-restart-manifest-crossing': 'VerifyRun/Input/RestartManifestReader.cs',
         'b10-intake-p1': 'VerifyRun/Judgement/B10IntakeChecks.cs',
         'b10-intake-p2': 'VerifyRun/Judgement/B10IntakeChecks.cs',
         'b10-intake-p3': 'VerifyRun/Judgement/B10IntakeChecks.cs',
         'b10-intake-crossing': 'VerifyRun/Judgement/B10IntakeChecks.cs',
         'b10-judge-p1': 'Judge/B10JudgeChecks.cs',
         'b10-judge-p2': 'Judge/B10JudgeChecks.cs',
         'b10-judge-p3': 'Judge/B10JudgeChecks.cs',
         'b10-judge-crossing': 'Judge/B10JudgeChecks.cs',
         'b10-repeat-p1': 'VerifyRun/Judgement/B10RepeatChecks.cs',
         'b10-repeat-p2': 'VerifyRun/Judgement/B10RepeatChecks.cs',
         'b10-repeat-p3': 'VerifyRun/Judgement/B10RepeatChecks.cs',
         'b10-repeat-p4': 'VerifyRun/Judgement/B10RepeatChecks.cs',
         'b10-repeat-p5': 'VerifyRun/Judgement/B10RepeatChecks.cs',
         'b10-repeat-crossing': 'VerifyRun/Judgement/B10RepeatChecks.cs',
         'b10-phase-registrations-p1': 'VerifyRun/Input/B10PhaseRegistrationReader.cs',
         'b10-phase-registrations-p2': 'VerifyRun/Input/B10PhaseRegistrationReader.cs',
         'b10-phase-registrations-crossing': 'VerifyRun/Input/B10PhaseRegistrationReader.cs',
         'b10-late-write-p1': 'VerifyRun/Judgement/B10LateWriteChecks.cs',
         'b10-late-write-p2': 'VerifyRun/Judgement/B10LateWriteChecks.cs',
         'b10-late-write-crossing': 'VerifyRun/Judgement/B10LateWriteChecks.cs',
         'b10-sweep': 'VerifyRun/B10SweepHandler.cs',
         'b10-sweep-judge-p1': 'Judge/B10SweepChecks.cs',
         'b10-sweep-judge-p2': 'Judge/B10SweepChecks.cs',
         'b10-sweep-judge-crossing': 'Judge/B10SweepChecks.cs',
         'b10-sweep-codec-p1': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-p2': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-p3': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-p4': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-p5': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-p6': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-p7': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-p8': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-sweep-codec-crossing': 'Common/Phase/B10SweepEvidenceCodec.cs',
         'b10-final-sweep-handler-p1': 'VerifyRun/B10Final/B10FinalSweepHandler.cs',
         'b10-final-sweep-handler-p2': 'VerifyRun/B10Final/B10FinalSweepHandler.cs',
         'b10-final-sweep-handler-p3': 'VerifyRun/B10Final/B10FinalSweepHandler.cs',
         'b10-final-sweep-handler-p4': 'VerifyRun/B10Final/B10FinalSweepHandler.cs',
         'b10-final-sweep-handler-crossing': 'VerifyRun/B10Final/B10FinalSweepHandler.cs',
         'b10-final-repeat-evidence-p1': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p2': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p3': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p4': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p5': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p6': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p7': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p8': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p9': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p10': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p11': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p12': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p13': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p14': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p15': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p16': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p17': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p18': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p19': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p20': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p21': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-p22': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-repeat-evidence-crossing': 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
         'b10-final-classification-p1': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p2': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p3': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p4': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p5': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p6': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p7': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p8': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p9': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p10': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p11': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p12': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p13': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p14': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p15': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p16': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p17': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-p18': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-classification-crossing': 'VerifyRun/B10Final/B10FinalClassification.cs',
         'b10-final-projection': 'Common/Phase/B10FinalProjection.cs',
         'b10-final-projection-codec-p1-a': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p1-b': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p2-a': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p2-b': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p3-a': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p3-b': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p4': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p5': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p6': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p7': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p8': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p9': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p10': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p11': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p12': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p13': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p14': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-p15': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-projection-codec-crossing': 'Common/Phase/B10FinalProjectionCodec.cs',
         'b10-final-registrations-p1': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p2': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p3': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p4': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p5': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p6': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p7': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p8': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p9': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p10': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p11': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p12': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p13': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p14': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p15': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p16': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-p17': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-registrations-crossing': 'Common/Phase/B10FinalRegistrationReader.cs',
         'b10-final-judge-p1': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p2': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p3': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p4': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p5': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p6': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p7': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p8': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p9': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p10': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p11': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-p12': 'Judge/B10FinalJudge.cs',
         'b10-final-judge-crossing': 'Judge/B10FinalJudge.cs',
         'duplicate-breakdown': 'Common/Results/DuplicateBreakdown.cs',
         'duplicate-classifier': 'VerifyRun/Judgement/DuplicateClassifier.cs',
         'outcome-classifier': 'VerifyRun/Judgement/OutcomeClassifier.cs',
         'abrupt-classification-p1': 'VerifyRun/Abrupt/AbruptClassification.cs',
         'abrupt-classification-p2': 'VerifyRun/Abrupt/AbruptClassification.cs',
         'abrupt-classification-p3': 'VerifyRun/Abrupt/AbruptClassification.cs',
         'abrupt-classification-p4': 'VerifyRun/Abrupt/AbruptClassification.cs',
         'abrupt-classification-p5': 'VerifyRun/Abrupt/AbruptClassification.cs',
         'abrupt-classification-crossing': 'VerifyRun/Abrupt/AbruptClassification.cs',
         'verifier-result-codec-p1': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p2-a': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p2-b': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p3': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p4-a': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p4-b': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p5': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p6': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p7': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p8': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p9': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p10': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p11': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p12': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p13': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p14': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p15': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p16': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p17': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p18': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p19': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p20': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p21': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p22': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p23': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p24': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p25': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-p26': 'Common/Results/VerifierResultCodec.cs',
         'verifier-result-codec-crossing': 'Common/Results/VerifierResultCodec.cs',
         'phase-candidate-codec-p1': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p2': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p3': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p4': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p5': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p6': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p7': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p8': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p9': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p10': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p11': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p12': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p13': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p14': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p15': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p16': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p17': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p18': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p19': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p20': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p21': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p22': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p23': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p24': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p25': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p26': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p27': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p28': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p29': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p30': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p31': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p32': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-p33': 'Judge/PhaseCandidateCodec.cs',
         'phase-candidate-codec-crossing': 'Judge/PhaseCandidateCodec.cs',
         'verify-run-handler-p1': 'VerifyRun/VerifyRunHandler.cs',
         'verify-run-handler-p2': 'VerifyRun/VerifyRunHandler.cs',
         'verify-run-handler-p3': 'VerifyRun/VerifyRunHandler.cs',
         'verify-run-handler-p4': 'VerifyRun/VerifyRunHandler.cs',
         'verify-run-handler-p5': 'VerifyRun/VerifyRunHandler.cs',
         'verify-run-handler-p6': 'VerifyRun/VerifyRunHandler.cs',
         'verify-run-handler-p7': 'VerifyRun/VerifyRunHandler.cs',
         'verify-run-handler-crossing': 'VerifyRun/VerifyRunHandler.cs',
         'consumer-judgement-p1': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p2': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p3': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p4': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p5': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p6': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p7': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p8': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p9': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p10': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p11': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p12': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p13': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p14': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p15': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p16': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-p17': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p18': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p19': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p20': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p21': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p22': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p23': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p24': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p25': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p26': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p27': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p28': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p29': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p30': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p31': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p32': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p33': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p34': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p35': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p36': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p37': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p38': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p39': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p40': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p41': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p42': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p43': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p44': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p45': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p46': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p47': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p48': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p49': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p50': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p51': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p52': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p53': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p54': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p55': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
        'consumer-judgement-p56': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-judgement-crossing': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
         'consumer-phase-evidence-p1-a': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p1-b': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p1-c': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p2-a': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p2-b': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p2-c': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p3-a': 'Judge/ConsumerPhaseEvidence.cs',
        'consumer-phase-evidence-p3-b': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p4': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p5': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p6': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p7': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p8': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p9': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p10': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p11': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p12': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p13': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p14': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p15': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p16': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p17': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p18': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p19': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p20': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p21': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p22': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p23': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p24': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p25': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p26': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p27': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p28': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p29': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p30': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p31': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p32': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p33': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p34': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p35': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p36': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p37': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p38': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p39': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p40': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p41': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p42': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p43': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p44': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p45': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p46': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p47': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p48': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p49': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p50': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-p51': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-phase-evidence-crossing': 'Judge/ConsumerPhaseEvidence.cs',
         'consumer-repeat-extension': 'VerifyRun/Consumer/ConsumerRepeatExtension.cs',
         'consumer-c14-p1': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p2': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p3': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p4': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p5': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p6': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p7': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p8': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p9': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-p10': 'VerifyRun/Consumer/Judgement/C14Judgement.cs',
         'consumer-c14-crossing': 'VerifyRun/Consumer/Judgement/C14Judgement.cs'}
        root = Path(__file__).resolve().parents[3]
        self.assertEqual(targets, workflow.TARGETS)
        self.assertEqual(shards, workflow.SHARDS)
        self.assertEqual([target for target, _ in targets.values()], workflow.BASE_CONFIG["stryker-config"]["mutate"])
        committed = json.loads((root / "tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json").read_text())
        self.assertEqual(workflow.BASE_CONFIG, committed)
        # PyYAML is supplied by the pinned lifecycle tooling; this checks actual matrix data.
        import yaml
        matrices = [yaml.safe_load(path.read_text())["jobs"]["mutation"]["strategy"]["matrix"]["include"]
                    for path in (root / ".github/workflows/verifier-c5-mutation.yml",
                                 root / ".github/workflows/verifier-c5-mutation-companion.yml",
                                 root / ".github/workflows/verifier-c5-mutation-companion2.yml")]
        self.assertEqual([178, 146 + 101, len(C14_ADDED_NAMES)], list(map(len, matrices)))
        # The 25 names that C14 adds are the rows of the second companion and of no other workflow (plan c14-run 3D.6 M2).
        self.assertEqual([(name, target) for name, target in shards.items() if name in C14_ADDED_NAMES],
                         [(row["shard"], row["target"]) for row in matrices[2]])
        for is_companion, matrix in enumerate(matrices[:2]):
            expected = [(name, target) for name, target in shards.items()
                        if name not in C14_ADDED_NAMES and (target in EXPECTED_COMPANION_TARGETS) == bool(is_companion)]
            self.assertEqual(expected, [(row["shard"], row["target"]) for row in matrix])
        self.assertEqual(('b10-restart-manifest', 1, 5), workflow.PARTS['b10-restart-manifest-p1'])
        self.assertEqual(('b10-intake', 1, 4), workflow.PARTS['b10-intake-p1'])
        self.assertEqual(('b10-judge', 1, 4), workflow.PARTS['b10-judge-p1'])
        self.assertEqual(('b10-repeat', 1, 6), workflow.PARTS['b10-repeat-p1'])
        self.assertEqual(('b10-phase-registrations', 1, 3), workflow.PARTS['b10-phase-registrations-p1'])
        self.assertEqual(('b10-phase-registrations', 3, 3), workflow.PARTS['b10-phase-registrations-crossing'])
        self.assertEqual(('b10-late-write', 1, 3), workflow.PARTS['b10-late-write-p1'])
        self.assertEqual(('b10-sweep', 1, 1), workflow.PARTS['b10-sweep'])
        self.assertEqual(('b10-sweep-judge', 1, 3), workflow.PARTS['b10-sweep-judge-p1'])
        self.assertEqual(('b10-sweep-codec', 1, 9), workflow.PARTS['b10-sweep-codec-p1'])

        self.assertEqual(('phase', 7, 7), workflow.PARTS['phase-crossing'])
        self.assertEqual(('publication', 8, 8), workflow.PARTS['publication-crossing'])
        self.assertEqual(('single-action-repeat', 20, 20), workflow.PARTS['single-action-repeat-crossing'])
        self.assertEqual(('single-action-configuration', 50, 50), workflow.PARTS['single-action-configuration-crossing'])
        self.assertEqual(('idle-observation', 13, 13), workflow.PARTS['idle-observation-crossing'])
        self.assertEqual(('b10-restart-manifest', 5, 5), workflow.PARTS['b10-restart-manifest-crossing'])
        self.assertEqual(('b10-repeat', 6, 6), workflow.PARTS['b10-repeat-crossing'])
        self.assertEqual(('b10-sweep-codec', 9, 9), workflow.PARTS['b10-sweep-codec-crossing'])

    def test_second_companion_workflow_runs_only_the_coordinator_mutation_job(self):
        import yaml
        root = Path(__file__).resolve().parents[3]
        path = root / ".github/workflows/verifier-c5-mutation-companion2.yml"
        if not path.exists():
            self.assertFalse(path.exists())
            return
        jobs = yaml.safe_load((root / ".github/workflows/verifier-c5-mutation.yml").read_text())["jobs"]
        jobs2 = yaml.safe_load(path.read_text())["jobs"]
        self.assertEqual({"mutation"}, set(jobs2))
        self.assertEqual(jobs["mutation"]["steps"], jobs2["mutation"]["steps"])

    def coordinator_workflow(self):
        import yaml
        root = Path(__file__).resolve().parents[3]
        return root, yaml.safe_load((root / ".github/workflows/verifier-c5-mutation.yml").read_text(), )

    def test_coordinator_passes_the_second_companion_run_only_when_given(self):
        root, workflow_file = self.coordinator_workflow()
        # PyYAML reads the `on` key as True.
        triggers = workflow_file[True]
        self.assertEqual({"workflow_dispatch"}, set(triggers))
        inputs = triggers["workflow_dispatch"]["inputs"]
        self.assertEqual(["companion_run_id", "companion_run_attempt", "companion2_run_id",
                          "companion2_run_attempt", "suite"], list(inputs))
        self.assertEqual({"description": "Second companion workflow run ID on the same main commit",
                          "required": False, "type": "string", "default": ""}, inputs["companion2_run_id"])
        self.assertEqual({"description": "Second companion workflow attempt number",
                          "required": False, "type": "string", "default": ""}, inputs["companion2_run_attempt"])
        step = next(step for step in workflow_file["jobs"]["aggregate"]["steps"]
                    if step.get("name") == "Verify both C5 runs")
        self.assertEqual("${{ inputs.companion2_run_id }}", step["env"]["C5_COMPANION2_ID"])
        self.assertEqual("${{ inputs.companion2_run_attempt }}", step["env"]["C5_COMPANION2_ATTEMPT"])
        self.assertIn('if [ -n "$C5_COMPANION2_ID" ]; then', step["run"])
        def argv(companion2_id, companion2_attempt):
            with tempfile.TemporaryDirectory() as directory:
                log = Path(directory) / "argv"
                script = 'python3() { printf \'%s\\n\' "$*" >> "$ARGV"; }\n' + step["run"]
                env = {"PATH": os.environ["PATH"], "ARGV": str(log), "GITHUB_REPOSITORY": "owner/repo",
                       "GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "1", "GITHUB_RUN_ATTEMPT": "1",
                       "GITHUB_OUTPUT": os.devnull, "C5_COMPANION_ID": "2", "C5_COMPANION_ATTEMPT": "1",
                       "C5_COMPANION2_ID": companion2_id, "C5_COMPANION2_ATTEMPT": companion2_attempt,
                       "C5_CAMPAIGN": "campaign.json"}
                subprocess.run(["bash", "-e", "-c", script], env=env, check=True, cwd=root)
                return log.read_text().splitlines()[0]
        self.assertNotIn("--companion2", argv("", ""))
        self.assertIn("--companion-run-id 2 --companion-attempt 1 --companion2-run-id 12 --companion2-attempt 1 --output",
                      argv("12", "1"))

    def test_coordinator_mutation_job_equals_the_one_at_the_base_commit(self):
        _, workflow_file = self.coordinator_workflow()
        import yaml
        base = subprocess.run(
            ["git", "show", "fc5a74902935d1436a9358438c3c587b4bf4981b:.github/workflows/verifier-c5-mutation.yml"],
            cwd=Path(__file__).resolve().parents[3], capture_output=True, check=True).stdout
        self.assertEqual(yaml.safe_load(base)["jobs"]["mutation"], workflow_file["jobs"]["mutation"])

    def test_workflow_keeps_stryker_logs_out_of_aggregate_input(self):
        import yaml
        root = Path(__file__).resolve().parents[3]
        jobs = yaml.safe_load((root / ".github/workflows/verifier-c5-mutation.yml").read_text())["jobs"]
        companion = yaml.safe_load((root / ".github/workflows/verifier-c5-mutation-companion.yml").read_text())["jobs"]
        self.assertEqual({"mutation"}, set(companion))
        mutation_steps = jobs["mutation"]["steps"]
        self.assertEqual(mutation_steps, companion["mutation"]["steps"])
        steps = {step["name"]: step for step in mutation_steps}
        upload = "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02"
        evidence, logs = steps["Retain shard evidence"], steps["Retain shard Stryker logs"]
        self.assertEqual({
            "name": "c5-mutation-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.shard }}",
            "path": "${{ env.C5_OUTPUT }}\n!${{ env.C5_OUTPUT }}/stryker/logs/**\n",
            "if-no-files-found": "error", "retention-days": 90}, evidence["with"])
        self.assertEqual({
            "name": "c5-logs-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.shard }}",
            "path": "${{ env.C5_OUTPUT }}/stryker/logs",
            "if-no-files-found": "ignore", "retention-days": 90}, logs["with"])
        for step in (evidence, logs):
            self.assertEqual("always()", step["if"])
            self.assertEqual(upload, step["uses"])
        self.assertEqual(mutation_steps.index(evidence) + 1, mutation_steps.index(logs))
        downloads = {step["name"]: step for step in jobs["aggregate"]["steps"]}
        download = downloads["Download coordinator shard evidence"]
        self.assertEqual("c5-mutation-${{ github.run_id }}-${{ github.run_attempt }}-*", download["with"]["pattern"])
        peer = downloads["Download companion shard evidence"]
        self.assertEqual("always() && steps.campaign.outputs.run-id != ''", peer["if"])
        self.assertEqual({
            "GH_TOKEN": "${{ github.token }}",
            "C5_CAMPAIGN": "${{ runner.temp }}/c5-campaign.json",
            "C5_INPUT": "${{ runner.temp }}/c5-input",
        }, peer["env"])
        self.assertEqual(
            'python3 tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py '
            '--repository "$GITHUB_REPOSITORY" --commit "$GITHUB_SHA" '
            '--manifest "$C5_CAMPAIGN" --output-dir "$C5_INPUT"', peer["run"])
        self.assertEqual("always()", downloads["Combine raw C5 populations"]["if"])

    def test_committed_primary_spans_match_layout(self):
        root = Path(__file__).resolve().parents[3]
        for key, (target, count) in workflow.TARGETS.items():
            with self.subTest(target=key):
                source = (root / "src/Parchwell.Verifier" / target).read_bytes()
                selected = workflow.primary_spans(key, source)
                self.assertEqual(count, len(selected))
                self.assertEqual(0, selected[0][0])
                self.assertEqual(SPAN_END, selected[-1][1])
                self.assertEqual(list(EXPECTED_PRIMARY_CUTS.get(key, ())), [end for _, end in selected[:-1]])
                self.assertEqual([end for _, end in selected[:-1]], [start for start, _ in selected[1:]])


    def test_committed_static_regions_each_lie_inside_one_span(self):
        root = Path(__file__).resolve().parents[3]
        for key, (target, _) in workflow.TARGETS.items():
            with self.subTest(target=key):
                source = (root / "src/Parchwell.Verifier" / target).read_bytes()
                expected = workflow.static_regions(workflow.target_text(source))
                owners = {}
                for shard, (owner, _, _) in workflow.PARTS.items():
                    if owner == key:
                        logical = workflow.COHORTS.get(shard, (shard,))[0]
                        for region in workflow.shard_static_regions(shard, source):
                            owners.setdefault(region, {}).setdefault(logical, []).append(shard)
                self.assertEqual(set(expected), set(owners))
                for region in expected:
                    self.assertEqual(1, len(owners[region]), (region, owners[region]))
                    logical, physical = next(iter(owners[region].items()))
                    intended = [name for name, (parent, _) in workflow.COHORTS.items() if parent == logical]
                    self.assertCountEqual(intended or [logical], physical)


class SpanTests(unittest.TestCase):
    def setUp(self):
        legacy_layout(self)

    TEXT = "namespace N;\n\npublic sealed class C\n{\n    void A()\n    {\n    }\n\n    void B()\n    {\n    }\n}\n"

    def test_member_boundaries_follow_exact_member_closing_lines(self):
        self.assertEqual([(63, 8), (89, 12)], workflow.member_boundaries(self.TEXT))
        self.assertEqual([], workflow.member_boundaries("     }\n\t}\n    } \n   }\n    };\nx\n"))
        self.assertEqual([(7, 2)], workflow.member_boundaries("    }\r\nx\r\n"))
        self.assertEqual([], workflow.member_boundaries("    }\n"))
        self.assertEqual([], workflow.member_boundaries(""))

    def test_span_count_below_at_and_above_boundary_limit(self):
        self.assertEqual([(0, SPAN_END)], workflow.spans(self.TEXT, 1))
        self.assertEqual([(0, 63), (63, SPAN_END)], workflow.spans(self.TEXT, 2))
        self.assertEqual([(0, 63), (63, 89), (89, SPAN_END)], workflow.spans(self.TEXT, 3))
        with self.assertRaisesRegex(ValueError, "too few member boundaries for span count"):
            workflow.spans(self.TEXT, 4)
        with self.assertRaisesRegex(ValueError, "too few member boundaries for span count"):
            workflow.spans("", 2)
        self.assertEqual([(0, SPAN_END)], workflow.spans("", 1))
        for count in (0, -1, True, "2", 1.0):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "span count must be a positive integer"):
                workflow.spans(self.TEXT, count)

    def test_spans_minimize_the_longest_span_and_break_ties_low(self):
        self.assertEqual([(0, 6), (6, SPAN_END)], workflow.spans("    }\n    }\nabcde\n", 2))
        self.assertEqual([(0, 52), (52, 130), (130, SPAN_END)], workflow.spans(SOURCE.decode(), 3))
        self.assertEqual([(0, 26), (26, 52), (52, 78), (78, 104), (104, 156), (156, SPAN_END)],
                         workflow.spans(SOURCE.decode(), 6))

    def test_offsets_are_utf16_code_units_after_bom_removal(self):
        text = "\U0001F600\n    }\nx\n"
        self.assertEqual([(9, 3)], workflow.member_boundaries(text))
        self.assertEqual([(0, 9), (9, SPAN_END)], workflow.spans(text, 2))
        stripped = workflow.target_text(b"\xef\xbb\xbf    }\nx\n")
        self.assertEqual("    }\nx\n", stripped)
        self.assertEqual([(6, 2)], workflow.member_boundaries(stripped))
        with self.assertRaises(ValueError):
            workflow.target_text(b"\xff")

    def test_target_length_limit(self):
        with patch.object(workflow, "SPAN_END", 92):
            self.assertEqual([(0, 92)], workflow.spans(self.TEXT, 1))
        with patch.object(workflow, "SPAN_END", 91), self.assertRaisesRegex(ValueError, "target too long for span selection"):
            workflow.spans(self.TEXT, 1)

    def test_span_shard_configs(self):
        expected = {
            "single-action-repeat-p1": REPEAT + "{0..52}",
            "single-action-repeat-p2": REPEAT + "{52..130}",
            "single-action-repeat-p3": REPEAT + "{130..2147483647}",
            "single-action-configuration-p1": CONFIGURATION + "{0..26}",
            "single-action-configuration-p2": CONFIGURATION + "{26..52}",
            "single-action-configuration-p3": CONFIGURATION + "{52..78}",
            "single-action-configuration-p4": CONFIGURATION + "{78..104}",
            "single-action-configuration-p5": CONFIGURATION + "{104..130}",
            "single-action-configuration-p6": CONFIGURATION + "{130..156}",
            "single-action-configuration-p7": CONFIGURATION + "{156..182}",
            "single-action-configuration-p8": CONFIGURATION + "{182..2147483647}",
            "idle-observation-p1": IDLE + "{0..52}",
            "idle-observation-p2": IDLE + "{52..130}",
            "idle-observation-p3": IDLE + "{130..2147483647}",
        }
        for shard in workflow.PARTS:
            with self.subTest(shard=shard):
                config = workflow.shard_config(shard, SOURCE)
                self.assertEqual([expected.get(shard, workflow.SHARDS[shard])], config["stryker-config"]["mutate"])
                config["stryker-config"]["mutate"] = workflow.BASE_CONFIG["stryker-config"]["mutate"]
                self.assertEqual(workflow.BASE_CONFIG, config)
        self.assertEqual([workflow.SHARDS["phase"]], workflow.shard_config("phase", b"ignored")["stryker-config"]["mutate"])
        with self.assertRaisesRegex(ValueError, "span shard requires target source"):
            workflow.shard_config("single-action-repeat-p1", None)
        with self.assertRaisesRegex(ValueError, "shard configuration requires target source"):
            workflow.shard_config("phase", None)
        with self.assertRaisesRegex(ValueError, "too few member boundaries for span count"):
            workflow.shard_config("single-action-repeat-p1", b"if (value) return true;")


def row(identifier, status, reason=None, **changes):
    value = {**mutant(identifier, status), **changes}
    if reason is not None:
        value["statusReason"] = reason
    return value


def filtered(identifier, **changes):
    return {**row(identifier, "Ignored", **changes), **FILTERED}


def located(identifier, status, line, start, end, static=True, reason=None):
    value = row(identifier, status, reason, location={"start": {"line": line, "column": start},
                                                      "end": {"line": line, "column": end}})
    value["static"] = static
    return value


STATIC_TEXT = ('namespace N;\n\ninternal static class C\n{\n'
               '    private static readonly string[] A = ["a"];\n'
               '    internal static readonly (string Id, long Rate)[] B = [\n        ("b", 1)];\n'
               '    private const long K = 1;\n'
               '    static int M() => 0;\n'
               '    internal static bool F()\n    {\n        static int L() => 1;\n        return true;\n    }\n}\n')


class ConsumerRecutSpanTests(unittest.TestCase):
    """The two consumer targets that C06 changes have their planned span counts, and no cut falls inside a static declaration."""

    def test_both_re_cut_targets_have_their_planned_spans(self):
        root = Path(__file__).resolve().parents[3] / "src/Parchwell.Verifier"
        for key, spans in (("consumer-judgement", 56), ("consumer-phase-evidence", 51), ("consumer-c14", 10)):
            with self.subTest(target=key):
                source = (root / workflow.TARGETS[key][0]).read_bytes()
                self.assertEqual(spans, len(workflow.primary_spans(key, source)))


class StaticRegionTests(unittest.TestCase):
    def setUp(self):
        legacy_layout(self)

    def test_regions_are_whole_lines_through_the_terminating_semicolon(self):
        self.assertEqual([(40, 88), (88, 167)], workflow.static_regions(STATIC_TEXT))
        self.assertEqual([0, 13, 14, 38, 40, 88, 148, 167, 197, 222, 251, 257, 286, 307, 313, 315],
                         workflow.line_starts(STATIC_TEXT))
        self.assertEqual([], workflow.static_regions(SOURCE.decode()))

    def test_unterminated_declaration_and_other_line_terminators_fail(self):
        for text in ("    private static readonly int[] A=[1]\n", "    private static readonly int[] A=[1];"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "unterminated static field declaration"):
                workflow.static_regions(text)
        for mark in ("\r", "\u2028", "\u2029", "\x85"):
            with self.subTest(mark=repr(mark)), self.assertRaisesRegex(ValueError, "unsupported line terminator in target"):
                workflow.static_regions("    int A;" + mark + "\n")

    def test_shard_configs_exclude_the_static_regions_inside_their_span(self):
        self.assertEqual([WORKLOAD, "!" + WORKLOAD + "{208..249}"],
                         workflow.shard_config("workload", STATIC_SOURCE)["stryker-config"]["mutate"])
        self.assertEqual([CONFIGURATION + "{208..2147483647}", "!" + CONFIGURATION + "{208..249}"],
                         workflow.shard_config("single-action-configuration-p8", STATIC_SOURCE)["stryker-config"]["mutate"])
        self.assertEqual([CONFIGURATION + "{0..26}"],
                         workflow.shard_config("single-action-configuration-p1", STATIC_SOURCE)["stryker-config"]["mutate"])
        self.assertEqual([(208, 249)], workflow.shard_static_regions("workload", STATIC_SOURCE))
        self.assertEqual([], workflow.shard_static_regions("single-action-configuration-p1", STATIC_SOURCE))

    def test_region_across_a_span_edge_fails_and_regions_outside_are_skipped(self):
        cases = (((0, 208), []), ((0, 209), None), ((208, 249), [(208, 249)]), ((209, SPAN_END), None),
                 ((248, SPAN_END), None), ((249, SPAN_END), []))
        for span, expected in cases:
            with self.subTest(span=span), patch.object(workflow, "shard_span", return_value=span):
                if expected is None:
                    with self.assertRaisesRegex(ValueError, "static field declaration crosses a span boundary"):
                        workflow.shard_static_regions("workload", STATIC_SOURCE)
                else:
                    self.assertEqual(expected, workflow.shard_static_regions("workload", STATIC_SOURCE))


class IsolationPlanTests(unittest.TestCase):
    def rows(self):
        return [located(7, "Killed", 1, 10, 12, static=False),
                located(10, "Ignored", 25, 37, 40, reason=MUTATE_FILTER),
                located(9, "Ignored", 25, 38, 39, reason=MUTATE_FILTER),
                located(8, "CompileError", 25, 37, 40, reason="Mutant caused compile errors"),
                located(11, "Ignored", 2, 5, 6, static=False, reason=MUTATE_FILTER)]

    def test_each_filtered_mutant_in_a_region_gets_one_invocation_by_ascending_id(self):
        expected = [{"mutant_id": "9", "span": [245, 246], "exclusions": []},
                    {"mutant_id": "10", "span": [244, 247], "exclusions": [[245, 246]]}]
        self.assertEqual(expected, workflow.isolation_plan(self.rows(), STATIC_SOURCE, [(208, 249)]))
        ignored = located(12, "Ignored", 25, 38, 39, reason="Removed by ignore mutation filter")
        self.assertEqual(expected, workflow.isolation_plan(self.rows() + [ignored], STATIC_SOURCE, [(208, 249)]))
        self.assertEqual([], workflow.isolation_plan(self.rows(), STATIC_SOURCE, []))
        config = workflow.isolated_config(WORKLOAD, expected[1])
        self.assertEqual([WORKLOAD + "{244..247}", "!" + WORKLOAD + "{245..246}"], config["stryker-config"]["mutate"])
        config["stryker-config"]["mutate"] = workflow.BASE_CONFIG["stryker-config"]["mutate"]
        self.assertEqual(workflow.BASE_CONFIG, config)

    def test_a_testable_mutant_with_the_same_span_cannot_be_isolated(self):
        for status, reason in (("Ignored", MUTATE_FILTER), ("Killed", None)):
            rows = self.rows() + [located(12, status, 25, 38, 39, reason=reason)]
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "mutant 9 shares its span with mutant 12"):
                workflow.isolation_plan(rows, STATIC_SOURCE, [(208, 249)])

    def test_locations_outside_the_target_fail(self):
        for name, line, start, end in (("line", 27, 1, 2), ("past-end", 26, 1, 2), ("empty", 25, 38, 38),
                                       ("reversed", 25, 39, 38)):
            rows = [located(1, "Ignored", line, start, end, reason=MUTATE_FILTER)]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "mutant location outside target"):
                workflow.isolation_plan(rows, STATIC_SOURCE, [(208, 249)])


class MergeIsolatedTests(unittest.TestCase):
    ITEM = {"mutant_id": "10", "span": [244, 247], "exclusions": [[245, 246]]}

    def main(self):
        return [row(7, "Killed"), filtered(9), filtered(10), row(8, "CompileError", "Mutant caused compile errors"),
                row(11, "Ignored", "Removed by ignore mutation filter"),
                row(12, "Ignored", "Removed by block already covered filter")]

    def isolated(self, **changes):
        rows = {"7": filtered(7), "9": filtered(9), "10": row(10, "Survived"),
                "8": row(8, "CompileError", "Mutant caused compile errors"),
                "11": row(11, "Ignored", "Removed by ignore mutation filter"), "12": filtered(12)}
        rows.update(changes)
        return list(rows.values())

    def test_merge_takes_the_isolated_row_of_its_one_mutant(self):
        merged = workflow.merge_isolated(self.main(), self.ITEM, self.isolated())
        self.assertEqual([row(7, "Killed"), filtered(9), row(10, "Survived"),
                          row(8, "CompileError", "Mutant caused compile errors"),
                          row(11, "Ignored", "Removed by ignore mutation filter"),
                          row(12, "Ignored", "Removed by block already covered filter")], merged)
        repeated = self.isolated(**{"10": row(10, "Timeout"), "11": filtered(11),
                                    "12": row(12, "Ignored", "Removed by block already covered filter")})
        self.assertEqual(row(10, "Timeout"), workflow.merge_isolated(self.main(), self.ITEM, repeated)[2])

    def test_isolated_invocation_that_tested_another_mutant_or_none_fails(self):
        ran = "mutant {} ran in the isolated invocation of mutant 10"
        cases = {
            "filtered": ({"10": filtered(10)}, "mutant 10 was not tested in isolation"),
            "compile-error": ({"10": row(10, "CompileError", "Mutant caused compile errors")},
                              "mutant 10 was not tested in isolation"),
            "main-killed": ({"7": row(7, "Killed")}, ran.format(7)),
            "main-killed-other-ignore": ({"7": row(7, "Ignored", "Removed by block already covered filter")}, ran.format(7)),
            "filtered-survived": ({"9": row(9, "Survived")}, ran.format(9)),
            "compile-error-killed": ({"8": row(8, "Killed")}, ran.format(8)),
            "identity": ({"7": {**filtered(7), "replacement": "true"}}, "mutant 7 identity differs in isolation"),
            "inventory": ({}, "isolated inventory differs"),
        }
        for name, (changes, message) in cases.items():
            rows = self.isolated(**changes)
            if name == "inventory":
                rows = [value for value in rows if value["id"] != "12"]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, message):
                workflow.merge_isolated(self.main(), self.ITEM, rows)


class ReconcileTests(unittest.TestCase):
    def test_single_part_passes_records_through(self):
        rows = [row(1, "Killed"), filtered(2)]
        self.assertEqual(([rows], rows), workflow.reconcile([rows]))

    def test_each_mutant_is_taken_from_its_one_owner(self):
        first = [row(1, "Killed"), filtered(2), row(3, "Ignored", "Removed by block already covered filter")]
        second = [filtered(1), row(2, "Survived"), filtered(3)]
        owned, population = workflow.reconcile([first, second])
        self.assertEqual([["1", "3"], ["2"]], [[record["id"] for record in rows] for rows in owned])
        self.assertEqual([("1", "Killed"), ("2", "Survived"), ("3", "Ignored")],
                         [(record["id"], record["status"]) for record in population])

    def test_identical_compile_errors_and_early_ignores_count_once(self):
        def part():
            return [row(1, "CompileError"), row(2, "Ignored", "Removed by ignore mutation filter")]
        owned, population = workflow.reconcile([part(), part()])
        self.assertEqual([[], []], owned)
        self.assertEqual(part(), population)

    def test_gaps_overlaps_and_inconsistent_inventories_fail(self):
        block = "Removed by block already covered filter"
        location = {"start": {"line": 2, "column": 1}, "end": {"line": 2, "column": 2}}
        cases = {
            "has no owning span": [[filtered(1)], [filtered(1)]],
            "more than one owning span": [[row(1, "Killed")], [row(1, "Killed")]],
            "more than one owning span ": [[row(1, "Killed")], [row(1, "Ignored", block)]],
            "compile error differs across spans": [[row(1, "CompileError")], [filtered(1)]],
            "compile error differs across spans ": [[row(1, "CompileError", "a")], [row(1, "CompileError", "b")]],
            "span inventories differ": [[row(1, "Killed")], [row(1, "Killed"), filtered(2)]],
            "span inventories differ ": [[row(1, "Killed")], [filtered(2)]],
            "identity differs across spans": [[row(1, "Killed")], [filtered(1, replacement="true")]],
            "identity differs across spans ": [[row(1, "Killed")], [filtered(1, mutatorName="Other")]],
            "identity differs across spans  ": [[row(1, "Killed")], [filtered(1, location=location)]],
        }
        for message, parts in cases.items():
            with self.subTest(message=message, parts=parts), self.assertRaisesRegex(ValueError, message.strip()):
                workflow.reconcile(parts)
        self.assertEqual(([[], []], []), workflow.reconcile([[], []]))


class AggregationTests(unittest.TestCase):
    def setUp(self):
        legacy_layout(self)
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def assert_incomplete(self, fixture, **overrides):
        result, summary = fixture.invoke(**overrides)
        self.assertEqual(1, result)
        self.assertIs(summary["measurement_complete"], False)
        self.assertIsNone(summary["break_passed"])
        self.assertTrue(summary["incomplete_reasons"])
        self.assertTrue((fixture.output / "summary.md").is_file())
        self.assertTrue((fixture.output / "survivors.json").is_file())

    def test_coordinated_receipts_bind_each_shard_to_its_run_and_attempt(self):
        import c5_campaign

        companion_id, companion_attempt = "67890", "1"
        companion_shard = "phase"
        repository = "owner/repo"
        layout = {
            "coordinator": {name: path for name, path in workflow.SHARDS.items() if name != companion_shard},
            "companion": {companion_shard: workflow.SHARDS[companion_shard]},
        }
        runs = {
            role: {"id": int(run_id), "attempt": int(attempt), "path": c5_campaign.PATHS[role],
                   "created_at": "2026-10-25T17:59:00Z"}
            for role, run_id, attempt in (("coordinator", RUN_ID, ATTEMPT),
                                          ("companion", companion_id, companion_attempt))
        }
        manifest = {
            "schema": 1, "repository": repository, "commit": COMMIT, "runs": runs,
            "incomplete_reasons": [],
            "shards": {name: {"target": path, "run_id": str(runs[role]["id"]),
                             "run_attempt": str(runs[role]["attempt"])}
                       for role, entries in layout.items() for name, path in entries.items()},
        }
        for variant in ("complete", "wrong attempt", "wrong tree", "duplicate", "missing",
                        "failed job", "missing manifest"):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory(dir=self.directory) as temporary:
                directory = Path(temporary)
                fixture = AggregateFixture(directory)
                original = fixture.paths[companion_shard]
                artifact = fixture.input / f"c5-mutation-{companion_id}-{companion_attempt}-{companion_shard}"
                fixture.paths[companion_shard] = original.rename(artifact)
                fixture.receipts[companion_shard].update(
                    run_id=companion_id, run_attempt=ATTEMPT if variant == "wrong attempt" else companion_attempt,
                    tree="3" * 40 if variant == "wrong tree" else TREE)
                fixture.save(companion_shard)
                if variant == "duplicate":
                    shutil.copytree(artifact, original)
                elif variant == "missing":
                    shutil.rmtree(artifact)
                manifest_path = directory / "campaign.json"
                if variant != "missing manifest":
                    reasons = ["companion job failed"] if variant == "failed job" else []
                    write_json(manifest_path, {**manifest, "incomplete_reasons": reasons})
                with (patch.object(c5_campaign, "matrices", return_value=layout),
                      patch.object(workflow, "git", side_effect=[COMMIT.encode(), TREE.encode()]),
                      patch.dict(os.environ, {"GITHUB_REPOSITORY": repository})):
                    result = workflow.aggregate(fixture.input, COMMIT, RUN_ID, ATTEMPT,
                                                fixture.output, manifest_path)
                summary = json.loads((fixture.output / "summary.json").read_bytes())
                self.assertEqual(variant != "complete", result == 1)
                self.assertIs(summary["measurement_complete"], variant == "complete")
                if variant == "missing manifest":
                    self.assertIsNone(summary["campaign_manifest_sha256"])
                    self.assertIn("publication", summary["shards"])
                    self.assertNotIn(companion_shard, summary["shards"])
                else:
                    self.assertEqual(digest(manifest_path), summary["campaign_manifest_sha256"])
                    self.assertEqual(manifest_path.read_bytes(), (fixture.output / "campaign.json").read_bytes())

    def test_combined_threshold_keeps_below_threshold_shards(self):
        populations = [["Survived"], ["Killed"] * 3, ["Killed"], ["Killed"] * 2 + ["Survived"] * 3, ["Killed"], ["Killed"], ["Killed"], ["Killed"]] + [["Killed"], ["Killed"], ["Killed"], ["Killed"]] + [["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"]]
        fixture = AggregateFixture(self.directory, populations)
        for key in workflow.TARGETS:
            fixture.add_shared(key, [mutant("extra-CompileError", "CompileError"), mutant("extra-Ignored", "Ignored")])
            fixture.add_owned(key, [mutant("extra-RuntimeError", "RuntimeError")])
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertIs(summary["measurement_complete"], True)
        self.assertIs(summary["break_passed"], True)
        self.assertEqual((19, 23), (summary["numerator"], summary["denominator"]))
        self.assertEqual(17, summary["status_counts"]["CompileError"])
        self.assertEqual(17, summary["status_counts"]["RuntimeError"])
        self.assertEqual(17, summary["status_counts"]["Ignored"])
        self.assertEqual(2, fixture.receipts["phase"]["child_exit_code"])
        self.assertTrue((fixture.output / "summary.md").is_file())
        self.assertTrue((fixture.output / "survivors.json").is_file())

    def test_failed_companion_download_preserves_verified_partial_aggregate(self):
        self.assert_companion_gap_preserves_partial_aggregate(missing=False)

    def test_missing_companion_archive_preserves_verified_partial_aggregate(self):
        self.assert_companion_gap_preserves_partial_aggregate(missing=True)

    def assert_companion_gap_preserves_partial_aggregate(self, missing):
        from zipfile import ZipFile
        import c5_campaign
        import c5_companion_artifacts as downloader

        fixture = AggregateFixture(self.directory)
        companion_id, companion_attempt = "67890", "3"
        repository = "owner/repo"
        peers = ("phase", "publication")
        layout = {
            role: {shard: target for shard, target in workflow.SHARDS.items()
                   if (shard in peers) == (role == "companion")}
            for role in c5_campaign.PATHS
        }
        runs = {
            role: {"id": int(rid), "attempt": int(attempt), "path": c5_campaign.PATHS[role],
                   "created_at": "2026-10-25T17:59:00Z"}
            for role, rid, attempt in (("coordinator", RUN_ID, ATTEMPT),
                                       ("companion", companion_id, companion_attempt))
        }
        manifest = self.directory / "campaign.json"
        write_json(manifest, {
            "schema": 1, "repository": repository, "commit": COMMIT, "runs": runs,
            "incomplete_reasons": [],
            "shards": {name: {"target": path, "run_id": str(runs[role]["id"]),
                              "run_attempt": str(runs[role]["attempt"])}
                       for role, entries in layout.items() for name, path in entries.items()},
        })
        fixture.receipts["phase"].update(run_id=companion_id, run_attempt=companion_attempt)
        fixture.save("phase")
        data = io.BytesIO()
        phase = fixture.paths["phase"]
        with ZipFile(data, "w") as archive:
            for path in phase.rglob("*"):
                if path.is_file():
                    archive.write(path, path.relative_to(phase).as_posix())
        archive_bytes = data.getvalue()
        for shard in peers:
            shutil.rmtree(fixture.paths[shard])
        artifacts = [
            {"name": f"c5-mutation-{companion_id}-{attempt}-{shard}",
             "id": number, "expired": False, "size_in_bytes": len(archive_bytes),
             "digest": "sha256:" + hashlib.sha256(archive_bytes).hexdigest(),
             "workflow_run": {"id": int(companion_id), "head_sha": COMMIT}}
            for number, (shard, attempt) in enumerate(
                (("phase", companion_attempt), ("publication", "1" if missing else companion_attempt)), 1)
        ]
        companion_run = {
            "id": int(companion_id), "run_attempt": int(companion_attempt),
            "path": c5_campaign.PATHS["companion"], "event": "workflow_dispatch",
            "head_branch": "main", "head_sha": COMMIT, "repository": {"full_name": repository},
            "head_repository": {"full_name": repository}, "created_at": runs["companion"]["created_at"],
        }
        downloads = []

        class Transport:
            def request(self, path, consume):
                if "/attempts/" in path:
                    return json.dumps(companion_run).encode()
                if "/artifacts?" in path:
                    return json.dumps({"total_count": len(artifacts), "artifacts": artifacts}).encode()
                downloads.append(path)
                if path.endswith("/1/zip"):
                    return consume(io.BytesIO(archive_bytes), float("inf"))
                raise downloader.DownloadError("GitHub request exhausted retries (HTTP 403 rate limit)")

        args = ["downloader", "--repository", repository, "--commit", COMMIT,
                "--manifest", str(manifest), "--output-dir", str(fixture.input)]
        stderr = io.StringIO()
        with (patch.object(sys, "argv", args),
              patch.dict(os.environ, {"GH_TOKEN": "synthetic", "GITHUB_REPOSITORY": repository}),
              patch.object(c5_campaign, "matrices", return_value=layout),
              patch.object(downloader, "Transport", return_value=Transport()),
              patch.object(workflow, "git", side_effect=[COMMIT.encode(), TREE.encode()]),
              contextlib.redirect_stderr(stderr)):
            self.assertEqual(downloader.main(), 1)
            result = workflow.aggregate(fixture.input, COMMIT, RUN_ID, ATTEMPT, fixture.output, manifest)

        self.assertEqual(downloads, [f"/repos/{repository}/actions/artifacts/{number}/zip"
                                     for number in ([1] if missing else [1, 2])])
        self.assertIn("missing companion artifacts" if missing else "GitHub request exhausted retries", stderr.getvalue())
        summary = json.loads((fixture.output / "summary.json").read_text())
        self.assertEqual(result, 1)
        self.assertIs(summary["measurement_complete"], False)
        self.assertIsNone(summary["break_passed"])
        self.assertIsNone(summary["score_percent"])
        self.assertIn("phase", summary["shards"])
        self.assertIn("a01", summary["shards"])
        self.assertNotIn("publication", summary["shards"])
        self.assertTrue(any(reason.startswith("publication:") for reason in summary["incomplete_reasons"]))
        self.assertTrue((fixture.input / f"c5-mutation-{companion_id}-{companion_attempt}-phase" / "receipt.json").is_file())
        self.assertTrue((fixture.output / "summary.md").is_file())
        self.assertTrue((fixture.output / "survivors.json").is_file())

    def test_missing_second_companion_archive_preserves_verified_partial_aggregate(self):
        from zipfile import ZipFile
        import c5_campaign
        import c5_companion_artifacts as downloader

        fixture = AggregateFixture(self.directory)
        repository = "owner/repo"
        ids = {"coordinator": (RUN_ID, ATTEMPT), "companion": ("67890", "1"), "companion2": ("67891", "1")}
        peers = {"phase": "companion", "publication": "companion2"}
        layout = {role: {shard: target for shard, target in workflow.SHARDS.items()
                         if peers.get(shard, "coordinator") == role}
                  for role in c5_campaign.ALL_PATHS}
        runs = {role: {"id": int(rid), "attempt": int(attempt), "path": c5_campaign.ALL_PATHS[role],
                       "created_at": "2026-10-25T17:59:00Z"} for role, (rid, attempt) in ids.items()}
        manifest = self.directory / "campaign.json"
        write_json(manifest, {
            "schema": 1, "repository": repository, "commit": COMMIT, "runs": runs, "incomplete_reasons": [],
            "shards": {name: {"target": path, "run_id": str(runs[role]["id"]),
                              "run_attempt": str(runs[role]["attempt"])}
                       for role, entries in layout.items() for name, path in entries.items()},
        })
        fixture.receipts["phase"].update(run_id="67890", run_attempt="1")
        fixture.save("phase")
        data = io.BytesIO()
        phase = fixture.paths["phase"]
        with ZipFile(data, "w") as archive:
            for path in phase.rglob("*"):
                if path.is_file():
                    archive.write(path, path.relative_to(phase).as_posix())
        archive_bytes = data.getvalue()
        for shard in peers:
            shutil.rmtree(fixture.paths[shard])
        artifacts = {67890: [{"name": "c5-mutation-67890-1-phase", "id": 1, "expired": False,
                              "size_in_bytes": len(archive_bytes),
                              "digest": "sha256:" + hashlib.sha256(archive_bytes).hexdigest(),
                              "workflow_run": {"id": 67890, "head_sha": COMMIT}}],
                     67891: []}
        run_documents = {int(rid): {"id": int(rid), "run_attempt": int(attempt), "path": c5_campaign.ALL_PATHS[role],
                                    "event": "workflow_dispatch", "head_branch": "main", "head_sha": COMMIT,
                                    "repository": {"full_name": repository},
                                    "head_repository": {"full_name": repository},
                                    "created_at": runs[role]["created_at"]}
                         for role, (rid, attempt) in ids.items()}

        class Transport:
            def request(self, path, consume):
                run_id = int(path.split("/runs/")[1].split("/")[0]) if "/runs/" in path else None
                if "/artifacts?" in path:
                    return json.dumps({"total_count": len(artifacts[run_id]), "artifacts": artifacts[run_id]}).encode()
                if path.endswith("/zip"):
                    return consume(io.BytesIO(archive_bytes), float("inf"))
                return json.dumps(run_documents[run_id]).encode()

        tree = self.directory / "tree"
        tree.mkdir()
        (tree / c5_campaign.COMPANION2_PATH.rsplit("/", 1)[1]).write_bytes(b"second companion")
        args = ["downloader", "--repository", repository, "--commit", COMMIT,
                "--manifest", str(manifest), "--output-dir", str(fixture.input)]
        stderr = io.StringIO()
        with (patch.object(sys, "argv", args),
              patch.dict(os.environ, {"GH_TOKEN": "synthetic", "GITHUB_REPOSITORY": repository}),
              patch.object(c5_campaign, "matrices", return_value=layout),
              patch.object(c5_campaign, "workflow_sources", return_value=(b"first", b"second")),
              patch.object(c5_campaign.c5_runtime, "companion2_template_matches", return_value=True),
              patch.object(c5_campaign, "ROOT", tree),
              patch.object(c5_campaign, "COMPANION2_PATH", c5_campaign.COMPANION2_PATH.rsplit("/", 1)[1]),
              patch.object(downloader, "Transport", return_value=Transport()),
              patch.object(workflow, "git", side_effect=[COMMIT.encode(), TREE.encode()]),
              contextlib.redirect_stderr(stderr)):
            self.assertEqual(downloader.main(), 1)
            result = workflow.aggregate(fixture.input, COMMIT, RUN_ID, ATTEMPT, fixture.output, manifest)

        self.assertIn("missing companion artifacts: c5-mutation-67891-1-publication", stderr.getvalue())
        summary = json.loads((fixture.output / "summary.json").read_text())
        self.assertEqual(result, 1)
        self.assertIs(summary["measurement_complete"], False)
        self.assertIsNone(summary["break_passed"])
        self.assertIn("phase", summary["shards"])
        self.assertIn("a01", summary["shards"])
        self.assertNotIn("publication", summary["shards"])
        self.assertTrue(any(reason.startswith("publication:") for reason in summary["incomplete_reasons"]))
        self.assertTrue((fixture.input / "c5-mutation-67890-1-phase" / "receipt.json").is_file())

    def test_receipt_requires_statsbeat_disabled_override(self):
        for value in (None, "false"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as temp:
                fixture = AggregateFixture(Path(temp))
                overrides = fixture.receipts["phase"]["environment_overrides"]
                if value is None:
                    del overrides["APPLICATIONINSIGHTS_STATSBEAT_DISABLED"]
                else:
                    overrides["APPLICATIONINSIGHTS_STATSBEAT_DISABLED"] = value
                fixture.save("phase")
                result, summary = fixture.invoke()
                self.assertEqual(1, result)
                self.assertIs(summary["measurement_complete"], False)
                self.assertTrue(any("malformed invocation receipt" in reason
                                    for reason in summary["incomplete_reasons"]))

    def test_cross_shard_projection_inputs_must_match(self):
        fixture = AggregateFixture(self.directory)
        artifact = fixture.paths["publication"]
        path = artifact / "projection.json"
        manifest = json.loads(path.read_text())
        for field in ("original_sha256", "before_sha256", "after_sha256"):
            manifest[field]["scenarios/extra.json"] = "f" * 64
        write_json(path, manifest)
        fixture.receipts["publication"]["projection_manifest_sha256"] = digest(path)
        fixture.save("publication")
        self.assert_incomplete(fixture)

    def test_projection_or_report_tampering_is_incomplete(self):
        cases = ("missing", "hash", "policy", "target", "target-bytes", "excluded-bytes", "test-bytes", "drift", "disabled", "report-source")
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                fixture = AggregateFixture(Path(temp))
                artifact = fixture.paths["phase"]
                path = artifact / "projection.json"
                manifest = json.loads(path.read_text())
                if case == "missing":
                    path.unlink()
                elif case == "hash":
                    path.write_text("{}")
                elif case == "target-bytes":
                    (artifact / "projection-src/src/Parchwell.Verifier/Judge/PhaseJudge.cs").write_text("changed")
                elif case == "excluded-bytes":
                    (artifact / "projection-src/src/Parchwell.Verifier/VerifyRun/A01/WorkloadRecorder.cs").write_text("changed")
                elif case == "report-source":
                    fixture.reports["phase"]["files"]["/synthetic/src/Parchwell.Verifier/Judge/PhaseJudge.cs"]["source"] = "changed"
                else:
                    if case == "policy": manifest["policy"] = "other"
                    elif case == "target": manifest["target"] = workflow.SHARDS["publication"]
                    elif case == "disabled": manifest["disabled"].clear()
                    elif case == "drift": manifest["after_sha256"] = None
                    else:
                        manifest["before_sha256"]["tests/Parchwell.Verifier.Tests/SyntheticTests.cs"] = "f" * 64
                        manifest["after_sha256"] = dict(manifest["before_sha256"])
                    write_json(path, manifest)
                    fixture.receipts["phase"]["projection_manifest_sha256"] = digest(path)
                fixture.save("phase")
                self.assert_incomplete(fixture)

    def test_complete_below_threshold_stays_complete(self):
        fixture = AggregateFixture(self.directory, [
            ["Survived"], ["Killed", "Killed", "Survived"], ["Killed"],
            ["Killed", "Killed", "Survived", "Survived", "Survived"], ["Survived"], ["Survived"], ["Killed"], ["Killed"],
        ] + [["Killed"], ["Killed"], ["Killed"], ["Survived"]] + [["Survived"], ["Survived"], ["Survived"], ["Survived"], ["Survived"]])
        for key in workflow.TARGETS:
            fixture.add_shared(key, [mutant("extra-CompileError", "CompileError"), mutant("extra-Ignored", "Ignored")])
            fixture.add_owned(key, [mutant("extra-RuntimeError", "RuntimeError")])
        result, summary = fixture.invoke()
        self.assertEqual(1, result)
        self.assertIs(summary["measurement_complete"], True)
        self.assertIs(summary["break_passed"], False)
        self.assertEqual((10, 23), (summary["numerator"], summary["denominator"]))

    def test_timeout_and_no_coverage_score_populations(self):
        fixture = AggregateFixture(self.directory, [
            ["Killed", "Timeout", "Survived"], ["Killed", "Timeout", "NoCoverage"],
            ["Killed", "Timeout", "NoCoverage"], ["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"],
        ] + [["Killed"], ["Killed"], ["Killed"], ["Killed"]] + [["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"]])
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertEqual((20, 23), (summary["numerator"], summary["denominator"]))
        self.assertGreaterEqual(100 * summary["numerator"], 60 * summary["denominator"])
        self.assertEqual({"Killed": 17, "Timeout": 3, "Survived": 1, "NoCoverage": 2,
                          "CompileError": 0, "RuntimeError": 0, "Ignored": 0}, summary["status_counts"])

    def test_identity_and_completeness_failures(self):
        cases = {
            "commit": ("commit", "other"), "run": ("run_id", "other"),
            "attempt": ("run_attempt", "other"), "shard": ("shard", "other"),
            "target": ("target", "Other.cs"), "tree": ("tree", "other"),
            "dirty-before": ("tracked_clean_before", False), "dirty-after": ("tracked_clean_after", False),
            "termination": ("termination_reason", "time_cap_exceeded"),
            "not-completed": ("command_completed", False), "execution": ("child_exit_code", 1),
            "source-before": ("source_sha256_before", {"src/a.cs": "b" * 64}),
            "source-after": ("source_sha256_after", {"src/a.cs": "b" * 64}),
            "empty-source": ("source_sha256_before", {}),
            "config-hash": ("config_sha256_after", "bad"),
            "report-hash": ("report_sha256", "bad"), "log-hash": ("command_log_sha256", "bad"),
        }
        for name, (key, value) in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                fixture.receipts["phase"][key] = value
                write_json(fixture.paths["phase"] / "receipt.json", fixture.receipts["phase"])
                self.assert_incomplete(fixture)

    def test_mismatched_source_across_shards(self):
        fixture = AggregateFixture(self.directory)
        source = {"src/Parchwell.Verifier/Synthetic.cs": "b" * 64}
        fixture.receipts["phase"]["source_sha256_before"] = source
        fixture.receipts["phase"]["source_sha256_after"] = source
        fixture.save("phase")
        self.assert_incomplete(fixture)

    def test_expected_identity_mismatch(self):
        for name in ("expected_commit", "run_id", "run_attempt"):
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                self.assert_incomplete(AggregateFixture(Path(directory)), **{name: "other"})

    def test_missing_malformed_or_extra_evidence(self):
        for name in ("shard", "report", "receipt", "config", "log", "malformed-report", "malformed-receipt", "extra"):
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                artifact = fixture.paths["phase"]
                if name == "shard":
                    artifact.rename(artifact.with_name("unrelated"))
                elif name == "extra":
                    (fixture.input / f"c5-mutation-{RUN_ID}-{ATTEMPT}-extra").mkdir()
                elif name.startswith("malformed"):
                    path = artifact / ("receipt.json" if name.endswith("receipt") else "stryker/reports/mutation-report.json")
                    path.write_text("{invalid")
                    if name.endswith("report"):
                        fixture.receipts["phase"]["report_sha256"] = digest(path)
                        write_json(artifact / "receipt.json", fixture.receipts["phase"])
                else:
                    path = {"report": "stryker/reports/mutation-report.json", "receipt": "receipt.json",
                            "config": "shard-config.json", "log": "command.log"}[name]
                    (artifact / path).unlink()
                self.assert_incomplete(fixture)

    def test_input_path_as_file_still_records_incomplete_summary(self):
        fixture = AggregateFixture(self.directory)
        fixture.input = self.directory / "not-a-directory"
        fixture.input.write_text("unsupported input")
        self.assert_incomplete(fixture)

    def test_missing_receipt_field_is_incomplete(self):
        fixture = AggregateFixture(self.directory)
        del fixture.receipts["phase"]["argv"]
        write_json(fixture.paths["phase"] / "receipt.json", fixture.receipts["phase"])
        self.assert_incomplete(fixture)

    def test_report_scope_schema_and_status_failures(self):
        cases = ("duplicate-id", "duplicate-path", "unknown", "pending", "notrun", "location", "bool-location",
                 "foreign", "zero-score", "missing-target", "schema", "language", "source", "empty-mutants")
        for name in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                report = fixture.reports["phase"]
                key = "/synthetic/src/Parchwell.Verifier/" + workflow.SHARDS["phase"]
                entry = report["files"][key]
                rows = fixture.target_rows("phase")
                if name == "duplicate-id":
                    rows.append(copy.deepcopy(rows[0]))
                elif name == "duplicate-path":
                    report["files"][workflow.SHARDS["phase"]] = copy.deepcopy(entry)
                elif name in ("unknown", "pending", "notrun"):
                    rows[0]["status"] = {"unknown": "Unknown", "pending": "Pending", "notrun": "NotRun"}[name]
                elif name in ("location", "bool-location"):
                    rows[0]["location"]["start"]["line"] = 0 if name == "location" else True
                elif name == "foreign":
                    report["files"]["/synthetic/src/Parchwell.Verifier/Other.cs"] = {
                        "language": "cs", "source": "true", "mutants": [mutant("other", "Killed")],
                    }
                elif name == "zero-score":
                    rows[:] = [mutant("0", "Ignored"), mutant("1", "CompileError")]
                elif name == "missing-target":
                    del report["files"][key]
                elif name == "schema":
                    report["schemaVersion"] = 2
                elif name == "language":
                    entry["language"] = "none"
                elif name == "source":
                    entry["source"] = None
                elif name == "empty-mutants":
                    # One empty span cannot establish an empty whole target.
                    fixture.target_rows("single-action-repeat-p1").clear()
                fixture.save("single-action-repeat-p1" if name == "empty-mutants" else "phase")
                self.assert_incomplete(fixture)

    def test_verified_empty_target_and_nonempty_zero_score_boundaries(self):
        for status in (None, "CompileError", "Ignored", "RuntimeError"):
            with self.subTest(status=status), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                populations = [["Killed"] for _ in workflow.TARGETS]
                populations[0] = [] if status is None else [status]
                fixture = AggregateFixture(Path(directory), populations)
                result, summary = fixture.invoke()
                if status is None:
                    self.assertEqual(0, result)
                    self.assertTrue(summary["measurement_complete"])
                    self.assertTrue(summary["break_passed"])
                    self.assertEqual((0, 0, True), tuple(summary["targets"]["phase"][key]
                                                        for key in ("numerator", "denominator", "no_mutants")))
                    self.assertFalse(summary["targets"]["publication"]["no_mutants"])
                    self.assertEqual((16, 16), (summary["numerator"], summary["denominator"]))
                else:
                    self.assertEqual(1, result)
                    self.assertFalse(summary["measurement_complete"])
                    self.assertIsNone(summary["break_passed"])
                    self.assertTrue(any("assigned target has no score population" in reason
                                        for reason in summary["incomplete_reasons"]))

    def test_empty_target_still_requires_real_complete_bound_evidence(self):
        for case in ("missing", "placeholder", "mismatched-source", "incomplete", "missing-owner"):
            with self.subTest(case=case), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                populations = [[]] + [["Killed"] for _ in list(workflow.TARGETS)[1:]]
                fixture = AggregateFixture(Path(directory), populations)
                if case == "missing":
                    (fixture.paths["phase"] / workflow.REPORT_PATH).unlink()
                elif case == "placeholder":
                    entry = fixture.reports["phase"]["files"]["/synthetic/src/Parchwell.Verifier/" + workflow.SHARDS["phase"]]
                    entry.update(language="none", source="File ignored by mutate filter")
                    fixture.save("phase")
                elif case == "mismatched-source":
                    entry = fixture.reports["phase"]["files"]["/synthetic/src/Parchwell.Verifier/" + workflow.SHARDS["phase"]]
                    entry["source"] = "different source"
                    fixture.save("phase")
                elif case == "incomplete":
                    fixture.receipts["phase"]["command_completed"] = False
                    fixture.save("phase")
                else:
                    for shard in fixture.members("single-action-repeat"):
                        fixture.target_rows(shard)[0].update(FILTERED)
                        fixture.save(shard)
                self.assert_incomplete(fixture)

    def test_all_empty_targets_cannot_pass_combined_score(self):
        fixture = AggregateFixture(self.directory, [[] for _ in workflow.TARGETS])
        result, summary = fixture.invoke()
        self.assertEqual(1, result)
        self.assertFalse(summary["measurement_complete"])
        self.assertIsNone(summary["break_passed"])
        self.assertIn("combined score population is empty", summary["incomplete_reasons"])
        self.assertTrue(all(target["no_mutants"] for target in summary["targets"].values()))

    def test_foreign_ignored_records_and_windows_paths_are_supported(self):
        fixture = AggregateFixture(self.directory)
        for shard in workflow.SHARDS:
            report = fixture.reports[shard]
            report["files"]["Foreign.cs"] = {"language": "cs", "source": "true", "mutants": [mutant("ignore", "Ignored")]}
            report["files"] = {key.replace("/", "\\"): value for key, value in report["files"].items()}
            report["projectRoot"] = report["projectRoot"].replace("/", "\\")
            fixture.save(shard)
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertEqual(17, summary["denominator"])
        self.assertEqual(0, summary["status_counts"]["Ignored"])

    def test_foreign_compile_errors_do_not_enter_score_population(self):
        fixture = AggregateFixture(self.directory)
        for shard in workflow.SHARDS:
            fixture.reports[shard]["files"]["Foreign.cs"] = {
                "language": "cs", "source": "true",
                "mutants": [mutant("foreign-compile", "CompileError"),
                            mutant("foreign-ignore", "Ignored")],
            }
            fixture.save(shard)
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertIs(summary["measurement_complete"], True)
        self.assertIs(summary["break_passed"], True)
        self.assertEqual((17, 17), (summary["numerator"], summary["denominator"]))
        self.assertEqual({"Killed": 17, "Timeout": 0, "Survived": 0, "NoCoverage": 0,
                          "CompileError": 0, "RuntimeError": 0, "Ignored": 0}, summary["status_counts"])
        survivors = json.loads((fixture.output / "survivors.json").read_text())
        self.assertEqual([], survivors["survivors"])
        self.assertEqual([], survivors["disposition_sample"])
        self.assertEqual(0, survivors["unreviewed_beyond_cap"])

    def test_foreign_statuses_other_than_ignored_and_compile_error_are_incomplete(self):
        statuses = ("Killed", "Survived", "Timeout", "NoCoverage", "RuntimeError",
                    "Pending", "NotRun", "Unknown")
        for status in statuses:
            with self.subTest(status=status), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                fixture.reports["phase"]["files"]["Foreign.cs"] = {
                    "language": "cs", "source": "true", "mutants": [mutant("foreign", status)],
                }
                fixture.save("phase")
                self.assert_incomplete(fixture)
                summary = json.loads((fixture.output / "summary.json").read_text())
                self.assertNotIn("phase", summary["shards"])
                self.assertIn("phase: foreign mutant with disallowed status", summary["incomplete_reasons"])
                self.assertNotIn("phase: target incomplete because a span shard is incomplete",
                                 summary["incomplete_reasons"])

    def test_actual_config_is_checked_even_when_hashes_match(self):
        fixture = AggregateFixture(self.directory)
        path = fixture.paths["phase"] / "shard-config.json"
        config = json.loads(path.read_text())
        config["stryker-config"]["coverage-analysis"] = "perTest"
        write_json(path, config)
        fixture.save("phase")
        self.assert_incomplete(fixture)

    def test_survivor_sampling_does_not_change_raw_score(self):
        fixture = AggregateFixture(self.directory, [["Killed"] + ["Survived"] * 51,
                                                     ["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"]] + [["Killed"], ["Killed"], ["Killed"], ["Killed"]] + [["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"]])
        result, summary = fixture.invoke()
        self.assertEqual(1, result)
        self.assertIs(summary["measurement_complete"], True)
        self.assertEqual((17, 68), (summary["numerator"], summary["denominator"]))
        survivors = json.loads((fixture.output / "survivors.json").read_text())
        self.assertEqual(51, len(survivors["survivors"]))
        self.assertEqual(50, len(survivors["disposition_sample"]))
        self.assertEqual(1, survivors["unreviewed_beyond_cap"])
        self.assertEqual(survivors["survivors"][:50], survivors["disposition_sample"])
        ordered = sorted(survivors["survivors"], key=lambda row: (
            row["file"], row["location"]["start"]["line"], row["location"]["start"]["column"],
            row["location"]["end"]["line"], row["location"]["end"]["column"], row["id"]))
        self.assertEqual(ordered, survivors["survivors"])

    def test_aggregate_never_overwrites_existing_output(self):
        fixture = AggregateFixture(self.directory)
        fixture.invoke()
        saved = {path.name: path.read_bytes() for path in fixture.output.iterdir()}
        self.assertEqual(1, workflow.aggregate(fixture.input, COMMIT, RUN_ID, ATTEMPT, fixture.output))
        self.assertEqual(saved, {path.name: path.read_bytes() for path in fixture.output.iterdir()})

    def test_span_shards_combine_into_one_target_population(self):
        fixture = AggregateFixture(self.directory, [["Killed"]] * 4 + [
            ["Killed", "Survived", "Killed"], ["Killed"] * 6 + ["Survived"] * 2, ["Killed"], ["Killed"]] + [["Killed"], ["Killed"], ["Killed"], ["Killed"]] + [["Killed"], ["Killed"], ["Killed"], ["Killed"], ["Killed"]])
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertEqual((23, 26), (summary["numerator"], summary["denominator"]))
        target = summary["targets"]["single-action-configuration"]
        self.assertEqual(8, target["parts"])
        self.assertEqual((6, 2), (target["status_counts"]["Killed"], target["status_counts"]["Survived"]))
        self.assertEqual((6, 8), (target["numerator"], target["denominator"]))
        self.assertEqual([1, 1, 1, 1, 1, 1, 1, 1], [summary["shards"][f"single-action-configuration-p{i}"]["denominator"]
                                                    for i in range(1, 9)])
        self.assertEqual([104, 130], summary["shards"]["single-action-configuration-p5"]["span"])
        self.assertIsNone(summary["shards"]["phase"]["span"])
        self.assertEqual(28, len(summary["shards"]))
        self.assertEqual([], summary["rebalance_needed"])
        self.assertEqual(1800, summary["rebalance_threshold_seconds"])

    def test_span_reconciliation_failures_are_incomplete(self):
        def make_gap(fixture):
            fixture.target_rows("single-action-repeat-p1")[0].update(FILTERED)

        def make_overlap(fixture):
            fixture.target_rows("single-action-repeat-p2")[0] = mutant(0, "Killed")

        def make_compile_error(fixture):
            fixture.target_rows("single-action-repeat-p1")[0] = mutant(0, "CompileError")

        def add_extra_id(fixture):
            fixture.target_rows("single-action-repeat-p3").append({**mutant(99, "Ignored"), **FILTERED})

        for change in (make_gap, make_overlap, make_compile_error, add_extra_id):
            with self.subTest(change=change.__name__), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                change(fixture)
                for shard in fixture.members("single-action-repeat"):
                    fixture.save(shard)
                result, summary = fixture.invoke()
                self.assertEqual(1, result)
                self.assertIs(summary["measurement_complete"], False)
                self.assertNotIn("single-action-repeat", summary["targets"])
                self.assertEqual(1, len([reason for reason in summary["incomplete_reasons"]
                                         if reason.startswith("single-action-repeat: ")]))

    def test_failed_span_shard_blocks_its_target(self):
        fixture = AggregateFixture(self.directory)
        (fixture.paths["single-action-configuration-p3"] / "command.log").unlink()
        result, summary = fixture.invoke()
        self.assertEqual(1, result)
        self.assertIn("single-action-configuration: target incomplete because a span shard is incomplete",
                      summary["incomplete_reasons"])
        self.assertNotIn("single-action-configuration-p3", summary["shards"])
        self.assertNotIn("single-action-configuration", summary["targets"])
        self.assertIn("phase", summary["targets"])

    def test_span_config_must_match_recomputed_member_span(self):
        for mutate in (CONFIGURATION + "{26..53}", CONFIGURATION, CONFIGURATION + "{0..26}"):
            with self.subTest(mutate=mutate), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                path = fixture.paths["single-action-configuration-p2"] / "shard-config.json"
                config = json.loads(path.read_text())
                config["stryker-config"]["mutate"] = [mutate]
                write_json(path, config)
                fixture.save("single-action-configuration-p2")
                self.assert_incomplete(fixture)

    def test_elapsed_time_must_be_a_nonnegative_number(self):
        for value in (-0.001, "1", True, None):
            with self.subTest(value=value), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                fixture.receipts["phase"]["elapsed_seconds"] = value
                fixture.save("phase")
                self.assert_incomplete(fixture)
        fixture = AggregateFixture(self.directory)
        fixture.receipts["phase"]["elapsed_seconds"] = 0
        fixture.save("phase")
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertIs(summary["measurement_complete"], True)

    def test_rebalance_lists_slow_shards_without_changing_the_result(self):
        fixture = AggregateFixture(self.directory)
        for shard, elapsed in (("phase", 1799), ("single-action-configuration-p4", 1800),
                               ("single-action-configuration-p5", 1800.001)):
            fixture.receipts[shard]["elapsed_seconds"] = elapsed
            fixture.save(shard)
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertIs(summary["break_passed"], True)
        self.assertEqual([{"shard": "single-action-configuration-p5", "target": CONFIGURATION, "part": 5,
                           "parts": 8, "span": [104, 130], "span_verified": True,
                           "elapsed_seconds": 1800.001}], summary["rebalance_needed"])
        self.assertIn("- `single-action-configuration-p5` took 1800 s, over 1800 s: split part 5 of 8 of "
                      f"`{CONFIGURATION}`, span 104..130.", (fixture.output / "summary.md").read_text())

    def time_out(self, fixture, shard="single-action-repeat-p2"):
        fixture.receipts[shard].update(elapsed_seconds=16200.02, termination_reason="time_cap_exceeded",
                                       command_completed=False, child_exit_code=-9)
        fixture.save(shard)

    def test_timed_out_shard_is_listed_for_rebalance(self):
        fixture = AggregateFixture(self.directory)
        self.time_out(fixture)
        result, summary = fixture.invoke()
        self.assertEqual(1, result)
        self.assertIs(summary["measurement_complete"], False)
        self.assertEqual([{"shard": "single-action-repeat-p2", "target": REPEAT, "part": 2, "parts": 3,
                           "span": [52, 130], "span_verified": False, "elapsed_seconds": 16200.02}],
                         summary["rebalance_needed"])
        self.assertIn(f"split part 2 of 3 of `{REPEAT}`, span 52..130 (unverified).",
                      (fixture.output / "summary.md").read_text())

    def test_rebalance_span_of_unreadable_config_is_unknown(self):
        # Each retained mutate value is otherwise valid evidence with one shape fault.
        mutates = {
            "missing": None, "no-span": [REPEAT], "empty-list": [],
            "two-entries": [REPEAT + "{52..130}", REPEAT + "{52..130}"],
            "not-string": [52], "other-target": [CONFIGURATION + "{52..130}"],
            "trailing-text": [REPEAT + "{52..130}x"],
        }
        for name, mutate in mutates.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = AggregateFixture(Path(directory))
                path = fixture.paths["single-action-repeat-p2"] / "shard-config.json"
                if mutate is not None:
                    config = json.loads(path.read_text())
                    config["stryker-config"]["mutate"] = mutate
                    write_json(path, config)
                self.time_out(fixture)
                if name == "missing":
                    path.unlink()
                result, summary = fixture.invoke()
                self.assertEqual(1, result)
                self.assertEqual([{"shard": "single-action-repeat-p2", "target": REPEAT, "part": 2, "parts": 3,
                                   "span": None, "span_verified": False, "elapsed_seconds": 16200.02}],
                                 summary["rebalance_needed"])
                self.assertIn(f"split part 2 of 3 of `{REPEAT}`.\n", (fixture.output / "summary.md").read_text())

    def static_fixture(self, directory):
        fixture = AggregateFixture(Path(directory), sources={WORKLOAD: STATIC_SOURCE})
        fixture.add_shared("workload", [located(10, "Ignored", 25, 37, 40, reason=MUTATE_FILTER),
                                        located(9, "Ignored", 25, 38, 39, reason=MUTATE_FILTER)])
        main = fixture.target_rows("workload")
        fixture.isolate("workload", {"mutant_id": "9", "span": [245, 246], "exclusions": []},
                        [{**main[0], **FILTERED}, main[1], {**main[2], "status": "Killed", "statusReason": None}])
        fixture.isolate("workload", {"mutant_id": "10", "span": [244, 247], "exclusions": [[245, 246]]},
                        [{**main[0], **FILTERED}, {**main[1], "status": "Survived", "statusReason": None}, main[2]])
        return fixture

    def test_static_mutants_merge_from_their_isolated_invocations(self):
        fixture = self.static_fixture(self.directory)
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertEqual([], summary["incomplete_reasons"])
        counts = summary["targets"]["workload"]["status_counts"]
        self.assertEqual((2, 1, 2), (counts["Killed"], counts["Survived"], summary["targets"]["workload"]["numerator"]))
        self.assertEqual(["9", "10"], summary["shards"]["workload"]["isolated_mutants"])
        self.assertEqual([], summary["shards"]["phase"]["isolated_mutants"])

    def test_isolated_invocation_with_a_surviving_mutant_may_exit_with_code_2(self):
        fixture = self.static_fixture(self.directory)
        entry = next(e for e in fixture.receipts["workload"]["isolated"] if e["mutant_id"] == "10")
        entry["child_exit_code"] = 2
        fixture.save("workload")
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertEqual([], summary["incomplete_reasons"])

    def test_static_isolation_failures_are_incomplete(self):
        def edit_receipt(change):
            def apply(fixture):
                change(fixture.receipts["workload"])
                fixture.save("workload")
            return apply

        def rewrite_isolated(mutant, change, update_receipt=True):
            def apply(fixture):
                folder = fixture.paths["workload"] / "isolated" / mutant
                change(folder)
                entry = next(e for e in fixture.receipts["workload"]["isolated"] if e["mutant_id"] == mutant)
                if update_receipt:
                    entry["config_sha256_before"] = entry["config_sha256_after"] = digest(folder / "config.json")
                    entry["report_sha256"] = digest(folder / "stryker/reports/mutation-report.json")
                    fixture.save("workload")
            return apply

        def report_change(rows_change):
            def change(folder):
                path = folder / "stryker/reports/mutation-report.json"
                report = json.loads(path.read_text())
                rows_change(report["files"]["/synthetic/src/Parchwell.Verifier/" + WORKLOAD]["mutants"])
                write_json(path, report)
            return change

        def main_change(fixture):
            fixture.target_rows("workload")[2].update({"status": "Killed"})
            fixture.target_rows("workload")[2].pop("statusReason")
            fixture.save("workload")

        def source_change(folder):
            path = folder / "stryker/reports/mutation-report.json"
            report = json.loads(path.read_text())
            report["files"]["/synthetic/src/Parchwell.Verifier/" + WORKLOAD]["source"] += " "
            write_json(path, report)

        cases = {
            "missing-entry": (edit_receipt(lambda r: r["isolated"].pop()), "workload: isolated invocation list mismatch"),
            "isolation-error": (edit_receipt(lambda r: r.update(isolation_error="isolated invocation of mutant 10 failed")),
                                "workload: static isolation incomplete"),
            "region": (edit_receipt(lambda r: r.update(static_regions=[])), "workload: static region mismatch"),
            "child": (edit_receipt(lambda r: r["isolated"][1].update(child_exit_code=1)),
                      "workload: isolated child execution error"),
            "malformed": (edit_receipt(lambda r: r["isolated"][1].pop("argv")), "workload: malformed isolated receipt"),
            "plan": (edit_receipt(lambda r: r["isolated"][1].update(exclusions=[])),
                     "workload: isolated invocation differs from plan"),
            "tested-in-main": (main_change, "workload: static mutant 9 tested outside isolation"),
            "report-tamper": (rewrite_isolated("10", report_change(lambda rows: rows.append({})), update_receipt=False),
                              "workload: isolated report hash mismatch"),
            "config": (rewrite_isolated("10", lambda folder: write_json(folder / "config.json", workflow.shard_config("workload", STATIC_SOURCE))),
                       "workload: unexpected isolated configuration"),
            "another-mutant": (rewrite_isolated("10", report_change(lambda rows: rows[0].update(status="Killed", statusReason=None))),
                               "workload: mutant 0 ran in the isolated invocation of mutant 10"),
            "config-hash": (edit_receipt(lambda r: r["isolated"][1].update(config_sha256_before="0" * 64)),
                            "workload: isolated config hash mismatch"),
            "command-log-hash": (edit_receipt(lambda r: r["isolated"][1].update(command_log_sha256="0" * 64)),
                                 "workload: isolated command log hash mismatch"),
            "source-hash": (rewrite_isolated("10", source_change),
                            "workload: report target source mismatch"),
        }
        for name, (change, message) in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=self.directory) as directory:
                fixture = self.static_fixture(directory)
                change(fixture)
                result, summary = fixture.invoke()
                self.assertEqual(1, result)
                self.assertIs(summary["measurement_complete"], False)
                self.assertIn(message, summary["incomplete_reasons"])


CHILD = r'''
import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time

mode = sys.argv[1]
parser = argparse.ArgumentParser()
parser.add_argument('--config-file', type=Path)
parser.add_argument('--output', type=Path)
parser.add_argument('--log-to-file', action='store_true')
parser.add_argument('--verbosity')
args = parser.parse_args(sys.argv[2:])
root = Path.cwd().parents[1]
observed = Path(os.environ['SYNTHETIC_ROOT'])
with (observed / 'calls.txt').open('a') as calls:
    calls.write('called\n')
os.write(1, b'\xffstdout\n')
os.write(2, b'\xfestderr\n')
if mode == 'initial-fail':
    print('src/Early.cs(3,9): error CS0234: The type or namespace name Missing does not exist')
    for index in range(500):
        print('[07:35:59 DBG] noise line %d ' % index + 'x' * 400)
    print('\x1b[38;5;11mStryker.NET failed to mutate your project.\x1b[0m')
    print('Initial testrun has more than 50% failing tests.')
    print('Parchwell.Verifier.Tests.Host.SyntheticTests.GivenFailure_ThenNamed')
    print('State: failed')
    sys.exit(1)
if mode == 'timeout':
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    (observed / 'descendant.pid').write_text(str(child.pid))
    time.sleep(60)
if mode == 'source':
    (root / 'src/input.cs').write_text('modified')
if mode == 'proof':
    assert (root / 'src/Parchwell.Verifier/Judge/PhaseJudge.cs').read_bytes() == b'if (value) return true;'
    assert (root / 'src/Parchwell.Verifier/Excluded.cs').read_bytes().startswith(b'/* Stryker disable all : ')
    assert (root / 'tests/Parchwell.Verifier.Tests/fixture.py').read_bytes() == Path(__file__).read_bytes()
if mode == 'extra-source':
    (root / 'src/Parchwell.Verifier/Unexpected.cs').write_text('return false;')
if mode == 'config':
    with args.config_file.open('a') as config:
        config.write(' ')
if mode.startswith('static'):
    mutate = json.loads(args.config_file.read_text())['stryker-config']['mutate']
    isolated = '{' in mutate[0]
    (args.output / 'logs/test-servers').mkdir(parents=True)
    (args.output / 'logs/test-servers/rpc-synthetic.log').write_bytes(b'Synthetic assertion\nSynthetic stack\ntime.duration-ms: 55\n')
    (args.output / 'logs/log.txt').write_text('synthetic log')
    if (mode == 'static-main-fails' and not isolated) or (mode == 'static-isolated-fails' and isolated):
        sys.exit(1)
    target = root / 'src/Parchwell.Verifier/Judge/PhaseJudge.cs'

    def located(identifier, tested, line, start, end, static):
        value = {'id': identifier, 'mutatorName': 'Synthetic', 'replacement': 'x', 'static': static,
                 'location': {'start': {'line': line, 'column': start}, 'end': {'line': line, 'column': end}}}
        value.update({'status': 'Killed'} if tested else {'status': 'Ignored', 'statusReason': 'Removed by mutate filter'})
        return value

    report = {'schemaVersion': '2', 'projectRoot': str(root / 'src/Parchwell.Verifier'), 'files': {str(target): {
        'language': 'cs', 'source': target.read_text(),
        'mutants': [located('1', not isolated, 2, 17, 21, False), located('2', isolated, 1, 37, 40, True)]}}}
    if mode == 'static-two':
        report['files'][str(target)]['mutants'] = [located('1', not isolated, 3, 17, 21, False),
            located('2', '{36..39}' in mutate[0], 1, 37, 40, True),
            located('3', '{77..80}' in mutate[0], 2, 37, 40, True)]
    path = args.output / 'reports/mutation-report.json'
    path.parent.mkdir(parents=True)
    path.write_text('{}' if mode == 'static-bad-report' else json.dumps(report))
    sys.exit(0)
if mode == 'no-report':
    sys.exit(0)
report = args.output / 'reports/mutation-report.json'
report.parent.mkdir(parents=True)
report.write_text('{}')
if mode == 'report-then-hang':
    time.sleep(60)
sys.exit(int(mode) if mode in ('0', '1', '2') else 0)
'''


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        legacy_layout(self)

    def test_projection_preserves_bom_original_bytes_and_line_count(self):
        for data in (b"", b"using System;\nreturn false;\n", b"\xef\xbb\xbfusing System;\r\nreturn false;\r\n"):
            with self.subTest(data=data):
                transformed = projection.prefixed(data)
                self.assertEqual(data, projection.original(transformed))
                self.assertEqual(data.count(b"\n"), transformed.count(b"\n"))
        with self.assertRaisesRegex(ValueError, "missing projection pragma"):
            projection.original(b"return false;")

    def test_manifest_count_boundaries_and_invalid_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = AggregateFixture(Path(temp))
            root = fixture.paths["phase"]
            valid = json.loads((root / "projection.json").read_text())
            original = valid["original_sha256"]
            for bound, accepted in ((len(original) - 1, False), (len(original), True), (len(original) + 1, True)):
                with self.subTest(bound=bound), patch.object(projection, "MAX_FILES", bound):
                    if accepted: projection.validate(valid, root / "projection-src", workflow.SHARDS["phase"], original)
                    else:
                        with self.assertRaisesRegex(ValueError, "invalid projection inventory"):
                            projection.validate(valid, root / "projection-src", workflow.SHARDS["phase"], original)
            verifier_count = sum(name.startswith(projection.VERIFIER) and name.endswith(".cs") for name in original)
            for bound, accepted in ((verifier_count - 1, False), (verifier_count, True), (verifier_count + 1, True)):
                with self.subTest(source_bound=bound), patch.object(projection, "MAX_VERIFIER_FILES", bound):
                    if accepted: projection.validate(valid, root / "projection-src", workflow.SHARDS["phase"], original)
                    else:
                        with self.assertRaisesRegex(ValueError, "projection scope/drift"):
                            projection.validate(valid, root / "projection-src", workflow.SHARDS["phase"], original)
            for name, value in (("../escape.cs", "a" * 64), ("/absolute.cs", "a" * 64), ("bad\\path.cs", "a" * 64), ("", "a" * 64), ("bad.cs", ""), ("bad.cs", True)):
                manifest = copy.deepcopy(valid)
                manifest["original_sha256"][name] = value
                with self.subTest(name=name, value=value), self.assertRaisesRegex(ValueError, "invalid projection source/hash"):
                    projection.validate(manifest, root / "projection-src", workflow.SHARDS["phase"], original)
            for field in ("original_sha256", "before_sha256", "after_sha256", "disabled"):
                manifest = copy.deepcopy(valid)
                manifest[field] = {} if field != "disabled" else []
                with self.subTest(empty=field), self.assertRaises(ValueError):
                    projection.validate(manifest, root / "projection-src", workflow.SHARDS["phase"], original)


class DiagnosticCollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.proc = self.root / 'proc'
        self.proc.mkdir()
        self.output = self.root / 'output'
        self.output.mkdir()
        self.addCleanup(patch.stopall)
        patch.object(workflow, 'PROC_ROOT', self.proc).start()

    def rpc(self, name='rpc-synthetic.log', data=RPC_BYTES):
        source = self.output / 'stryker/logs/test-servers'
        source.mkdir(parents=True, exist_ok=True)
        path = source / name
        path.write_bytes(data)
        return path

    def retain(self):
        workflow.diagnostic(workflow.retain_test_server_logs, self.output)
        return json.loads((self.output / 'diagnostics/test-server-logs.json').read_text())

    def fresh_output(self):
        self.output = self.root / ('output-' + str(len(list(self.root.iterdir()))))
        self.output.mkdir()

    def test_rpc_bytes_and_selection_are_retained_without_rewriting_originals(self):
        source = self.rpc()
        self.rpc('other.log', b'not selected')
        folder = source.parent / 'rpc-directory.log'
        folder.mkdir()
        (source.parent / 'rpc-link.log').symlink_to(source)
        os.mkfifo(source.parent / 'rpc-fifo.log')
        index = self.retain()
        self.assertEqual('diagnostic_only', index['purpose'])
        self.assertEqual('available', index['status'])
        self.assertEqual(RPC_BYTES, source.read_bytes())
        self.assertEqual(RPC_BYTES, (self.output / 'test-server-logs/rpc-synthetic.log').read_bytes())
        self.assertEqual([{'source': 'stryker/logs/test-servers/rpc-synthetic.log',
                          'retained': 'test-server-logs/rpc-synthetic.log',
                          'source_bytes': len(RPC_BYTES), 'retained_bytes': len(RPC_BYTES)}], index['files'])
        self.assertEqual({'rpc-directory.log', 'rpc-link.log', 'rpc-fifo.log'}, {v['component'] for v in index['gaps']})
        self.assertFalse((self.output / 'test-server-logs/other.log').exists())

    def test_absent_and_symlink_source_directories_record_gaps(self):
        index = self.retain()
        self.assertEqual('unavailable', index['status'])
        self.assertEqual([], index['files'])
        self.assertTrue(index['gaps'])
        self.fresh_output()
        source = self.output / 'stryker/logs/test-servers'
        source.parent.mkdir(parents=True)
        source.symlink_to(self.root, target_is_directory=True)
        index = self.retain()
        self.assertEqual('unavailable', index['status'])
        self.assertIn('symlink', index['gaps'][0]['reason'])

    def test_rpc_file_bytes_below_at_above_bound_and_growth(self):
        for size in (3, 4, 5):
            with self.subTest(size=size), patch.object(workflow, 'LOG_BYTE_LIMIT', 4):
                self.fresh_output()
                self.rpc(data=b'x' * size)
                index = self.retain()
                self.assertEqual(1 if size <= 4 else 0, len(index['files']))
                self.assertEqual(size > 4, bool(index['gaps']))
        self.fresh_output()
        self.rpc(data=b'xxxxx')
        metadata = namedtuple('Metadata', 'st_mode st_size')(0o100600, 0)
        with patch.object(workflow, 'LOG_BYTE_LIMIT', 4), patch.object(workflow.os, 'fstat', return_value=metadata):
            index = self.retain()
        self.assertEqual([], index['files'])
        self.assertIn('grew beyond', index['gaps'][0]['reason'])

    def test_rpc_total_file_count_and_directory_scan_limits(self):
        for total in (3, 4, 5):
            with self.subTest(total=total), patch.object(workflow, 'LOG_TOTAL_LIMIT', 4):
                self.fresh_output()
                self.rpc('rpc-a.log', b'xx')
                self.rpc('rpc-b.log', b'x' * (total - 2))
                index = self.retain()
                self.assertEqual(2 if total <= 4 else 1, len(index['files']))
                self.assertEqual(total > 4, bool(index['gaps']))
        for count in (1, 2, 3):
            with self.subTest(count=count), patch.object(workflow, 'LOG_FILE_LIMIT', 2):
                self.fresh_output()
                for number in range(count):
                    self.rpc(f'rpc-{number}.log', b'x')
                index = self.retain()
                self.assertEqual(min(count, 2), len(index['files']))
                self.assertEqual(count > 2, bool(index['gaps']))
            with self.subTest(scan=count), patch.object(workflow, 'LOG_SCAN_LIMIT', 2):
                self.fresh_output()
                for number in range(count):
                    self.rpc(f'rpc-{number}.log', b'x')
                index = self.retain()
                self.assertEqual(min(count, 2), index['entries_inspected'])
                self.assertEqual(count >= 2, bool(index['gaps']))

    def test_copy_read_write_and_index_errors_are_diagnostic(self):
        for error in (PermissionError('synthetic denied'), FileNotFoundError('synthetic disappeared')):
            with self.subTest(error=type(error).__name__):
                self.fresh_output()
                self.rpc()
                with patch.object(workflow.os, 'open', side_effect=error):
                    index = self.retain()
                self.assertEqual([], index['files'])
                self.assertIn(str(error), index['gaps'][0]['reason'])
        self.fresh_output()
        self.rpc()
        original = Path.open
        def failing_write(path, *args, **kwargs):
            if path.parent.name == 'test-server-logs':
                raise OSError('synthetic write error')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'open', failing_write):
            index = self.retain()
        self.assertEqual([], index['files'])
        self.assertIn('synthetic write error', index['gaps'][0]['reason'])
        self.fresh_output()
        self.rpc()
        with patch.object(workflow, 'write_json', side_effect=OSError('synthetic index error')), contextlib.redirect_stderr(io.StringIO()) as errors:
            workflow.diagnostic(workflow.retain_test_server_logs, self.output)
        self.assertEqual(1, len(errors.getvalue().splitlines()))
        self.assertIn('synthetic index error', errors.getvalue())

    def pid(self, number=42):
        root = self.proc / str(number)
        root.mkdir(exist_ok=True)
        (root / 'status').write_text('Name:\tsynthetic\nState:\tS (sleeping)\nPPid:\t1\nVmSize:\t200 kB\nVmRSS:\t100 kB\nVmData:\t30 kB\nVmSwap:\t0 kB\nThreads:\t2\nFDSize:\t64\nIgnored:\tsecret\n')
        (root / 'stat').write_text(f'{number} (synthetic (name)) ' + ' '.join(['S'] + ['0'] * 18 + ['12345']))
        (root / 'fd').mkdir(exist_ok=True)
        for fd in ('0', '1'):
            (root / 'fd' / fd).touch()
        (root / 'maps').write_bytes(b'map-a\nmap-b\n')
        return root

    def collect(self):
        Usage = namedtuple('Usage', 'total used free')
        with patch.object(workflow.shutil, 'disk_usage', return_value=Usage(1000, 300, 700)):
            return workflow.collect_resources(self.root, self.output, 'before', 99)

    def test_resource_snapshot_fixed_values_and_no_sensitive_inputs(self):
        self.pid()
        (self.proc / 'meminfo').write_text('MemTotal: 1000 kB\nMemFree: 50 kB\nMemAvailable: 100 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\nSecret: hidden\n')
        value = self.collect()
        self.assertEqual(('diagnostic_only', 'before', 99), (value['purpose'], value['phase'], value['child_pid']))
        self.assertEqual([], value['gaps'])
        [process] = value['processes']
        self.assertEqual(42, process['pid'])
        self.assertEqual({'token': '12345', 'complete': True}, process['start_time'])
        self.assertEqual({'count': 2, 'complete': True}, process['file_descriptors'])
        self.assertEqual({'count': 2, 'complete': True}, process['memory_mappings'])
        self.assertEqual('100 kB', process['status']['fields']['VmRSS'])
        self.assertEqual('1000 kB', value['memory']['fields']['MemTotal'])
        self.assertEqual({'total_bytes': 1000, 'used_bytes': 300, 'free_bytes': 700}, value['disk']['working'])
        for excluded in ('secret', 'hidden', 'map-a', 'map-b', 'cmdline', 'environ'):
            self.assertNotIn(excluded, json.dumps(value))

    def test_missing_malformed_and_inaccessible_components_record_individual_gaps(self):
        root = self.pid()
        (root / 'status').write_text('Name: synthetic\nPPid: wrong\nThreads\n')
        (root / 'stat').write_text('malformed')
        (root / 'maps').unlink()
        value = self.collect()
        [process] = value['processes']
        self.assertEqual(['malformed field: PPid', 'malformed field: Threads'], process['status']['errors'])
        self.assertEqual('unavailable', process['start_time']['status'])
        self.assertEqual('unavailable', process['memory_mappings']['status'])
        self.assertTrue({'42/stat', '42/maps', 'meminfo'} <= {g['component'] for g in value['gaps']})
        with patch.object(workflow, 'resource_fields', side_effect=PermissionError('synthetic permission')):
            value = self.collect()
        self.assertEqual('unavailable', value['processes'][0]['status']['status'])
        with patch.object(workflow, 'PROC_ROOT', self.root / 'absent-proc'):
            value = self.collect()
        self.assertEqual('unavailable', value['proc_status'])
        self.assertEqual([], value['processes'])

    def test_fd_maps_and_read_byte_boundaries_are_explicit(self):
        root = self.pid()
        for count in (1, 2, 3):
            with self.subTest(fd=count), tempfile.TemporaryDirectory() as directory, patch.object(workflow, 'FD_ENTRY_LIMIT', 2):
                path = Path(directory)
                for number in range(count): (path / str(number)).touch()
                self.assertEqual({'count': min(count, 2), 'complete': count < 2}, workflow.descriptor_count(path))
        for length in (3, 4, 5):
            with self.subTest(maps=length), patch.object(workflow, 'MAPS_BYTE_LIMIT', 4):
                (root / 'maps').write_bytes(b'x\n' + b'x' * (length - 2))
                self.assertEqual(length < 4, workflow.mapping_count(root / 'maps')['complete'])
            with self.subTest(read=length):
                (root / 'status').write_bytes(b'x' * length)
                data, complete = workflow.bounded_read(root / 'status', 4)
                self.assertEqual(min(length, 4), len(data))
                self.assertEqual(length <= 4, complete)

    def test_process_and_scan_limits_and_snapshot_write_failures(self):
        for count in (1, 2, 3):
            with self.subTest(count=count):
                self.proc = self.root / f'proc-{count}'
                self.proc.mkdir()
                for number in range(count, 0, -1): self.pid(number)
                with patch.object(workflow, 'PROC_ROOT', self.proc), patch.object(workflow, 'PROC_PID_LIMIT', 2):
                    value = self.collect()
                self.assertEqual(min(count, 2), len(value['processes']))
                self.assertEqual(sorted(p['pid'] for p in value['processes']), [p['pid'] for p in value['processes']])
                self.assertEqual(count >= 2, any(g['reason'] == 'PID limit reached' for g in value['gaps']))
                with patch.object(workflow, 'PROC_ROOT', self.proc), patch.object(workflow, 'PROC_SCAN_LIMIT', 2):
                    value = self.collect()
                self.assertEqual(min(count, 2), value['proc_entries_inspected'])
                self.assertEqual(count >= 2, any(g['reason'] == 'directory scan limit reached' for g in value['gaps']))
        with patch.object(workflow, 'collect_resources', return_value={'purpose': 'diagnostic_only'}), patch.object(workflow, 'write_json', side_effect=OSError('synthetic snapshot write')), contextlib.redirect_stderr(io.StringIO()) as errors:
            workflow.diagnostic(workflow.capture_resources, self.root, self.output, 'before', None)
        self.assertIn('synthetic snapshot write', errors.getvalue())


    def related_pid(self, number, parent, session):
        root = self.pid(number)
        fields = ['S'] + ['0'] * 18 + ['12345']
        fields[1], fields[3] = str(parent), str(session)
        (root / 'stat').write_text(f'{number} (synthetic (name)) ' + ' '.join(fields))
        return root

    def test_crowded_process_sample_prioritizes_roots_descendants_and_orphaned_session(self):
        for number in range(1, 71): self.pid(number)
        self.related_pid(9000, 1, 8000)
        self.related_pid(9100, 9000, 9100)
        self.related_pid(9101, 9100, 9100)
        self.related_pid(9102, 9101, 9100)
        self.related_pid(9103, 1, 9100)
        with patch.object(workflow.os, 'getpid', return_value=9000), patch.object(workflow, 'PROC_PID_LIMIT', 5):
            value = workflow.collect_resources(self.root, self.output, 'after', 9100)
        self.assertEqual([9000, 9100, 9101, 9102, 9103], [p['pid'] for p in value['processes']])
        selection = value['process_selection']
        self.assertEqual('launcher_then_child_then_related_then_other_pids', selection['rule'])
        self.assertEqual('observed_parent_chain_or_child_session', selection['related_by'])
        self.assertEqual([9000, 9100, 9101, 9102, 9103], selection['selected_pids'])
        self.assertEqual(selection['selected_pids'], selection['selected_related_pids'])
        self.assertEqual([], selection['unobserved_seed_pids'])
        self.assertTrue(selection['scan_complete'])
        self.assertTrue(any(g['reason'] == 'PID limit reached' for g in value['gaps']))
        for limit, expected in ((1, [9000]), (2, [9000, 9100]), (3, [9000, 9100, 9101])):
            with self.subTest(limit=limit), patch.object(workflow.os, 'getpid', return_value=9000), patch.object(workflow, 'PROC_PID_LIMIT', limit):
                value = workflow.collect_resources(self.root, self.output, 'after', 9100)
            self.assertEqual(expected, [p['pid'] for p in value['processes']])

    def test_bounded_scan_still_samples_known_roots_beyond_directory_prefix(self):
        self.pid(1)
        self.related_pid(9000, 1, 8000)
        self.related_pid(9100, 9000, 9100)
        actual_scandir = os.scandir
        @contextlib.contextmanager
        def ordered_scandir(path):
            with actual_scandir(path) as entries:
                yield iter(sorted(entries, key=lambda entry: int(entry.name))) if Path(path) == self.proc else entries
        with patch.object(workflow.os, 'getpid', return_value=9000), patch.object(workflow.os, 'scandir', ordered_scandir), patch.object(workflow, 'PROC_SCAN_LIMIT', 1):
            value = workflow.collect_resources(self.root, self.output, 'after', 9100)
        self.assertEqual(1, value['proc_entries_inspected'])
        self.assertEqual([1, 9000, 9100], [p['pid'] for p in value['processes']])
        self.assertEqual([9000, 9100], value['process_selection']['selected_related_pids'])
        self.assertFalse(value['process_selection']['scan_complete'])
        self.assertTrue(any(g['reason'] == 'directory scan limit reached' for g in value['gaps']))

    def test_unobserved_roots_and_empty_proc_do_not_claim_process_exit(self):
        with patch.object(workflow.os, 'getpid', return_value=9000):
            value = self.collect()
        self.assertEqual([], value['processes'])
        self.assertEqual([9000, 99], value['process_selection']['unobserved_seed_pids'])
        self.assertIn('absence does not establish process exit', value['process_selection']['coverage'])
        self.pid(42)
        with patch.object(workflow.os, 'getpid', return_value=9000):
            value = self.collect()
        self.assertEqual([42], value['process_selection']['selected_pids'])
        self.assertEqual([], value['process_selection']['selected_related_pids'])
        self.assertEqual([9000, 99], value['process_selection']['unobserved_seed_pids'])


FAST_OVERRIDES = {"ParchwellVerifierMutationOnly": "true", "APPLICATIONINSIGHTS_STATSBEAT_DISABLED": "true"}
FULL_OVERRIDES = {**FAST_OVERRIDES, "ParchwellVerifierMutationFullSuite": "true"}
SUITE_BASE_COMMIT = "15b09147ed4e7c62ea08620b24c14cd049f07562"


def real_source(shard):
    return (Path(__file__).resolve().parents[3] / "src/Parchwell.Verifier" / workflow.SHARDS[shard]).read_bytes()


def capture_commands(module, shard, **options):
    """Every Stryker invocation `run-shard` would start for the shard, with the generated configuration.

    The checkout, projection and snapshot steps are replaced by stand-ins, so only the command construction runs.
    """
    root = Path(__file__).resolve().parents[3]
    calls = []

    def fake_launch(argv, cwd, log_path, timeout):
        calls.append((list(argv), cwd, json.loads(Path(argv[argv.index("--config-file") + 1]).read_text())))
        return 1, None

    def fake_prepare(repository, staging_root, target, retained):
        path = staging_root / (projection.VERIFIER + target)
        path.parent.mkdir(parents=True)
        path.write_bytes((root / "src/Parchwell.Verifier" / target).read_bytes())
        retained.mkdir()
        return {}

    environment = {"GITHUB_SHA": COMMIT, "GITHUB_REF": "refs/heads/main",
                   "GITHUB_RUN_ID": RUN_ID, "GITHUB_RUN_ATTEMPT": ATTEMPT}
    with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, environment), \
            patch.object(module, "launch", fake_launch), patch.object(module, "identity", lambda _: (COMMIT, TREE, True)), \
            patch.object(module, "snapshot", lambda _: {}), patch.object(projection, "prepare", fake_prepare), \
            patch.object(projection, "finish", lambda _root, _manifest, path: Path(path).write_text("{}")), patch.object(projection, "validate", lambda *args: None):
        output = Path(directory) / "output"
        config_patch = contextlib.nullcontext()
        if module is not workflow:
            # The base runner compares the committed configuration with its own, which lacks later targets.
            base_config = Path(directory) / "base-config.json"
            base_config.write_text(json.dumps(module.BASE_CONFIG))
            config_patch = patch.object(module, "CONFIG_PATH", base_config)
        with contextlib.redirect_stdout(io.StringIO()), config_patch:
            module.run_shard(shard, output, repository=root, **options)
        normalized = []
        for argv, cwd, config in calls:
            text = json.dumps([argv, str(cwd)]).replace(str(output), "OUTPUT")
            normalized.append((re.sub(r"/c5-source-[^/\"]+/", "/c5-source-X/", text), config))
        return normalized


def load_base_runner():
    """The runner as it was at the base commit of issue 602, loaded as a module of its own."""
    import importlib.util
    root = Path(__file__).resolve().parents[3]
    data = subprocess.check_output(
        ["git", "show", f"{SUITE_BASE_COMMIT}:tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py"], cwd=root)
    directory = tempfile.TemporaryDirectory()
    path = Path(directory.name) / "c5_workflow_base.py"
    path.write_bytes(data)
    spec = importlib.util.spec_from_file_location("c5_workflow_base", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["c5_workflow_base"] = module
    spec.loader.exec_module(module)
    return module, directory


class FullSuiteModeTests(unittest.TestCase):
    """Issue 602 PR 2: the `suite` choice of the runner and the aggregate."""

    def test_fast_suite_overrides_are_unchanged(self):
        self.assertEqual(FAST_OVERRIDES, workflow.suite_overrides("fast"))
        self.assertEqual(FAST_OVERRIDES, workflow.OVERRIDES)
        calls = []
        with patch.object(workflow, "run_shard", side_effect=lambda *a, **k: calls.append(k) or 0), \
                patch.object(sys, "argv", ["c5_workflow.py", "run-shard", "--shard", "phase-p1", "--output-dir", "x"]):
            self.assertEqual(0, workflow.main())
        with patch.object(workflow, "run_shard", side_effect=lambda *a, **k: calls.append(k) or 0), \
                patch.object(sys, "argv", ["c5_workflow.py", "run-shard", "--shard", "phase-p1", "--output-dir", "x",
                                           "--suite", "fast"]):
            self.assertEqual(0, workflow.main())
        self.assertEqual([{"suite": "fast"}, {"suite": "fast"}], calls)

    def test_full_suite_overrides(self):
        overrides = workflow.suite_overrides("full")
        self.assertEqual(FULL_OVERRIDES, overrides)
        self.assertEqual(3, len(overrides))
        self.assertEqual(FAST_OVERRIDES, workflow.OVERRIDES)

    def test_unknown_suite_is_rejected(self):
        for suite in ("Full", ""):
            for command in (["run-shard", "--shard", "phase-p1", "--output-dir", "x"],
                            ["aggregate", "--input-dir", "i", "--expected-commit", COMMIT, "--run-id", RUN_ID,
                             "--run-attempt", ATTEMPT, "--output-dir", "o"]):
                with self.subTest(suite=suite, command=command[0]), \
                        patch.object(workflow, "run_shard") as run, patch.object(workflow, "aggregate") as combine, \
                        patch.object(sys, "argv", ["c5_workflow.py", *command, "--suite", suite]), \
                        contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        workflow.main()
                    self.assertNotEqual(0, raised.exception.code)
                    run.assert_not_called()
                    combine.assert_not_called()
        for function, arguments in ((workflow.run_shard, ("phase", Path("unused"))),
                                    (workflow.aggregate, (Path("i"), COMMIT, RUN_ID, ATTEMPT, Path("unused")))):
            with self.subTest(function=function.__name__), self.assertRaises(ValueError):
                function(*arguments, suite="Full")

    def test_fast_shard_command_matches_base(self):
        base, directory = load_base_runner()
        self.addCleanup(directory.cleanup)
        self.addCleanup(sys.modules.pop, "c5_workflow_base", None)
        self.assertEqual(base.OVERRIDES, workflow.suite_overrides("fast"))
        self.assertEqual(list(base.SHARDS.items()),
                         [(s, t) for s, t in workflow.SHARDS.items() if s in base.SHARDS])
        self.assertEqual(NEW_CONSUMER_SHARDS, [s for s in workflow.SHARDS if s not in base.SHARDS])
        self.assertEqual(base.BASE_CONFIG, {'stryker-config': {
            **workflow.BASE_CONFIG['stryker-config'],
            'mutate': [p for p in workflow.BASE_CONFIG['stryker-config']['mutate']
                       if p not in NEW_CONSUMER_MUTATE]}})
        for shard in base.SHARDS:
            with self.subTest(shard=shard):
                source = real_source(shard)
                self.assertEqual(base.shard_config(shard, source), workflow.shard_config(shard, source))
                self.assertEqual(base.shard_static_regions(shard, source), workflow.shard_static_regions(shard, source))
        for target in sorted(set(workflow.SHARDS.values())):
            item = {"mutant_id": "1", "span": [0, 1], "exclusions": [[2, 3]]}
            with self.subTest(target=target):
                self.assertEqual(base.isolated_config(target, item), workflow.isolated_config(target, item))
        with patch.object(subprocess, "Popen", side_effect=RuntimeError("stop")) as popen:
            for module in (base, workflow):
                with self.assertRaises(RuntimeError):
                    module.launch(["dotnet", "stryker"], Path("."), Path(tempfile.mkdtemp()) / "log", 5)
        self.assertEqual(2, popen.call_count)
        self.assertEqual(popen.call_args_list[0].kwargs["env"], popen.call_args_list[1].kwargs["env"])
        for shard in base.SHARDS:
            with self.subTest(command=shard):
                expected = capture_commands(base, shard)
                self.assertTrue(expected)
                self.assertEqual(expected, capture_commands(workflow, shard))
                self.assertEqual(expected, capture_commands(workflow, shard, suite="fast"))

    def test_full_shard_plan_matches_fast(self):
        for shard in workflow.SHARDS:
            with self.subTest(shard=shard):
                fast = capture_commands(workflow, shard, suite="fast")
                self.assertTrue(fast)
                self.assertEqual(fast, capture_commands(workflow, shard, suite="full"))


class FullSuiteAggregationTests(unittest.TestCase):
    def setUp(self):
        legacy_layout(self)
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def fixture(self, name, overrides, shards=None):
        folder = self.directory / name
        folder.mkdir()
        fixture = AggregateFixture(folder)
        for shard in workflow.SHARDS:
            fixture.receipts[shard]["environment_overrides"] = dict(
                overrides if shards is None or shard in shards else FAST_OVERRIDES)
            fixture.save(shard)
        return fixture

    def aggregate(self, fixture, suite):
        result = workflow.aggregate(fixture.input, COMMIT, RUN_ID, ATTEMPT, fixture.output, suite=suite)
        return result, json.loads((fixture.output / "summary.json").read_text())

    def test_aggregate_rejects_mixed_suites(self):
        fast = self.fixture("fast", FAST_OVERRIDES)
        result, summary = self.aggregate(fast, "full")
        self.assertEqual(1, result)
        self.assertIs(summary["measurement_complete"], False)
        full = self.fixture("full", FULL_OVERRIDES)
        result, summary = self.aggregate(full, "fast")
        self.assertEqual(1, result)
        self.assertIs(summary["measurement_complete"], False)
        mixed = self.fixture("mixed", FULL_OVERRIDES, shards={"phase"})
        result, summary = self.aggregate(mixed, "full")
        self.assertEqual(1, result)
        self.assertIs(summary["measurement_complete"], False)

    def test_summary_records_suite(self):
        fast = self.fixture("fast", FAST_OVERRIDES)
        full = self.fixture("full", FULL_OVERRIDES)
        default = self.fixture("default", FAST_OVERRIDES)
        fast_result, fast_summary = self.aggregate(fast, "fast")
        full_result, full_summary = self.aggregate(full, "full")
        self.assertEqual(0, workflow.aggregate(default.input, COMMIT, RUN_ID, ATTEMPT, default.output))
        default_summary = json.loads((default.output / "summary.json").read_text())
        self.assertEqual((0, 0), (fast_result, full_result))
        self.assertEqual(("fast", "full", "fast"),
                         (fast_summary["suite"], full_summary["suite"], default_summary["suite"]))
        self.assertEqual(fast_summary, default_summary)
        self.assertEqual({key: value for key, value in fast_summary.items() if key != "suite"},
                         {key: value for key, value in full_summary.items() if key != "suite"})

    def test_pair_with_mixed_suites_fails(self):
        """A main run of one suite and a companion run of the other cannot aggregate, through the companion route."""
        import c5_campaign
        companion_id, companion_attempt, companion_shard, repository = "67890", "1", "phase", "owner/repo"
        layout = {
            "coordinator": {name: path for name, path in workflow.SHARDS.items() if name != companion_shard},
            "companion": {companion_shard: workflow.SHARDS[companion_shard]},
        }
        runs = {
            role: {"id": int(run_id), "attempt": int(attempt), "path": c5_campaign.PATHS[role],
                   "created_at": "2026-10-25T17:59:00Z"}
            for role, run_id, attempt in (("coordinator", RUN_ID, ATTEMPT),
                                          ("companion", companion_id, companion_attempt))
        }
        manifest = {
            "schema": 1, "repository": repository, "commit": COMMIT, "runs": runs, "incomplete_reasons": [],
            "shards": {name: {"target": path, "run_id": str(runs[role]["id"]), "run_attempt": str(runs[role]["attempt"])}
                       for role, entries in layout.items() for name, path in entries.items()},
        }
        cases = {"both full": (FULL_OVERRIDES, FULL_OVERRIDES, True),
                 "companion fast": (FULL_OVERRIDES, FAST_OVERRIDES, False),
                 "coordinator fast": (FAST_OVERRIDES, FULL_OVERRIDES, False)}
        for label, (main, companion, complete) in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory(dir=self.directory) as temporary:
                directory = Path(temporary)
                fixture = AggregateFixture(directory)
                artifact = fixture.input / f"c5-mutation-{companion_id}-{companion_attempt}-{companion_shard}"
                fixture.paths[companion_shard] = fixture.paths[companion_shard].rename(artifact)
                for shard in workflow.SHARDS:
                    fixture.receipts[shard]["environment_overrides"] = dict(
                        companion if shard == companion_shard else main)
                fixture.receipts[companion_shard].update(run_id=companion_id, run_attempt=companion_attempt)
                for shard in workflow.SHARDS:
                    fixture.save(shard)
                manifest_path = directory / "campaign.json"
                write_json(manifest_path, manifest)
                with (patch.object(c5_campaign, "matrices", return_value=layout),
                      patch.object(workflow, "git", side_effect=[COMMIT.encode(), TREE.encode()]),
                      patch.dict(os.environ, {"GITHUB_REPOSITORY": repository})):
                    result = workflow.aggregate(fixture.input, COMMIT, RUN_ID, ATTEMPT, fixture.output,
                                                manifest_path, suite="full")
                summary = json.loads((fixture.output / "summary.json").read_bytes())
                self.assertEqual(not complete, result == 1)
                self.assertIs(summary["measurement_complete"], complete)
                if not complete:
                    self.assertTrue(any("malformed invocation receipt" in reason or "phase" in reason
                                        for reason in summary["incomplete_reasons"]), summary["incomplete_reasons"])


class RunnerTests(unittest.TestCase):
    def setUp(self):
        legacy_layout(self)
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        test_root = self.root / "tests/Parchwell.Verifier.Tests"
        (test_root / "Mutation").mkdir(parents=True)
        (self.root / "src").mkdir()
        (self.root / "src/input.cs").write_text("unchanged")
        assigned = self.root / "src/Parchwell.Verifier/Judge/PhaseJudge.cs"
        assigned.parent.mkdir(parents=True)
        assigned.write_bytes(b"if (value) return true;")
        (self.root / "src/Parchwell.Verifier/Excluded.cs").write_bytes(b"return false;")
        write_json(test_root / "Mutation/stryker-c5-config.json", workflow.BASE_CONFIG)
        self.child = test_root / "fixture.py"
        self.child.write_text(CHILD)
        subprocess.run(["git", "init", "--quiet", str(self.root)], check=True)
        subprocess.run(["git", "add", "src", "tests"], cwd=self.root, check=True)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid",
                        "commit", "--quiet", "-m", "Synthetic fixture"], cwd=self.root, check=True)
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        self.environment = {"GITHUB_SHA": commit, "GITHUB_REF": "refs/heads/main",
                            "GITHUB_RUN_ID": RUN_ID, "GITHUB_RUN_ATTEMPT": ATTEMPT,
                            "SYNTHETIC_SECRET": "must-not-be-in-receipt",
                            "SYNTHETIC_ROOT": str(self.root)}
        self.patch = patch.dict(os.environ, self.environment)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def invoke(self, mode="0", output=None, shard="phase", **overrides):
        output = output or self.root / ("output-" + mode)
        values = {"repository": self.root, "command_prefix": [sys.executable, str(self.child), mode], "timeout": 5}
        values.update(overrides)
        result = workflow.run_shard(shard, output, **values)
        receipt_path = output / "receipt.json"
        receipt = json.loads(receipt_path.read_text()) if receipt_path.exists() else None
        return result, receipt, output

    def test_launch_overrides_parent_statsbeat_setting_in_child(self):
        log = self.root / "environment.log"
        command = [sys.executable, "-c", 'import os; print(os.environ["APPLICATIONINSIGHTS_STATSBEAT_DISABLED"])']
        with patch.dict(os.environ, {"APPLICATIONINSIGHTS_STATSBEAT_DISABLED": "false"}):
            child_exit, reason = workflow.launch(command, self.root, log, 5)
            self.assertEqual("false", os.environ["APPLICATIONINSIGHTS_STATSBEAT_DISABLED"])
        self.assertEqual(0, child_exit)
        self.assertIsNone(reason)
        self.assertEqual("true", log.read_text().strip())

    def test_full_suite_reaches_the_child_environment(self):
        """The property that selects the full suite is in the Stryker child's environment, and only for `full`."""
        command = [sys.executable, "-c", 'import os; print(os.environ.get("ParchwellVerifierMutationFullSuite", "unset"))']
        for suite, expected in (("fast", "unset"), ("full", "true")):
            with self.subTest(suite=suite), patch.dict(os.environ, {"ParchwellVerifierMutationFullSuite": "inherited"}):
                os.environ.pop("ParchwellVerifierMutationFullSuite")
                log = self.root / f"suite-{suite}.log"
                workflow._ACTIVE_SUITE[0] = suite
                try:
                    child_exit, reason = workflow.launch(command, self.root, log, 5)
                finally:
                    workflow._ACTIVE_SUITE[0] = "fast"
                self.assertEqual((0, None), (child_exit, reason))
                self.assertEqual(expected, log.read_text().strip())

    def test_full_suite_receipt_matches_fast(self):
        fast_result, fast, fast_output = self.invoke("0", output=self.root / "fast", suite="fast")
        full_result, full, full_output = self.invoke("0", output=self.root / "full", suite="full")
        self.assertEqual((0, 0), (fast_result, full_result))

        def comparable(receipt, output):
            text = json.dumps({key: value for key, value in receipt.items() if key in
                               {"shard", "target", "argv", "cwd", "isolated", "isolation_error", "static_regions"}})
            return text.replace(str(output), "OUTPUT")

        cwd_root = re.compile(r"/c5-source-[^/]+/")
        self.assertEqual(cwd_root.sub("/c5-source-X/", comparable(fast, fast_output)),
                         cwd_root.sub("/c5-source-X/", comparable(full, full_output)))
        self.assertEqual((fast_output / "shard-config.json").read_bytes(), (full_output / "shard-config.json").read_bytes())
        self.assertEqual(FAST_OVERRIDES, fast["environment_overrides"])
        self.assertEqual(FULL_OVERRIDES, full["environment_overrides"])

    def test_singleton_configs_preserve_all_other_values(self):
        for shard, (_, _, count) in workflow.PARTS.items():
            if count != 1:
                continue
            target = workflow.SHARDS[shard]
            with self.subTest(shard=shard):
                config = workflow.shard_config(shard, SOURCE)
                self.assertEqual([target], config["stryker-config"]["mutate"])
                config["stryker-config"]["mutate"] = workflow.BASE_CONFIG["stryker-config"]["mutate"]
                self.assertEqual(workflow.BASE_CONFIG, config)
                self.assertEqual({"high": 80, "low": 60, "break": 60}, config["stryker-config"]["thresholds"])
                self.assertEqual("off", config["stryker-config"]["coverage-analysis"])

    def test_natural_child_exits_and_exact_raw_output(self):
        for code in (0, 2, 1):
            with self.subTest(code=code):
                result, receipt, output = self.invoke(str(code))
                self.assertEqual(0 if code in (0, 2) else 1, result)
                self.assertEqual(code, receipt["child_exit_code"])
                self.assertIs(receipt["command_completed"], True)
                self.assertIsNone(receipt["termination_reason"])
                self.assertEqual(b"\xffstdout\n\xfestderr\n", (output / "command.log").read_bytes())
                self.assertEqual({"ParchwellVerifierMutationOnly": "true",
                                  "APPLICATIONINSIGHTS_STATSBEAT_DISABLED": "true"}, receipt["environment_overrides"])
                self.assertEqual(workflow.RECEIPT_FIELDS, set(receipt))
                self.assertNotIn("must-not-be-in-receipt", json.dumps(receipt))
                self.assertNotIn("SYNTHETIC_SECRET", json.dumps(receipt))
        self.assertEqual(["called"] * 3, (self.root / "calls.txt").read_text().splitlines())

    def test_actual_child_uses_projection_and_original_checkout_stays_identical(self):
        before = workflow.snapshot(self.root)
        result, receipt, output = self.invoke("proof")
        self.assertEqual(0, result)
        self.assertEqual(before, workflow.snapshot(self.root))
        self.assertNotEqual(str(self.root / "tests/Parchwell.Verifier.Tests"), receipt["cwd"])
        self.assertFalse(Path(receipt["cwd"]).exists(), "temporary source must be removed")
        manifest = json.loads((output / "projection.json").read_text())
        self.assertEqual("src/Parchwell.Verifier/Judge/PhaseJudge.cs", projection.VERIFIER + manifest["target"])
        self.assertEqual(["src/Parchwell.Verifier/Excluded.cs"], manifest["disabled"])
        self.assertEqual(digest(output / "projection.json"), receipt["projection_manifest_sha256"])

    def test_new_compile_source_fails_candidate(self):
        result, receipt, output = self.invoke("extra-source")
        self.assertEqual(1, result)
        self.assertTrue(receipt["command_completed"])
        self.assertIsNone(json.loads((output / "projection.json").read_text())["after_sha256"])

    def test_existing_directive_is_rejected_without_launch(self):
        (self.root / "src/Parchwell.Verifier/Excluded.cs").write_text("// Stryker restore all\nreturn false;")
        subprocess.run(["git", "add", "src"], cwd=self.root, check=True)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid", "commit", "--quiet", "-m", "Directive fixture"], cwd=self.root, check=True)
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        with patch.dict(os.environ, {"GITHUB_SHA": commit}):
            result, _, _ = self.invoke()
        self.assertEqual(1, result)
        self.assertFalse((self.root / "calls.txt").exists())

    def test_export_byte_bound_below_at_and_above(self):
        names = subprocess.check_output(["git", "ls-files", "-z"], cwd=self.root).decode().split("\0")
        size = sum((self.root / name).stat().st_size for name in names if name)
        for adjustment, expected in ((-1, 1), (0, 0), (1, 0)):
            with self.subTest(adjustment=adjustment), patch.object(projection, "MAX_BYTES", size + adjustment):
                result, _, _ = self.invoke(output=self.root / ("byte-bound-" + str(adjustment)))
                self.assertEqual(expected, result)

    def test_export_inventory_bounds_below_at_and_above(self):
        names = subprocess.check_output(["git", "ls-files", "-z"], cwd=self.root).decode().split("\0")
        count = len([name for name in names if name])
        for setting, cap in (("MAX_FILES", count), ("MAX_VERIFIER_FILES", 2)):
            for adjustment, expected in ((-1, 1), (0, 0), (1, 0)):
                with self.subTest(setting=setting, adjustment=adjustment), patch.object(projection, setting, cap + adjustment):
                    result, _, _ = self.invoke(output=self.root / (setting + str(adjustment)))
                    self.assertEqual(expected, result)

    def test_real_tracked_verifier_inventory_fits_projection_capacity(self):
        repository = Path(workflow.__file__).resolve().parents[3]
        names = subprocess.check_output(["git", "-C", str(repository), "ls-files", "-z"]).decode().split("\0")
        sources = projection.source_names(names)
        self.assertIn(projection.VERIFIER + workflow.SHARDS["phase"], sources)
        self.assertGreater(len(sources), 0)
        self.assertLessEqual(len(sources), projection.MAX_VERIFIER_FILES)

    def test_verifier_projection_capacity_below_at_and_above_in_prepare_and_validate(self):
        # Exercise the actual configured capacity, rather than shrinking it around
        # the two-source fixture and missing growth in the production inventory.
        self.assertEqual(256, projection.MAX_VERIFIER_FILES)
        for count in (255, 256, 257):
            with self.subTest(source_count=count):
                for index in range(count - 2):
                    (self.root / projection.VERIFIER / f"Capacity{index:03}.cs").write_text("return false;\n")
                subprocess.run(["git", "add", "src"], cwd=self.root, check=True)
                subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Synthetic", "-c",
                                "user.email=synthetic@example.invalid", "commit", "--quiet", "-m", "Synthetic capacity fixture"],
                               cwd=self.root, check=True)
                stage = self.root / f"capacity-stage-{count}"
                retained = self.root / f"capacity-retained-{count}"
                self.addCleanup(shutil.rmtree, stage, True)
                self.addCleanup(shutil.rmtree, retained, True)
                if count > projection.MAX_VERIFIER_FILES:
                    with self.assertRaisesRegex(ValueError, "source_count=257, limit=256, target_present=True"):
                        projection.prepare(self.root, stage, workflow.SHARDS["phase"], retained)
                with patch.object(projection, "MAX_VERIFIER_FILES", max(count, projection.MAX_VERIFIER_FILES)):
                    manifest = projection.prepare(self.root, stage, workflow.SHARDS["phase"], retained)
                output = self.root / f"capacity-{count}.json"
                projection.finish(stage, manifest, output)
                if count > projection.MAX_VERIFIER_FILES:
                    with self.assertRaisesRegex(ValueError, "projection scope/drift"):
                        projection.validate(manifest, retained, workflow.SHARDS["phase"], manifest["original_sha256"])
                    continue
                self.assertEqual(manifest["original_sha256"][projection.VERIFIER + workflow.SHARDS["phase"]],
                                 projection.validate(manifest, retained, workflow.SHARDS["phase"], manifest["original_sha256"]))
                with patch.object(projection, "MAX_VERIFIER_FILES", count - 1):
                    with self.assertRaisesRegex(ValueError, "projection scope/drift"):
                        projection.validate(manifest, retained, workflow.SHARDS["phase"], manifest["original_sha256"])

    def test_tracked_directory_symlinks_are_preserved(self):
        folder = self.root / ".claude/skills"
        folder.mkdir(parents=True)
        (folder / "test-link").symlink_to("../../tests", target_is_directory=True)
        subprocess.run(["git", "add", ".claude"], cwd=self.root, check=True)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid", "commit", "--quiet", "-m", "Symlink fixture"], cwd=self.root, check=True)
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        with patch.dict(os.environ, {"GITHUB_SHA": commit}):
            result, _, output = self.invoke()
        self.assertEqual(0, result)
        manifest = json.loads((output / "projection.json").read_text())
        self.assertEqual(projection.digest(b"../../tests"), manifest["original_sha256"][".claude/skills/test-link"])

    def test_verifier_source_symlink_is_rejected_without_launch(self):
        path = self.root / "src/Parchwell.Verifier/Judge/PhaseJudge.cs"
        path.unlink()
        path.symlink_to("../Excluded.cs")
        subprocess.run(["git", "add", "src"], cwd=self.root, check=True)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid", "commit", "--quiet", "-m", "Source symlink fixture"], cwd=self.root, check=True)
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        with patch.dict(os.environ, {"GITHUB_SHA": commit}):
            result, _, _ = self.invoke()
        self.assertEqual(1, result)
        self.assertFalse((self.root / "calls.txt").exists())

    def test_failed_shard_prints_bounded_reason_and_annotation(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            result, receipt, _ = self.invoke("initial-fail")
        text = buffer.getvalue()
        self.assertEqual(1, result)
        self.assertIn("C5 shard phase failed: Stryker exit code 1 (expected 0 or 2)", text)
        self.assertIn("Initial testrun has more than 50% failing tests.", text)
        self.assertIn("Parchwell.Verifier.Tests.Host.SyntheticTests.GivenFailure_ThenNamed", text)
        self.assertIn("error CS0234", text)
        self.assertNotIn("\x1b[", text)
        self.assertNotIn("must-not-be-in-receipt", text)
        self.assertLessEqual(len(text.encode()), workflow.FAILURE_BYTE_LIMIT + 1024)
        self.assertLessEqual(max(len(line) for line in text.splitlines()), workflow.FAILURE_LINE_CHARS + 100)
        self.assertEqual(1, text.count("::error title=C5 shard phase failed::"))
        annotation = next(line for line in text.splitlines() if line.startswith("::error"))
        self.assertIn("Stryker exit code 1", annotation)

    def test_passing_shard_prints_no_failure_report(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.invoke("0", shard="phase")
        self.assertNotIn("::error", buffer.getvalue())

    def test_failed_launch_has_explicit_receipt(self):
        result, receipt, _ = self.invoke(command_prefix=[str(self.root / "missing")])
        self.assertEqual(1, result)
        self.assertIs(receipt["command_completed"], False)
        self.assertTrue(receipt["termination_reason"])
        self.assertFalse((self.root / "calls.txt").exists())

    def test_timeout_kills_descendant_and_retains_output(self):
        result, receipt, output = self.invoke("timeout", timeout=0.5)
        self.assertEqual(1, result)
        self.assertEqual("time_cap_exceeded", receipt["termination_reason"])
        self.assertIs(receipt["command_completed"], False)
        self.assertEqual(b"\xffstdout\n\xfestderr\n", (output / "command.log").read_bytes())
        pid = int((self.root / "descendant.pid").read_text())
        state = Path(f"/proc/{pid}/stat")
        time.sleep(0.05)
        try:
            child_state = state.read_text().split()[2]
        except FileNotFoundError:
            child_state = "exited"
        self.assertIn(child_state, ("Z", "exited"), "fixture descendant remains alive")
        self.assertEqual(["called"], (self.root / "calls.txt").read_text().splitlines())

    def test_source_and_config_changes_fail_candidate(self):
        for mode in ("config", "source"):
            with self.subTest(mode=mode):
                result, receipt, _ = self.invoke(mode)
                self.assertEqual(1, result)
                self.assertIs(receipt["command_completed"], True)
                if mode == "config":
                    self.assertNotEqual(receipt["config_sha256_before"], receipt["config_sha256_after"])
                else:
                    self.assertEqual(receipt["source_sha256_before"], receipt["source_sha256_after"])
                    manifest = json.loads((self.root / ("output-" + mode) / "projection.json").read_text())
                    self.assertNotEqual(manifest["before_sha256"], manifest["after_sha256"])

    def test_unknown_shard_and_existing_output_launch_nothing(self):
        with patch.object(subprocess, "Popen") as launch:
            self.assertEqual(1, workflow.run_shard("unknown", self.root / "unknown", repository=self.root))
            launch.assert_not_called()
        existing = self.root / "existing"
        existing.mkdir()
        (existing / "sentinel").write_text("preserve")
        self.assertEqual(1, workflow.run_shard("phase", existing, repository=self.root))
        self.assertFalse((self.root / "calls.txt").exists())
        self.assertEqual("preserve", (existing / "sentinel").read_text())

    def test_wrong_ref_or_sha_is_rejected_before_child(self):
        for key, value in (("GITHUB_SHA", "other"), ("GITHUB_REF", "refs/heads/other")):
            with self.subTest(key=key), patch.dict(os.environ, {key: value}):
                result, _, _ = self.invoke(output=self.root / key)
                self.assertEqual(1, result)
        self.assertFalse((self.root / "calls.txt").exists())

    def test_dirty_tracked_checkout_is_rejected_before_child(self):
        (self.root / "src/input.cs").write_text("dirty")
        result, _, _ = self.invoke()
        self.assertEqual(1, result)
        self.assertFalse((self.root / "calls.txt").exists())

    def commit_configuration(self, data):
        self.commit_target(CONFIGURATION, data)

    def commit_target(self, target, data):
        path = self.root / "src/Parchwell.Verifier" / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        subprocess.run(["git", "add", "src"], cwd=self.root, check=True)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid", "commit", "--quiet", "-m", "Configuration fixture"], cwd=self.root, check=True)
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        os.environ["GITHUB_SHA"] = commit

    def local_check(self, name, target=CONFIGURATION, span="26..52", timeout=5, mode="0"):
        output = self.root / name
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            result = workflow.local_check(target, span, output, timeout=timeout, repository=self.root,
                                          command_prefix=[sys.executable, str(self.child), mode])
        return result, output, printed.getvalue()

    def test_span_shard_config_is_computed_from_projected_target(self):
        self.commit_configuration(SOURCE)
        result, receipt, output = self.invoke(shard="single-action-configuration-p2")
        self.assertEqual(0, result)
        self.assertEqual([CONFIGURATION + "{26..52}"],
                         json.loads((output / "shard-config.json").read_text())["stryker-config"]["mutate"])

    def test_span_selection_failure_launches_nothing(self):
        self.commit_configuration(b"if (value) return true;")
        result, receipt, _ = self.invoke(shard="single-action-configuration-p2")
        self.assertEqual(1, result)
        self.assertIsNone(receipt)
        self.assertFalse((self.root / "calls.txt").exists())

    def test_single_primary_split_launches_nothing_even_if_layout_construction_is_bypassed(self):
        with patch.object(workflow, "PRIMARY_CUTS", {"phase": ()}), \
                patch.dict(workflow.PARTS, {"phase": ("phase", 2, 2)}), \
                patch.object(workflow, "launch") as launch:
            result, receipt, _ = self.invoke(shard="phase")
        self.assertEqual(1, result)
        self.assertIsNone(receipt)
        launch.assert_not_called()
        self.assertFalse((self.root / "calls.txt").exists())

    def test_local_check_runs_one_member_span_and_marks_it_diagnostic(self):
        self.commit_configuration(SOURCE)
        result, output, printed = self.local_check("local")
        self.assertEqual(0, result)
        self.assertIn(workflow.LOCAL_PURPOSE, printed)
        self.assertEqual([CONFIGURATION + "{26..52}"],
                         json.loads((output / "local-config.json").read_text())["stryker-config"]["mutate"])
        receipt = json.loads((output / "local-receipt.json").read_text())
        self.assertEqual("Local C5 check: diagnostic only, never acceptance evidence.", receipt["purpose"])
        self.assertEqual([26, 52], receipt["span"])
        self.assertIsNone(receipt["termination_reason"])
        self.assertEqual(0, receipt["child_exit_code"])
        self.assertFalse((output / "receipt.json").exists())

    def test_local_check_rejects_invalid_input_without_launch(self):
        self.commit_configuration(SOURCE)
        boundary = "span must start and end at member boundaries"
        order = "span must satisfy START < END <= 2147483647"
        timeout = "timeout must be above 0 and at most 16200 seconds"
        # (arguments, expected message, whether the output directory is created before the check)
        cases = {
            "off-boundary-start": ({"span": "27..52"}, boundary, True),
            "off-boundary-end": ({"span": "0..53"}, boundary, True),
            "reversed": ({"span": "52..26"}, order, False),
            "empty": ({"span": "26..26"}, order, False),
            "end-too-large": ({"span": "0..2147483648"}, order, False),
            "not-numbers": ({"span": "a..b"}, "span must be START..END", False),
            "empty-span": ({"span": ""}, "span must be START..END", False),
            "trailing-text": ({"span": "26..52x"}, "span must be START..END", False),
            "timeout-zero": ({"timeout": 0}, timeout, False),
            "timeout-over": ({"timeout": 16200.5}, timeout, False),
            "timeout-bool": ({"timeout": True}, timeout, False),
            "unknown-target": ({"target": "Judge/Other.cs"}, "unknown C5 target", False),
        }
        for name, (arguments, message, created) in cases.items():
            with self.subTest(name=name):
                result, output, printed = self.local_check(name, **arguments)
                self.assertEqual(1, result)
                self.assertIn(message, printed)
                self.assertEqual(created, output.exists())
        with self.subTest(name="existing-output"):
            (self.root / "existing-output").mkdir()
            result, _, printed = self.local_check("existing-output")
            self.assertEqual(1, result)
            self.assertIn("output directory already exists", printed)
        with self.subTest(name="dirty"):
            (self.root / "src/input.cs").write_text("dirty")
            result, output, printed = self.local_check("dirty")
            self.assertEqual(1, result)
            self.assertIn("local check requires a clean tracked checkout", printed)
            self.assertFalse(output.exists())
        self.assertFalse((self.root / "calls.txt").exists())

    def test_local_check_result_needs_completed_child_and_report(self):
        self.commit_configuration(SOURCE)
        # (child mode, timeout, expected result, child exit, termination reason, report expected)
        cases = (("2", 5, 0, 2, None, True), ("1", 5, 1, 1, None, True),
                 ("report-then-hang", 0.5, 1, -9, "time_cap_exceeded", True), ("no-report", 5, 1, 0, None, False))
        for mode, limit, expected, child_exit, reason, report in cases:
            with self.subTest(mode=mode):
                result, output, _ = self.local_check("result-" + mode, timeout=limit, mode=mode)
                self.assertEqual(expected, result)
                receipt = json.loads((output / "local-receipt.json").read_text())
                self.assertEqual(child_exit, receipt["child_exit_code"])
                self.assertEqual(reason, receipt["termination_reason"])
                self.assertEqual(report, receipt["report_sha256"] is not None)
                self.assertFalse((output / "receipt.json").exists())
        launch = workflow.launch

        def interrupted_after_clean_exit(*arguments):
            child_exit, _ = launch(*arguments)
            return child_exit, "interrupted"

        with self.subTest(mode="interrupted"), patch.object(workflow, "launch", interrupted_after_clean_exit):
            result, output, _ = self.local_check("result-interrupted")
            self.assertEqual(1, result)
            receipt = json.loads((output / "local-receipt.json").read_text())
            self.assertEqual((0, "interrupted"), (receipt["child_exit_code"], receipt["termination_reason"]))
            self.assertIsNotNone(receipt["report_sha256"])

    def test_local_check_accepts_whole_file_and_timeout_limit(self):
        self.commit_configuration(SOURCE)
        self.assertEqual(0, self.local_check("whole-file", span="0..2147483647", timeout=5)[0])
        self.assertEqual(0, self.local_check("timeout-limit", span="0..26", timeout=16200)[0])

    def test_static_region_mutants_run_in_their_own_invocations(self):
        self.commit_target("Judge/PhaseJudge.cs", STATIC_PHASE)
        result, receipt, output = self.invoke("static")
        self.assertEqual(0, result)
        self.assertEqual([[0, 41]], receipt["static_regions"])
        self.assertIsNone(receipt["isolation_error"])
        self.assertEqual(["Judge/PhaseJudge.cs", "!Judge/PhaseJudge.cs{0..41}"],
                         json.loads((output / "shard-config.json").read_text())["stryker-config"]["mutate"])
        [entry] = receipt["isolated"]
        self.assertEqual(workflow.ISOLATED_FIELDS, set(entry))
        self.assertEqual(("2", [36, 39], [], 0, None, True),
                         (entry["mutant_id"], entry["span"], entry["exclusions"], entry["child_exit_code"],
                          entry["termination_reason"], entry["command_completed"]))
        folder = output / "isolated/2"
        self.assertEqual(["Judge/PhaseJudge.cs{36..39}"],
                         json.loads((folder / "config.json").read_text())["stryker-config"]["mutate"])
        self.assertEqual(digest(folder / "stryker/reports/mutation-report.json"), entry["report_sha256"])
        self.assertEqual("synthetic log", (output / "stryker/logs/isolated-2/log.txt").read_text())
        self.assertFalse((folder / "stryker/logs").exists())
        self.assertEqual(["called"] * 2, (self.root / "calls.txt").read_text().splitlines())
        rows = workflow.report_records(json.loads((output / workflow.REPORT_PATH).read_text()), "Judge/PhaseJudge.cs")
        [item] = workflow.isolation_plan(rows, STATIC_PHASE, [(0, 41)])
        merged = workflow.isolated_rows(output, "Judge/PhaseJudge.cs", projection.digest(STATIC_PHASE), item, entry, rows)
        self.assertEqual([("1", "Killed"), ("2", "Killed")], [(value["id"], value["status"]) for value in merged])

    def test_static_isolation_failures_fail_the_shard(self):
        self.commit_target("Judge/PhaseJudge.cs", STATIC_PHASE)
        cases = (("static-main-fails", "main invocation did not complete", 0, 1),
                 ("static-isolated-fails", "isolated invocation of mutant 2 failed", 1, 2),
                 ("static-bad-report", "isolation selection failed: unsupported report schema", 0, 1))
        for mode, message, entries, calls in cases:
            with self.subTest(mode=mode):
                (self.root / "calls.txt").unlink(missing_ok=True)
                result, receipt, _ = self.invoke(mode)
                self.assertEqual(1, result)
                self.assertEqual(message, receipt["isolation_error"])
                self.assertEqual(entries, len(receipt["isolated"]))
                self.assertEqual(["called"] * calls, (self.root / "calls.txt").read_text().splitlines())
        launch = workflow.launch

        def slow(*arguments):
            outcome = launch(*arguments)
            time.sleep(1.2)
            return outcome

        def broken(*arguments):
            raise OSError("disk full")

        with self.subTest(mode="isolation-oserror"), patch.object(workflow, "run_isolated", broken):
            result, receipt, _ = self.invoke("static", output=self.root / "oserror")
            self.assertEqual(1, result)
            self.assertEqual("isolation failed: disk full", receipt["isolation_error"])
            self.assertEqual([], receipt["isolated"])

        with self.subTest(mode="deadline"), patch.object(workflow, "launch", slow):
            result, receipt, _ = self.invoke("static", output=self.root / "deadline", timeout=1)
            self.assertEqual(1, result)
            self.assertEqual("shard time limit reached before mutant 2", receipt["isolation_error"])
            self.assertEqual([], receipt["isolated"])

    def test_rpc_failure_evidence_stays_adjacent_and_failure_is_not_replaced(self):
        self.commit_target('Judge/PhaseJudge.cs', STATIC_PHASE)
        result, receipt, output = self.invoke('static-isolated-fails')
        self.assertEqual(1, result)
        self.assertEqual('isolated invocation of mutant 2 failed', receipt['isolation_error'])
        [entry] = receipt['isolated']
        self.assertEqual(1, entry['child_exit_code'])
        self.assertIsNone(entry['report_sha256'])
        self.assertEqual(workflow.ISOLATED_FIELDS, set(entry))
        self.assertEqual(workflow.RECEIPT_FIELDS, set(receipt))
        self.assertEqual(['called', 'called'], (self.root / 'calls.txt').read_text().splitlines())
        self.assertEqual(RPC_BYTES, (output / 'isolated/2/test-server-logs/rpc-synthetic.log').read_bytes())
        self.assertEqual(RPC_BYTES, (output / 'stryker/logs/isolated-2/test-servers/rpc-synthetic.log').read_bytes())
        self.assertEqual(b'\xffstdout\n\xfestderr\n', (output / 'isolated/2/command.log').read_bytes())
        self.assertEqual(digest(output / 'isolated/2/command.log'), entry['command_log_sha256'])

    def test_adjacent_copy_survives_move_failure_and_copy_failure_preserves_result(self):
        self.commit_target('Judge/PhaseJudge.cs', STATIC_PHASE)
        with patch.object(workflow.shutil, 'move', side_effect=OSError('synthetic move failure')):
            result, receipt, output = self.invoke('static', output=self.root / 'move-failure')
        self.assertEqual(0, result)
        self.assertIsNone(receipt['isolation_error'])
        self.assertEqual(RPC_BYTES, (output / 'isolated/2/test-server-logs/rpc-synthetic.log').read_bytes())
        self.assertEqual(RPC_BYTES, (output / 'isolated/2/stryker/logs/test-servers/rpc-synthetic.log').read_bytes())
        with patch.object(workflow, 'retain_test_server_logs', side_effect=OSError('synthetic collector failure')), contextlib.redirect_stderr(io.StringIO()):
            result, receipt, output = self.invoke('static', output=self.root / 'copy-failure')
        self.assertEqual(0, result)
        self.assertIsNone(receipt['isolation_error'])
        self.assertEqual(workflow.ISOLATED_FIELDS, set(receipt['isolated'][0]))
        self.assertEqual(digest(output / 'isolated/2/command.log'), receipt['isolated'][0]['command_log_sha256'])
        with patch.object(workflow, 'LOG_BYTE_LIMIT', 1):
            result, receipt, output = self.invoke('static', output=self.root / 'copy-cap')
        self.assertEqual(0, result)
        index = json.loads((output / 'isolated/2/diagnostics/test-server-logs.json').read_text())
        self.assertEqual([], index['files'])
        self.assertTrue(index['gaps'])

    def test_successful_static_invocations_have_adjacent_rpc_and_resource_snapshots(self):
        self.commit_target('Judge/PhaseJudge.cs', STATIC_PHASE)
        result, receipt, output = self.invoke('static')
        self.assertEqual(0, result)
        self.assertEqual(RPC_BYTES, (output / 'isolated/2/test-server-logs/rpc-synthetic.log').read_bytes())
        self.assertEqual(digest(output / 'command.log'), receipt['command_log_sha256'])
        for folder in (output, output / 'isolated/2'):
            for phase in ('before', 'after'):
                value = json.loads((folder / f'diagnostics/{phase}.json').read_text())
                self.assertEqual(phase, value['phase'])
                self.assertEqual('diagnostic_only', value['purpose'])
                self.assertEqual(phase == 'before', value['child_pid'] is None)

    def test_two_isolated_invocations_keep_snapshot_launch_snapshot_order(self):
        self.commit_target('Judge/PhaseJudge.cs', STATIC_PHASE_TWO)
        events = []
        capture = workflow.capture_resources
        popen = subprocess.Popen
        def recording_capture(cwd, directory, phase, child_pid):
            if directory.parent.name == 'isolated': events.append((directory.name, phase))
            return capture(cwd, directory, phase, child_pid)
        def recording_popen(argv, *args, **kwargs):
            if '--config-file' in argv:
                config = Path(argv[argv.index('--config-file') + 1])
                if config.parent.parent.name == 'isolated': events.append((config.parent.name, 'launch'))
            return popen(argv, *args, **kwargs)
        with patch.object(workflow, 'capture_resources', recording_capture), patch.object(subprocess, 'Popen', recording_popen):
            result, receipt, output = self.invoke('static-two')
        self.assertEqual(0, result)
        self.assertEqual(['2', '3'], [entry['mutant_id'] for entry in receipt['isolated']])
        self.assertEqual([('2', 'before'), ('2', 'launch'), ('2', 'after'),
                          ('3', 'before'), ('3', 'launch'), ('3', 'after')], events)
        self.assertEqual(['called'] * 3, (self.root / 'calls.txt').read_text().splitlines())
        for identifier in ('2', '3'):
            self.assertEqual(RPC_BYTES, (output / f'isolated/{identifier}/test-server-logs/rpc-synthetic.log').read_bytes())

    def test_snapshot_errors_preserve_child_exits_failed_launch_and_timeout_cleanup(self):
        with patch.object(workflow, 'collect_resources', side_effect=OSError('synthetic collection failure')), contextlib.redirect_stderr(io.StringIO()):
            for code in (0, 2, 1):
                result, receipt, output = self.invoke(str(code))
                self.assertEqual(0 if code in (0, 2) else 1, result)
                self.assertEqual(code, receipt['child_exit_code'])
                self.assertIsNone(receipt['termination_reason'])
                self.assertEqual(b'\xffstdout\n\xfestderr\n', (output / 'command.log').read_bytes())
                self.assertEqual(digest(output / 'command.log'), receipt['command_log_sha256'])
            result, receipt, _ = self.invoke(output=self.root / 'missing-collector', command_prefix=[str(self.root / 'missing')])
            self.assertEqual(1, result)
            self.assertEqual('launch_failed', receipt['termination_reason'])
            self.assertIs(receipt['command_completed'], False)
            result, receipt, output = self.invoke('timeout', timeout=0.5)
        self.assertEqual(1, result)
        self.assertEqual('time_cap_exceeded', receipt['termination_reason'])
        self.assertIs(receipt['command_completed'], False)
        self.assertEqual(b'\xffstdout\n\xfestderr\n', (output / 'command.log').read_bytes())
        pid = int((self.root / 'descendant.pid').read_text())
        try:
            child_state = Path(f'/proc/{pid}/stat').read_text().split()[2]
        except FileNotFoundError:
            child_state = 'exited'
        self.assertIn(child_state, ('Z', 'exited'))
        self.assertEqual(['called'] * 4, (self.root / 'calls.txt').read_text().splitlines())

    def test_member_boundaries_command_prints_offsets_and_lines(self):
        self.commit_configuration(SOURCE)
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(0, workflow.print_member_boundaries(CONFIGURATION, self.root))
        self.assertEqual("26 4\n52 7\n78 10\n104 13\n130 16\n156 19\n182 22\n", printed.getvalue())
        # Excluded.cs exists in the synthetic repository, so only the target check can reject it.
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(1, workflow.print_member_boundaries("Excluded.cs", self.root))
        self.assertIn("unknown C5 target", printed.getvalue())



def reference_select(patterns, target, node):
    """Pinned FilePattern semantics: contain a whole node; reduce spans only within a pattern."""
    def matches(pattern):
        path = pattern.split("{", 1)[0]
        if path != target:
            return False
        ranges = [(int(low), int(high)) for low, high in re.findall(r"\{(\d+)\.\.(\d+)\}", pattern)]
        if not ranges:
            return True
        reduced = []
        for low, high in sorted(ranges):
            if reduced and low <= reduced[-1][1]:
                reduced[-1] = (reduced[-1][0], max(high, reduced[-1][1]))
            else:
                reduced.append((low, high))
        return any(low <= node[0] and node[1] <= high for low, high in reduced)

    return (any(matches(pattern) for pattern in patterns if not pattern.startswith("!"))
            and not any(matches(pattern[1:]) for pattern in patterns if pattern.startswith("!")))


def reference_reporter(patterns, target):
    """Independently union matching strings, subtract exclusions, and retain nonempty spans."""
    included, excluded = [], []
    for pattern in patterns:
        negative = pattern.startswith("!")
        expression = pattern[1:] if negative else pattern
        if expression.split("{", 1)[0] != target:
            continue
        intervals = [(int(low), int(high)) for low, high in re.findall(r"\{(\d+)\.\.(\d+)\}", expression)]
        (excluded if negative else included).extend(intervals or [(0, SPAN_END)])

    def union(intervals):
        result = []
        for low, high in sorted(intervals):
            if result and low <= result[-1][1]:
                result[-1] = (result[-1][0], max(high, result[-1][1]))
            else:
                result.append((low, high))
        return result

    remaining = union(included)
    for low, high in union(excluded):
        pieces = []
        for start, end in remaining:
            if high <= start or end <= low:
                pieces.append((start, end))
            else:
                if start < low:
                    pieces.append((start, low))
                if high < end:
                    pieces.append((high, end))
        remaining = pieces
    return bool(remaining), remaining


def consumer_phase_aggregate(directory, owner, source, rows, subset_hash, fault=None):
    key = "consumer-phase-evidence"
    target = workflow.TARGETS[key][0]
    left, right = owner + "-a", owner + "-b"
    # The owner's physical cohorts in declaration order; the `missing` fault removes the last one, every other fault the second.
    names = [shard for shard, (logical, _) in workflow.COHORTS.items() if logical == owner]
    last = names[-1]
    cohorts = {shard: workflow.COHORTS[shard] for shard in names}
    first_refs, second_refs = cohorts[left][1], cohorts[right][1]
    # Supply internally consistent receipts for a faulty assignment so only the sibling union detects it.
    if fault == "duplicate":
        cohorts[right] = (owner, (*second_refs, first_refs[-1]))
    elif fault == "omitted":
        cohorts[right] = (owner, second_refs[:-1])
    if fault == "source":
        source += b" "
    with contextlib.ExitStack() as stack:
        for name, value in (("TARGETS", {key: workflow.TARGETS[key]}), ("COHORTS", cohorts),
                            ("PARTS", {s: workflow.PARTS[s] for s in cohorts}),
                            ("SHARDS", {s: target for s in cohorts})):
            stack.enter_context(patch.object(workflow, name, value))
        # Keep the real source, identities and bootstrap declarations. Only the native inventory is reduced.
        stack.enter_context(patch.dict(workflow.cohort_definition(owner), inventory_sha256=subset_hash))
        fixture = AggregateFixture(directory, populations=[[]], sources={target: source})
        plan = workflow.isolation_plan(rows, source, workflow.shard_static_regions(left, source))
        by_id = {item["mutant_id"]: item for item in plan}
        for shard, (_, refs) in cohorts.items():
            folder = fixture.paths[shard]
            if fault == "missing" and shard == last:
                shutil.rmtree(folder)
                continue
            native = copy.deepcopy(rows)
            if fault == "identity" and shard == right:
                native[0]["replacement"] = "substituted"
            for index, ref in enumerate((refs[0], *sorted(refs[1:], key=int))):
                actual = str(20000 + int(ref))
                executed = {actual}
                if fault == "foreign" and shard == right and index == 1:
                    executed.add(str(20000 + int(first_refs[0])))
                isolated = [dict(row, status="Killed", statusReason=None) if row["id"] in executed else row
                            for row in native]
                fixture.isolate(shard, by_id[actual], isolated)
                entry = fixture.receipts[shard]["isolated"][-1]
                token = actual
                if index == 0:
                    token = "bootstrap-" + ref
                    (folder / "isolated" / actual).rename(folder / "isolated" / token)
                    entry["directory_id"] = token
                    fixture.target_rows(shard)[:] = isolated
                    shutil.copyfile(folder / "isolated" / token / "command.log", folder / "command.log")
                invocation = f"/runner/.artifacts/c5-mutation/{shard}/isolated/{token}"
                entry["argv"] = ["dotnet", "stryker", "--config-file", invocation + "/config.json",
                                 "--output", invocation + "/stryker", "--log-to-file", "--verbosity", "debug"]
            bootstrap = fixture.receipts[shard]["isolated"][0]
            fixture.receipts[shard].update(argv=bootstrap["argv"], child_exit_code=bootstrap["child_exit_code"])
            fixture.save(shard)
        return fixture.invoke()


class ProductionLayoutTests(unittest.TestCase):
    def test_consumer_phase_cohorts_cover_their_logical_isolation_plans(self):
        root = Path(__file__).resolve().parents[3]
        source = (root / "src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs").read_bytes()
        source_hash = "40fc98fe27b0ed8487feff809a1779712e65f6c31a25e5a13161546b65a02019"
        inventory_hash = "a07b52bdb1748b3e05ec9367021212ce4bd27a67a2098588f90aea99b3fb556b"
        self.assertEqual(source_hash, hashlib.sha256(source).hexdigest())
        for owner, bounds, spans, subset_hash in (
                ("consumer-phase-evidence-p1", (7991, 7997, 8002, 8007), ((1511, 1542), (1717, 1750), (1902, 1934)),
                 "a53e0975d4970122d7e7061d1280b6a09468d53d700ed30691f9e4c824061beb"),
                ("consumer-phase-evidence-p2", (8007, 8012, 8017, 8022), ((2137, 2145), (2199, 2207), (2277, 2295)),
                 "2ae0e7d98cf7c07b4767603b5b64e9590960717a9e41a2d5354aa9c10ee236f3")):
            definition = workflow.cohort_definition(owner)
            self.assertEqual((source_hash, inventory_hash),
                             (definition["source_sha256"], definition["inventory_sha256"]))
            rows = [dict(identity, id=str(20000 + int(ref)), **FILTERED)
                    for ref, identity in definition["identities"].items()]
            identities = sorted(workflow.identity_json(row) for row in rows)
            self.assertEqual(subset_hash, hashlib.sha256(("[" + ",".join(identities) + "]").encode()).hexdigest())
            for suffix, low, high, span in zip(("a", "b", "c"), bounds[:-1], bounds[1:], spans, strict=True):
                self.assertEqual((owner, tuple(map(str, range(low, high)))), workflow.COHORTS[owner + "-" + suffix])
                self.assertEqual({"mutant_id": str(low), "span": list(span), "exclusions": []},
                                 workflow.cohort_bootstrap(owner, str(low)))
            for fault, expected in ((None, None), ("missing", f"{owner}: physical cohorts incomplete"),
                                    ("duplicate", f"{owner}: cohort ID coverage mismatch"),
                                    ("omitted", f"{owner}: cohort ID coverage mismatch"),
                                    ("source", f"{owner}-b: cohort source mismatch"),
                                    ("identity", f"{owner}-b: cohort native geometry mismatch"),
                                    ("foreign", f"{owner}-b: mutant {20000 + bounds[0]} ran in the isolated "
                                                f"invocation of mutant {20001 + bounds[1]}")):
                with self.subTest(owner=owner, fault=fault), tempfile.TemporaryDirectory() as temp:
                    result, summary = consumer_phase_aggregate(Path(temp), owner, source, rows, subset_hash, fault)
                    if fault:
                        self.assertEqual(1, result)
                        self.assertIn(expected, summary["incomplete_reasons"])
                    else:
                        self.assertEqual(0, result, summary["incomplete_reasons"])
                        self.assertCountEqual([row["id"] for row in rows], summary["shards"][owner]["isolated_mutants"])
                        self.assertEqual(len(rows), summary["shards"][owner]["status_counts"]["Killed"])

    def test_exact_unmocked_layout_selectors_and_static_owners(self):
        import yaml
        root = Path(__file__).resolve().parents[3]
        self.assertEqual(EXPECTED_PRIMARY_CUTS, workflow.PRIMARY_CUTS)
        self.assertEqual(EXPECTED_JOB_NAMES, tuple(workflow.SHARDS))
        self.assertEqual(324 + 101 + len(C14_ADDED_NAMES), len(set(EXPECTED_JOB_NAMES)))
        original_paths = workflow.BASE_CONFIG["stryker-config"]["mutate"]
        self.assertEqual(35, len(set(original_paths)))
        self.assertEqual(original_paths, [target for target, _ in workflow.TARGETS.values()])
        coordinator, companion, companion2 = (yaml.safe_load(path.read_text())["jobs"]["mutation"]["strategy"]["matrix"]["include"]
                                              for path in (root / ".github/workflows/verifier-c5-mutation.yml",
                                                           root / ".github/workflows/verifier-c5-mutation-companion.yml",
                                                           root / ".github/workflows/verifier-c5-mutation-companion2.yml"))
        self.assertEqual([(name, workflow.SHARDS[name]) for name in EXPECTED_JOB_NAMES if name in C14_ADDED_NAMES],
                         [(row["shard"], row["target"]) for row in companion2])
        for is_companion, matrix in enumerate((coordinator, companion)):
            expected = [(name, workflow.SHARDS[name]) for name in EXPECTED_JOB_NAMES
                        if name not in C14_ADDED_NAMES and (workflow.SHARDS[name] in EXPECTED_COMPANION_TARGETS) == bool(is_companion)]
            self.assertEqual(expected, [(row["shard"], row["target"]) for row in matrix])
        for key, (target, count) in workflow.TARGETS.items():
            with self.subTest(target=key):
                source = (root / "src/Parchwell.Verifier" / target).read_bytes()
                length = workflow.utf16_length(workflow.target_text(source))
                bounds = (0, *EXPECTED_PRIMARY_CUTS.get(key, ()), SPAN_END)
                expected = list(zip(bounds, bounds[1:]))
                self.assertEqual(expected, workflow.primary_spans(key, source))
                self.assertEqual(count, len(expected))
                self.assertTrue(all(0 <= low < high <= SPAN_END for low, high in expected))
                regions = workflow.static_regions(workflow.target_text(source))
                members = [name for name, (owner, _, _) in workflow.PARTS.items() if owner == key]
                for region in regions:
                    self.assertEqual(1, sum(low <= region[0] and region[1] <= high for low, high in expected))
                    self.assertEqual(1, len({workflow.COHORTS.get(name, (name,))[0] for name in members
                                             if region in workflow.shard_static_regions(name, source)}))
                for name in members:
                    config = workflow.shard_config(name, source)
                    actual = config["stryker-config"]["mutate"]
                    self.assertEqual(target, workflow.SHARDS[name])
                    # Physical cohorts run isolated bootstrap configurations. Their unused primary can be entirely static.
                    if name not in workflow.COHORTS:
                        self.assertIs(reference_reporter(actual, target)[0], True, name)
                    if name.endswith("-crossing"):
                        self.assertEqual([target, *(f"!{target}{{{low}..{min(high, length)}}}" for low, high in expected)], actual)
                        self.assertEqual((True, [(length, SPAN_END)]), reference_reporter(actual, target))
                        old = [target, *(f"!{target}{{{low}..{high}}}" for low, high in expected)]
                        self.assertEqual((False, []), reference_reporter(old, target))
                        nodes = [(low, min(high, length)) for low, high in expected]
                        nodes.extend((cut - 1, cut + 1) for cut in EXPECTED_PRIMARY_CUTS[key])
                        for node in nodes:
                            self.assertEqual(reference_select(old, target, node), reference_select(actual, target, node))
                        self.assertEqual(len(expected) + 1, len(set(actual)))
                        self.assertEqual([], workflow.shard_static_regions(name, source))
                        self.assertIsNone(workflow.shard_span(name, source))
                        with tempfile.TemporaryDirectory() as temporary:
                            folder = Path(temporary)
                            write_json(folder / "shard-config.json", config)
                            self.assertIsNone(workflow.retained_span(folder, target))
                    else:
                        span = workflow.shard_span(name, source)
                        positive = target if span is None else f"{target}{{{span[0]}..{span[1]}}}"
                        self.assertEqual([positive, *(f"!{target}{{{low}..{high}}}" for low, high in workflow.shard_static_regions(name, source))], actual)
                    nodes = [(low, min(high, length)) for low, high in expected]
                    nodes.extend((cut - 1, cut + 1) for cut in EXPECTED_PRIMARY_CUTS.get(key, ()))
                    for node in nodes:
                        contained = [index for index, (low, high) in enumerate(expected)
                                     if low <= node[0] and node[1] <= high]
                        if name.endswith("-crossing"):
                            selected = not contained
                        else:
                            primary = workflow.PARTS[name][1] - 1
                            selected = contained == [primary] and not any(
                                low <= node[0] and node[1] <= high
                                for low, high in workflow.shard_static_regions(name, source))
                        self.assertEqual(selected, reference_select(actual, target, node), (name, node))
                    config["stryker-config"]["mutate"] = original_paths
                    self.assertEqual(workflow.BASE_CONFIG, config)


class PrimaryLayoutInputTests(unittest.TestCase):
    def selected(self, cuts, count=3, source=b"x" * 21):
        with patch.object(workflow, "TARGETS", {"synthetic": ("Synthetic.cs", count)}), patch.object(workflow, "PRIMARY_CUTS", {"synthetic": cuts}):
            return workflow.primary_spans("synthetic", source)

    def test_parts_reject_singleton_splits_before_a_primary_can_be_overwritten(self):
        target = "VerifyRun/A01/A01EvidenceRecorder.cs"
        for count in (-1, 0, 1, True, 2.0, "2"):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "declared split must have at least two primary spans"):
                workflow.build_parts({"a01": (target, count)}, {"a01": ()})
        self.assertEqual({"a01": ("a01", 1, 1)}, workflow.build_parts({"a01": (target, 1)}, {}))
        self.assertEqual({"a01-p1": ("a01", 1, 3), "a01-p2": ("a01", 2, 3),
                          "a01-crossing": ("a01", 3, 3)},
                         workflow.build_parts({"a01": (target, 2)}, {"a01": (1,)}))
        self.assertEqual({"a01-p1": ("a01", 1, 4), "a01-p2": ("a01", 2, 4),
                          "a01-p3": ("a01", 3, 4), "a01-crossing": ("a01", 4, 4)},
                         workflow.build_parts({"a01": (target, 3)}, {"a01": (1, 2)}))

    def test_primary_spans_reject_singleton_split_when_called_directly(self):
        with self.assertRaisesRegex(ValueError, "declared split must have at least two primary spans"):
            self.selected((), count=1)

    def test_cut_count_order_type_and_source_edges(self):
        self.assertEqual([(0, 10), (10, 20), (20, SPAN_END)], self.selected((10, 20)))
        for cuts in ((), (10,), (10, 20, 21)):
            with self.subTest(cuts=cuts), self.assertRaisesRegex(ValueError, "primary cut count does not match primary count"):
                self.selected(cuts)
        for cuts in ((0, 10), (-1, 10), (10, 10), (11, 10), (10, 21), (10, 22), (True, 10), (10, 20.0), (10, "20")):
            with self.subTest(cuts=cuts), self.assertRaisesRegex(ValueError, "primary cuts must be strictly increasing integer offsets inside target"):
                self.selected(cuts)
        self.assertEqual([(0, 1), (1, 20), (20, SPAN_END)], self.selected((1, 20)))
        for count in (0, -1, True, "3", 3.0):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "primary count must be a positive integer"):
                self.selected((10, 20), count=count)
        with self.assertRaises(ValueError):
            self.selected((1, 2), source=b"")
        with self.assertRaisesRegex(ValueError, "target too long for span selection"), patch.object(workflow, "SPAN_END", 20):
            self.selected((1, 10))

    def test_static_region_edges_allow_touching_and_reject_interior_cuts(self):
        source = b"x\n    private static readonly int[] A=[1];\nz\n"
        [(low, high)] = workflow.static_regions(source.decode())
        for edge in (low, high):
            with self.subTest(edge=edge):
                self.assertEqual([(0, edge), (edge, SPAN_END)], self.selected((edge,), 2, source))
        for edge in (low + 1, high - 1):
            with self.subTest(edge=edge), self.assertRaisesRegex(ValueError, "static field declaration crosses a span boundary"):
                self.selected((edge,), 2, source)

    def test_utf16_cuts_use_bom_stripped_source(self):
        self.assertEqual([(0, 2), (2, 3), (3, SPAN_END)],
                         self.selected((2, 3), source=b"\xef\xbb\xbf" + "\U0001f600xy".encode()))


class ComplementSelectionTests(unittest.TestCase):
    def test_separate_negatives_partition_whole_nodes_and_preserve_equal_span_identities(self):
        target = "Synthetic.cs"
        spans = ((0, 10), (10, 20), (20, SPAN_END))
        primaries = [[f"{target}{{{low}..{high}}}"] for low, high in spans]
        crossing = [target, "!Synthetic.cs{0..10}", "!Synthetic.cs{10..20}", "!Synthetic.cs{20..30}"]
        with patch.object(workflow, "TARGETS", {"synthetic": (target, 3)}), patch.object(workflow, "PRIMARY_CUTS", {"synthetic": (10, 20)}), patch.object(workflow, "PARTS", {"synthetic-crossing": ("synthetic", 4, 4)}), patch.object(workflow, "SHARDS", {"synthetic-crossing": target}):
            self.assertEqual(crossing, workflow.shard_config("synthetic-crossing", b"x" * 30)["stryker-config"]["mutate"])
        nodes = (("inside-first", (1, 9), 0), ("touch-start", (10, 19), 1),
                 ("crossing-body", (19, 21), 3), ("whole-block-removal", (1, 21), 3),
                 ("equal-span-a", (5, 15), 3), ("touch-both", (10, 20), 1),
                 ("equal-span-b", (5, 15), 3), ("nested-child", (5, 9), 0),
                 ("touch-end", (1, 10), 0), ("touch-next", (20, 21), 2))
        crossing_ids = []
        old = [target, "!Synthetic.cs{0..10}", "!Synthetic.cs{10..20}", "!Synthetic.cs{20..2147483647}"]
        for identifier, node, expected in nodes:
            self.assertEqual(reference_select(old, target, node), reference_select(crossing, target, node))
            selected = [index for index, config in enumerate([*primaries, crossing]) if reference_select(config, target, node)]
            self.assertEqual([expected], selected, identifier)
            if selected == [3]:
                crossing_ids.append(identifier)
        self.assertEqual(["crossing-body", "whole-block-removal", "equal-span-a", "equal-span-b"], crossing_ids)
        self.assertEqual(3, len(set(crossing[1:])))
        coalesced = [target, "!Synthetic.cs{0..10}{10..20}{20..2147483647}"]
        self.assertFalse(reference_select(coalesced, target, (1, 21)))
        self.assertTrue(reference_select(crossing, target, (1, 21)))
        self.assertFalse(reference_select(crossing, target, (5, 9)))


class ReporterSelectionTests(unittest.TestCase):
    def test_reporter_unions_adjacent_exclusions_across_separate_patterns(self):
        target = "Synthetic.cs"
        unbounded = [target, "!Synthetic.cs{0..10}", "!Synthetic.cs{10..20}",
                     "!Synthetic.cs{20..2147483647}"]
        self.assertEqual((False, []), reference_reporter(unbounded, target))
        clamped = [target, "!Synthetic.cs{0..10}", "!Synthetic.cs{10..20}", "!Synthetic.cs{20..30}"]
        self.assertEqual("!Synthetic.cs{0..10}", clamped[1])
        self.assertEqual("!Synthetic.cs{10..20}", clamped[2])
        self.assertEqual("!Synthetic.cs{20..30}", clamped[3])
        self.assertEqual((True, [(30, SPAN_END)]), reference_reporter(clamped, target))
        self.assertEqual((False, []), reference_reporter(
            [target, "!Synthetic.cs{0..10}", "!Synthetic.cs{10..2147483647}"], target))
        self.assertEqual((False, []), reference_reporter([target, "!Synthetic.cs{0..2147483647}"], target))
        self.assertEqual((True, [(10, 20)]), reference_reporter(["Synthetic.cs{10..20}"], target))
        self.assertEqual((False, []), reference_reporter(
            ["Synthetic.cs{10..20}", "!Synthetic.cs{10..20}"], target))
        self.assertEqual((True, [(10, 11)]), reference_reporter(
            ["Synthetic.cs{10..20}", "!Synthetic.cs{11..20}"], target))
        self.assertEqual((True, [(19, 20)]), reference_reporter(
            ["Synthetic.cs{10..20}", "!Synthetic.cs{10..19}"], target))
        self.assertEqual((True, [(10, 20)]), reference_reporter(
            ["Synthetic.cs{10..20}", "!Synthetic.cs{0..10}", "!Synthetic.cs{20..30}"], target))
        self.assertEqual((False, []), reference_reporter([], target))
        self.assertEqual((False, []), reference_reporter(["Other.cs"], target))
        self.assertEqual((True, [(0, SPAN_END)]), reference_reporter([target, "!Other.cs"], target))
        self.assertTrue(reference_select(unbounded, target, (1, 21)))
        self.assertTrue(reference_select(clamped, target, (1, 21)))
        self.assertFalse(reference_select(clamped, target, (1, 9)))

    def test_plain_bom_and_astral_sources_keep_utf16_endpoint_and_node_ownership(self):
        target = "Synthetic.cs"
        astral = "ab\U0001f600cdefg".encode()
        sources = {"plain": b"abcdefghi", "plain-bom": b"\xef\xbb\xbfabcdefghi",
                   "astral": astral, "astral-bom": b"\xef\xbb\xbf" + astral}
        parts = {"synthetic-p1": ("synthetic", 1, 4), "synthetic-p2": ("synthetic", 2, 4),
                 "synthetic-p3": ("synthetic", 3, 4), "synthetic-crossing": ("synthetic", 4, 4)}
        primary_patterns = [["Synthetic.cs{0..2}"], ["Synthetic.cs{2..4}"],
                            ["Synthetic.cs{4..2147483647}"]]
        crossing = [target, "!Synthetic.cs{0..2}", "!Synthetic.cs{2..4}", "!Synthetic.cs{4..9}"]
        old = [target, "!Synthetic.cs{0..2}", "!Synthetic.cs{2..4}", "!Synthetic.cs{4..2147483647}"]
        nodes = (((0, 2), 0), ((2, 4), 1), ((4, 9), 2), ((1, 3), 3),
                 ((1, 9), 3), ((3, 5), 3), ((2, 3), 1), ((8, 9), 2))
        with patch.object(workflow, "TARGETS", {"synthetic": (target, 3)}), patch.object(workflow, "PRIMARY_CUTS", {"synthetic": (2, 4)}), patch.object(workflow, "PARTS", parts), patch.object(workflow, "SHARDS", {name: target for name in parts}):
            for label, source in sources.items():
                with self.subTest(source=label):
                    text = workflow.target_text(source)
                    self.assertEqual(9, workflow.utf16_length(text))
                    actual = [workflow.shard_config(name, source)["stryker-config"]["mutate"] for name in parts]
                    self.assertEqual([*primary_patterns, crossing], actual)
                    self.assertEqual((True, [(9, SPAN_END)]), reference_reporter(actual[-1], target))
                    self.assertEqual((False, []), reference_reporter(old, target))
                    self.assertEqual((4, SPAN_END), workflow.shard_span("synthetic-p3", source))
                    for node, owner in nodes:
                        self.assertEqual([owner], [index for index, config in enumerate(actual) if reference_select(config, target, node)])
                        self.assertEqual([owner], [index for index, config in enumerate([*primary_patterns, old]) if reference_select(config, target, node)])
                        item = located("node", "Killed", 1, node[0] + 1, node[1] + 1, static=False)
                        self.assertEqual(node, workflow.node_span(item, workflow.line_starts(text), 9))
                    for node in ((9, 10), (8, 10), (9, 9), (4, 4)):
                        item = located("invalid", "Killed", 1, node[0] + 1, node[1] + 1, static=False)
                        with self.subTest(node=node), self.assertRaisesRegex(ValueError, "mutant location outside target"):
                            workflow.node_span(item, workflow.line_starts(text), 9)


class ProductionAggregationTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(workflow, "COHORTS", {}))
        self.enterContext(patch.object(workflow, "PARTS", workflow.LOGICAL_PARTS))
        self.enterContext(patch.object(workflow, "SHARDS", {name: workflow.TARGETS[key][0] for name, (key, _, _) in workflow.LOGICAL_PARTS.items()}))
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        root = Path(__file__).resolve().parents[3]
        self.sources = {target: (root / "src/Parchwell.Verifier" / target).read_bytes()
                        for target, _ in workflow.TARGETS.values()}

    def test_zero_tested_complements_keep_positive_target_population(self):
        fixture = AggregateFixture(self.directory, sources=self.sources)
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertIs(summary["measurement_complete"], True)
        self.assertIs(summary["break_passed"], True)
        expected = len(workflow.TARGETS)
        self.assertEqual((expected, expected), (summary["numerator"], summary["denominator"]))
        for key, (_, count) in workflow.TARGETS.items():
            self.assertEqual(1, summary["targets"][key]["denominator"])
            self.assertEqual(count + (key in EXPECTED_PRIMARY_CUTS), summary["targets"][key]["parts"])
            if key in EXPECTED_PRIMARY_CUTS:
                shard = key + "-crossing"
                self.assertEqual(0, summary["shards"][shard]["denominator"])
                self.assertIsNone(summary["shards"][shard]["span"])

    def test_crossing_owner_gaps_and_duplicates_keep_reconcile_errors(self):
        fixture = AggregateFixture(self.directory, sources=self.sources)
        members = fixture.members("phase")
        crossing = "phase-crossing"
        for name in members:
            fixture.target_rows(name).append(row("crossing-owner", "Killed") if name == crossing else filtered("crossing-owner"))
            fixture.save(name)
        result, summary = fixture.invoke()
        self.assertEqual(0, result)
        self.assertEqual(2, summary["targets"]["phase"]["denominator"])
        for mode, expected in (("missing", "has no owning span"), ("duplicate", "has more than one owning span")):
            with self.subTest(mode=mode):
                for name in members:
                    owner = name == crossing and mode != "missing" or name == members[0] and mode == "duplicate"
                    fixture.target_rows(name)[-1] = row("crossing-owner", "Killed") if owner else filtered("crossing-owner")
                    fixture.save(name)
                fixture.output = self.directory / mode
                result, summary = fixture.invoke()
                self.assertEqual(1, result)
                self.assertIs(summary["measurement_complete"], False)
                self.assertIsNone(summary["break_passed"])
                self.assertTrue(any("mutant crossing-owner " + expected in reason for reason in summary["incomplete_reasons"]))


def measured_inventory_suite(root, summary_path):
    """Create retained-artifact proof cases only for the explicit CLI invocation."""
    class MeasuredInventoryProof(unittest.TestCase):
        def runTest(self):
            retained = Path(root)
            downloaded = json.loads(Path(summary_path).read_text())
            pinned = {"run_id": "42274873194", "run_attempt": "1",
                      "commit": "8e2ab2fbb1ca7fe1a02396af4a07ac9626c13c73",
                      "tree": "04d03d7870529148f7b61838aa3db07917428611"}
            for field, value in pinned.items():
                self.assertEqual(value, downloaded[field])
            counts = dict(zip(STATUSES, (4999, 1, 329, 0, 1089, 0, 218), strict=True))
            self.assertIs(downloaded["measurement_complete"], True)
            self.assertIs(downloaded["break_passed"], True)
            self.assertEqual([], downloaded["incomplete_reasons"])
            self.assertEqual(counts, downloaded["status_counts"])
            self.assertEqual((5000, 5329), (downloaded["numerator"], downloaded["denominator"]))
            corpus = {}
            old_weights = {}
            rate_table = []
            # The unchanged aggregate verifies every binding and isolated invocation.
            # Reparse native inputs below independently of its summary population.
            with contextlib.ExitStack() as stack:
                class LegacyContext:
                    enterContext = staticmethod(stack.enter_context)
                legacy_layout(LegacyContext())
                self.assertEqual(28, len(downloaded["shards"]))
                self.assertEqual(set(workflow.SHARDS), set(downloaded["shards"]))
                self.assertEqual(set(workflow.TARGETS), set(downloaded["targets"]))
                prefix = "c5-mutation-42274873194-1-"
                self.assertEqual({prefix + name for name in downloaded["shards"]},
                                 {folder.name for folder in retained.iterdir() if folder.is_dir() and folder.name.startswith(prefix)})
                with tempfile.TemporaryDirectory() as temporary:
                    destination = Path(temporary) / "summary"
                    self.assertEqual(0, workflow.aggregate(retained, pinned["commit"], pinned["run_id"], pinned["run_attempt"], destination))
                    self.assertEqual(downloaded, json.loads((destination / "summary.json").read_text()))
                for key, (target, _) in workflow.TARGETS.items():
                    # Membership comes from the downloaded target binding, not new-layout names.
                    names = [name for name, item in downloaded["shards"].items() if item["target"] == target]
                    self.assertEqual([name for name, path in workflow.SHARDS.items() if path == target], names)
                    native_parts, sources, receipts = [], [], []
                    for name in names:
                        folder = retained / (prefix + name)
                        receipt = json.loads((folder / "receipt.json").read_text())
                        exact = json.loads((folder / "receipt.json").read_text(), parse_float=Decimal)
                        source = (folder / "projection-src" / (projection.VERIFIER + target)).read_bytes()
                        target_hash = receipt["source_sha256_before"][projection.VERIFIER + target]
                        self.assertEqual(target_hash, hashlib.sha256(source).hexdigest())
                        rows = workflow.report_records(json.loads((folder / workflow.REPORT_PATH).read_text()), target, source_sha256=target_hash)
                        plan = workflow.isolation_plan(rows, source, workflow.shard_static_regions(name, source))
                        self.assertEqual(len(plan), len(receipt["isolated"]))
                        for item, entry in zip(plan, receipt["isolated"], strict=True):
                            isolated = json.loads((folder / "isolated" / item["mutant_id"] / workflow.REPORT_PATH).read_text())
                            independently_merged = workflow.merge_isolated(rows, item, workflow.report_records(isolated, target, source_sha256=target_hash))
                            self.assertEqual(independently_merged, workflow.isolated_rows(folder, target, target_hash, item, entry, rows))
                            rows = independently_merged
                        native_parts.append(rows)
                        sources.append(source)
                        receipts.append(exact)
                    self.assertEqual(1, len(set(sources)))
                    source = sources[0]
                    repository = Path(__file__).resolve().parents[3]
                    self.assertEqual(source, (repository / "src/Parchwell.Verifier" / target).read_bytes())
                    owned, reconciled = workflow.reconcile(native_parts)
                    target_counts, numerator, denominator = workflow.populations(reconciled)
                    summary = downloaded["targets"][key]
                    self.assertEqual((summary["status_counts"], summary["numerator"], summary["denominator"]),
                                     (target_counts, numerator, denominator))
                    text = workflow.target_text(source)
                    starts, length = workflow.line_starts(text), workflow.utf16_length(text)
                    nodes = {item["id"]: workflow.node_span(item, starts, length) for item in reconciled}
                    self.assertTrue(all(0 <= low < high <= length for low, high in nodes.values()))
                    for name, rows, receipt in zip(names, owned, receipts, strict=True):
                        _, _, population = workflow.populations(rows)
                        self.assertEqual(downloaded["shards"][name]["denominator"], population)
                        rate = Fraction(receipt["elapsed_seconds"]) / population
                        rate_table.append((name, receipt["elapsed_seconds"], population, rate))
                        for item in rows:
                            if item["status"] in ("Killed", "Timeout", "Survived", "NoCoverage"):
                                identity = (target, item["id"])
                                self.assertNotIn(identity, old_weights)
                                old_weights[identity] = rate
                    corpus[key] = (target, source, reconciled, nodes)
            # New production definitions are now unpatched.
            self.assertEqual(EXPECTED_PRIMARY_CUTS, workflow.PRIMARY_CUTS)
            self.assertEqual(EXPECTED_JOB_NAMES, tuple(workflow.SHARDS))
            identity_fields = ("file", "id", "mutatorName", "replacement", "location", "status", "statusReason")
            def inventory(rows):
                return sorted(json.dumps({field: item.get(field) for field in identity_fields}, sort_keys=True) for item in rows)
            all_before, all_after, table = [], [], []
            assigned_weight = Fraction(0)
            weighted_ids = set()
            crossing_ids = []
            equal_span_pairs = 0
            zero_complements = []
            for key, (target, source, original, nodes) in corpus.items():
                members = [name for name, (owner, _, _) in workflow.PARTS.items() if owner == key]
                bounds = (0, *EXPECTED_PRIMARY_CUTS.get(key, ()), SPAN_END)
                spans = list(zip(bounds, bounds[1:]))
                self.assertEqual(spans, workflow.primary_spans(key, source))
                regions = workflow.static_regions(workflow.target_text(source))
                for region in regions:
                    self.assertEqual(1, sum(low <= region[0] and region[1] <= high for low, high in spans))
                    self.assertEqual(1, len({workflow.COHORTS.get(name, (name,))[0] for name in members
                                             if region in workflow.shard_static_regions(name, source)}))
                geometries = {}
                selections = {}
                old_selections = {}
                member_regions = {name: workflow.shard_static_regions(name, source) for name in members}
                length = workflow.utf16_length(workflow.target_text(source))
                for name in members:
                    mutate = workflow.shard_config(name, source)["stryker-config"]["mutate"]
                    self.assertIs(reference_reporter(mutate, target)[0], True, name)
                    if name.endswith("-crossing"):
                        self.assertEqual([target, *(f"!{target}{{{low}..{min(high, length)}}}" for low, high in spans)], mutate)
                        self.assertEqual((True, [(length, SPAN_END)]), reference_reporter(mutate, target))
                        old = [target, *(f"!{target}{{{low}..{high}}}" for low, high in spans)]
                        self.assertEqual((False, []), reference_reporter(old, target))
                        self.assertEqual([], member_regions[name])
                    else:
                        old = mutate
                    geometric = mutate if name.endswith("-crossing") else mutate[:1]
                    geometries[name] = geometric
                    selections[name] = mutate
                    old_selections[name] = old
                projected = [[] for _ in members]
                buckets = [[] for _ in members]
                seen_spans = {}
                for item in original:
                    identifier = item["id"]
                    node = nodes[identifier]
                    self.assertEqual([reference_select(old_selections[name], target, node) for name in members],
                                     [reference_select(selections[name], target, node) for name in members],
                                     (target, identifier, node))
                    owners = [index for index, name in enumerate(members) if reference_select(geometries[name], target, node)]
                    self.assertEqual(1, len(owners), (target, identifier, node))
                    owner = owners[0]
                    name = members[owner]
                    static_owners = [index for index, member in enumerate(members)
                                     if any(low <= node[0] and node[1] <= high for low, high in member_regions[member])]
                    main_owners = [index for index, member in enumerate(members) if reference_select(selections[member], target, node)]
                    self.assertEqual([owner], main_owners + static_owners, (target, identifier, node))
                    if name.endswith("-crossing"):
                        self.assertEqual([], static_owners)
                        crossing_ids.append((target, identifier))
                        self.assertTrue(any(node[0] < cut < node[1] for cut in EXPECTED_PRIMARY_CUTS[key]))
                    if node in seen_spans:
                        equal_span_pairs += 1
                        self.assertNotEqual(identifier, seen_spans[node])
                    seen_spans[node] = identifier
                    shared = item["status"] == "CompileError" or (item["status"] == "Ignored" and (item["status"], item.get("statusReason")) != workflow.FILTERED)
                    for index in range(len(members)):
                        projected[index].append(copy.deepcopy(item) if shared or index == owner else {**item, **FILTERED})
                    buckets[owner].append(item)
                new_owned, reconciled = workflow.reconcile(projected)
                self.assertEqual(inventory(original), inventory(reconciled))
                self.assertEqual(workflow.populations(original), workflow.populations(reconciled))
                all_before.extend(original)
                all_after.extend(reconciled)
                for name, bucket, rows in zip(members, buckets, new_owned, strict=True):
                    expected_ids = {(target, item["id"]) for item in bucket if item["status"] in ("Killed", "Timeout", "Survived", "NoCoverage")}
                    actual_ids = {(target, item["id"]) for item in rows if item["status"] in ("Killed", "Timeout", "Survived", "NoCoverage")}
                    self.assertEqual(expected_ids, actual_ids)
                    self.assertFalse(weighted_ids & actual_ids)
                    weighted_ids.update(actual_ids)
                    weight = sum((old_weights[identity] for identity in actual_ids), Fraction(0))
                    estimate = Fraction(5, 4) * weight + 600
                    rounded = -(-estimate.numerator // estimate.denominator)
                    self.assertLess(estimate, 6000)
                    self.assertLess(rounded, 7200)
                    assigned_weight += weight
                    table.append((name, len(actual_ids), weight, estimate, rounded))
                    if name.endswith("-crossing") and not actual_ids:
                        zero_complements.append(name)
            self.assertEqual(6636, len(all_before))
            self.assertEqual(inventory(all_before), inventory(all_after))
            self.assertEqual((counts, 5000, 5329), workflow.populations(all_after))
            self.assertEqual(5329, len(old_weights))
            self.assertEqual(set(old_weights), weighted_ids)
            self.assertEqual(sum(old_weights.values(), Fraction(0)), assigned_weight)
            self.assertEqual(61, len(table))
            self.assertEqual(Fraction(445371390747, 80000000), max(item[3] for item in table))
            self.assertEqual(5568, max(item[4] for item in table))
            self.assertEqual(["publication-crossing", "b10-repeat-crossing"], zero_complements)
            self.assertTrue(crossing_ids)
            self.assertGreater(equal_span_pairs, 0)
            print("\nEstimate dated 2026-11-07; retained baseline only, no optimized campaign measurement.")
            print("| Old shard | Retained elapsed / s | Tested denominator | Amortized s / tested mutant |")
            print("| --- | ---: | ---: | ---: |")
            for name, elapsed, denominator, rate in rate_table:
                print(f"| {name} | {elapsed:.3f} | {denominator} | {float(rate):.6f} |")
            print("| Proposed shard | Tested mutants | W / s | E / s, estimate 2026-11-07 |")
            print("| --- | ---: | ---: | ---: |")
            for name, tested, weight, estimate, rounded in table:
                print(f"| {name} | {tested} | {float(weight):.3f} | {rounded} |")
            print(f"Inventory {len(all_before)}; weighted identities {len(weighted_ids)}; jobs {len(table)}; raw score 5000/5329.")
            print(f"Exact conserved W: {assigned_weight}; exact maximum E: {max(item[3] for item in table)}; ceiling 5568.")
    return unittest.TestSuite([MeasuredInventoryProof()])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--measured-inventory":
        if len(sys.argv) != 4:
            raise SystemExit("usage: test_c5_workflow.py --measured-inventory ROOT SUMMARY")
        result = unittest.TextTestRunner(verbosity=2).run(measured_inventory_suite(sys.argv[2], sys.argv[3]))
        raise SystemExit(0 if result.wasSuccessful() else 1)
    unittest.main()
