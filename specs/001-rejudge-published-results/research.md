# Research: Re-judge published results from stored data

Facts were read on `main` at `c76c1bca2dc57350dc2382f1e8702508cee22bf6` on 2026-12-25 (no cited code changed up to `5380f480`), from the 22 public archive manifests, and from the public pod files and judge outputs of the 11 runs.

## R1. Where kept inputs live

**Decision**: a second private container, `published-inputs`, in the existing archive account.

**Rationale**: the deletion rule matches only `run-evidence/`. The account is already private, uses only Entra sign-in, and the workflow already reaches it. No rule has to change.

**Alternatives considered**: excluding blobs from the rule by index tag (the rule would change, and one missed tag deletes data); a legal hold or immutability policy (Hari could not simply delete, and it needs account settings we do not use); files in the repository (the repository is public, and FR-007 keeps inputs private).

## R2. What is a judge input

**Decision**: select by the `kind` in the archive manifest, with a closed list of kinds to keep and a closed list to leave out. An unknown kind stops the phase.

**Rationale**: the judges read the containers `ledger`, `consumer-record` and `verifier`. In the 22 manifests these are about 360 MB of about 916 MB. Native monitoring (about 521 MB) is not read by a judge.

**Alternatives considered**: keeping everything (keeps data no judge reads, against FR-004); naming each file by hand (error-prone for later results).

## R3. The judge's settings

**Decision**: one allowlist function, `judge_settings.py`, reads the environment of the verify and judge pods. The keep script uses it on the public pods artifact of an old run. The archive uses it on the same pod files for new runs.

**Rationale**: some judge inputs reached the judge only as settings: the stopped subject's end time and pod UID (C18, C02, C06, C07), the overlap values (C07, C14 C1), the two out-of-memory values (K03), the namespace name and every limit. The archive's `project_pods` drops them. A script on 2026-12-25 found the settings of all 110 verify pods and all 22 judge pods in the public pods artifacts. For K03-producer, `ProducerSubjectJudge__RepeatEvidence` is in the same place.

**Alternatives considered**: rebuilding the values from archived runner files such as `pod-stop.json` (repeats workflow logic, and has no source for the limits); having the verifier write its own settings (changes the verifier and does not help the old runs).

**Limit**: the pods artifacts expire on the same day as the archive data. The keep run must read both in time.

## R4. Running the real judges

**Decision**: give the existing handlers file stores and a replayed Kafka session.

**Rationale**: `VerifyRunHandler` uses Kafka only through its session (token, end offsets, drain, cleanup) and through the committed-offset delegate. `JudgeHandler` and `ProducerSubjectJudgeHandler` use only stores. FR-012 forbids a copy of the rules.

**Alternatives considered**: a separate judging library (a new project and a large move of code); a local Kafka broker loaded with the stored messages (not offline in the sense of SC-005, and positions would differ); calling only `ConsumerJudgement` (skips publication, start-line and phase checks).

`VerifierKafkaSession` is sealed and needs a real admin client and token session, so it needs an interface. The rehearsal's file stores (`tests/.../Component/Rehearsal/RehearsalFileStores.cs`) show the behaviour the stores need. The production file stores are new code, because test code cannot be used from `src`.

## R5. The scan before keeping

**Decision**: fail a file that contains any of these:

- the workflow's tenant, subscription or client ID, in any letter case, with or without hyphens;
- `SharedAccessKey=`, `AccountKey=`, `SharedAccessSignature=`, `InstrumentationKey=`, or a URL query with `sig=`;
- a JSON Web Token (`eyJ`, two dots, Base64url parts) or a PEM private key header.

**Rationale**: the exact IDs are known to the workflow from its own secrets. Matching any GUID would fail almost every file, because attempt IDs and pod UIDs are GUIDs.

**Alternatives considered**: any GUID (above); trusting the archive's own checks (they look only for some assignments, and the issue asks for this check by name).

**Limit**: a pattern scan cannot prove that free text holds no secret.

## R6. The old results without a message list

**Decision**: rebuild the list from the producer's ledger, the consumer rows and the window, under the three conditions in plan.md Part 5.

**Rationale**: a script on 2026-12-25 read all 11 result files. All 110 repeats have loss, phantom, reported failure and duplicate at 0. In every phase the committed offsets, summed over partitions, rise from repeat to repeat by exactly the number of confirmed sends (for example 240 in C03, 1320 in C04, 7200 in C07). That fits one confirmed send for each position. The window's own start and end are in the archived `result.json`, so condition 2 can be tested only in the re-judge itself.

**Alternatives considered**: counting without positions (cannot separate C14's zombie messages); carrying all message counts over (allowed, but Hari chose to recount and label).

**Correction to the interview**: Hari was told that C14's split could not be recounted. It probably can, for the reason above.

## R7. What to compare with

**Decision**: compare the new `candidate.json` with `candidates.<phase>` in the published result file.

**Rationale**: a script on 2026-12-25 compared the original public judge output with the published block for all 22 phases. All are equal.

## R8. Results that may differ

- `ConsumerJudgement` and other verifier files changed after the old runs. For C03, 43 verifier files changed (2638 lines added); for K03, 5 files (842 lines added). New fields may appear. The report shows a field that only one side has as a difference.
- The 11 scenario files are unchanged since their runs. Shared files under `scenarios/profiles` only gained lines.

## R9. Pinned runs

All are attempt 1. SHA-256 is of `archive-manifest.json`.

| Result | Run | Source commit | Manifest C0 | Manifest C1 | Archive complete |
|---|---|---|---|---|---|
| C01 | 45124695288 | `2d370de00059df30506154c1fd504d0f81d237bc` | `0d7cd201bc7e9d1cbb18db622b75e16c1c4084a38f08c91e5b710a46be281e94` | `eb2d4f785a3e89ac5b2993e023177ffc934ffabcec49649b7a6d01de86ab8573` | yes |
| C02 | 48003688179 | `ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b` | `d3fb15973c0f42fe02a9433f6cd8c6717484a23fbaa6d41582ca3f11bb596461` | `3302ac4bb400997b7e89fb4e2f8b4e024015a90e6e5626c438c341390e3ea93d` | yes |
| C03 | 44562323424 | `a1cf429dc7a57827c2a3d5bb658ae290f5ea9145` | `19acf2f9ca967b1778cd75a474a9224b99e8c0d1f069f61cfa377ffedd450a10` | `388adf58f4d7e6d382bc7dd2bf4d77a7f977bc48300a431883068cb89d832f26` | yes |
| C04 | 47620005983 | `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8` | `4cea1d104abcbd227680d0dc7b6d20902fcc1edf4ffd74ff6ce662b5a5c164d2` | `776aedc752de948a487574d87bddad90cd6e5b9110094b2e297fd6546d141f52` | no (8 and 10 gaps) |
| C06 | 47200909496 | `e59c6641598022e9530733a679f4a6cc8c275a91` | `55190d1ae02ea223f1adea335a5299e7dd486ea799c41b2acb17fc37779260b5` | `4b1a953b56cedec7fc91ffe442256d9ffeeeddd394191dd515f06db93582c50d` | yes |
| C07 | 48279696553 | `18801c22692c943cff3c6eebbd8cd1d52b9e1860` | `f205e528f39084df2bca52e641eb9a8af8311c9b07b7cf22630b8c4024ce9866` | `2b11c76900933228b1841fc0a5ae11c7cf87ce124ab635c841d3646e7796feed` | yes |
| C10 | 45074268881 | `f23fa035405cb13699235b03e98f058b3cd6cf25` | `c474ac169f0ea2ed66600719fa041f51bd19160f1420a4f1ffe6f4727624f960` | `2ee1d7fad27daeec0302e6a2084d746c57e4586a3e53bacc9a1a40dbf0252ec2` | yes |
| C14 | 49096081010 | `6e86c9779601b833f6cdada347bc56225400eb28` | `99ab46f9734c56d8bec76589bee870882030669189cd196f9d4232400d2169c5` | `261d988f1d231531fcc7b0bfc480ddda3f84be194e8055247b23623134f38bf5` | yes |
| C18 | 46239450604 | `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` | `5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274` | `112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21` | yes |
| K02 | 50249211496 | `05cca2dd74dcaf2553fcff49819e0a5553e1059e` | `60746370c19977bd67377fc695abc6b6c8c244aed10629fd68dda104d2ef1fec` | `eb0b3f371e7437061056779dbc0c0783d3fa3ff376ceb09ee8baa62579b1ab5b` | yes |
| K03 | 51026268123 | `98de1552251e51ebf25544ce02df58135b6c0de8` | `9ac1747b83ee3cecaa8be891e7781ab3542daa1736849141e6659200ea1ee799` | `d557e1301ae17a7233ed9649da71a7d6073a2f56e7ba74acc7f74231cd7da26e` | yes |

The pods artifacts, their GitHub digests and expiry times:

| Result | Phase | Manifest artifact | Pods artifact | Pods SHA-256 | Expires |
|---|---|---|---|---|---|
| C01 | C0 | 14870530520 | 14868618067 | `e49f1a3f2088318fe1ea88acd70f38ac46fce463c335a1b5c9c2dbe2fefd7ad5` | 2027-02-21T06:31:39Z |
| C01 | C1 | 14896405743 | 14895726646 | `aff647840c189209f12e6bdd0edfdba00c7a87a18e8da6833ed19ac92b19ba0a` | 2027-02-21T06:31:39Z |
| C02 | C0 | 16147737156 | 16146094618 | `4cac979d3b894f3afedafc73ebee28a64cc9880765fdae6d141446303300f18b` | 2027-03-08T06:37:00Z |
| C02 | C1 | 16152058222 | 16150633538 | `2b949b00162f9508a273e44505ad94d1125e1a010852ea80ee9bc7a6ec8401d1` | 2027-03-08T06:37:00Z |
| C03 | C0 | 14558051290 | 14556692046 | `5680e14ded810a42610a80d06768f4ffb4fdd0ea3c6c4d4bf98989a9e6b205d6` | 2027-02-17T16:06:29Z |
| C03 | C1 | 14568811998 | 14567423531 | `2e92c81db1194c38eb799bf896305ebf4e60acaef358cf38e4ed33d3fe726e13` | 2027-02-17T16:06:29Z |
| C04 | C0 | 15978357033 | 15977935203 | `ced77a25a67fdb2bd2088e9af34f1d1742fdd189d29df8fbfd13e65664cad3c5` | 2027-03-06T06:51:41Z |
| C04 | C1 | 15981595696 | 15980493608 | `299e301fd119284b3bc4391cad026784883872a5453ac4fcb3272bfb18551137` | 2027-03-06T06:51:41Z |
| C06 | C0 | 15777759271 | 15779816011 | `3b2d55a9dc7a5f2dc0eb60c55ce0836c79555657ac3ae0bfdfc02a85682fb8ab` | 2027-03-03T20:54:23Z |
| C06 | C1 | 15786842098 | 15785391747 | `067918e1e3f118d4e1892483be3c1bf65ae8c5229af51fc3dea43abdd8fa7e87` | 2027-03-03T20:54:23Z |
| C07 | C0 | 16284638891 | 16281538064 | `d65a2ac65003674b19533809805355860c937ad74124056b7fce2b60f87cd2aa` | 2027-03-09T10:18:08Z |
| C07 | C1 | 16297828658 | 16297082786 | `df24e7ad6107150d52edacf9f4003311e7a47c66527b32efbe18adf1060abce9` | 2027-03-09T10:18:08Z |
| C10 | C0 | 14776529837 | 14775989790 | `9de6a66e8972befb2f5669316a7658f1f94a04d323bf984e56849584a81bbe9e` | 2027-02-20T21:49:49Z |
| C10 | C1 | 14794880764 | 14793209973 | `d22a170953de53161cfc639aa96b08ec6e29541dd804e8d65e69ad9f8750a33d` | 2027-02-20T21:49:49Z |
| C14 | C0 | 16671469383 | 16671061957 | `d66897db43831e8fb54b63c0a96bf25b196a5e2bdd96f26be7fd6d4cab561e22` | 2027-03-13T10:03:35Z |
| C14 | C1 | 16676076077 | 16674173860 | `f3c0b550c558693797b8dfa4898365925f3eb0b753f707839bbd0c2f9f34bf1d` | 2027-03-13T10:03:35Z |
| C18 | C0 | 15303504765 | 15303641709 | `bf823e3386b9134b5c67af353e6a1ed6c2b09e79d6a81adf52377e15a1e2fae8` | 2027-02-27T07:45:34Z |
| C18 | C1 | 15306881303 | 15305409764 | `11e938fdf10df69037355c63a37982adb87feef67159ebba59227323882024fe` | 2027-02-27T07:45:34Z |
| K02 | C0 | 17210074792 | 17210601153 | `7271c5deb3fa7d5ddc17e359898c3b5053c804ea084ffa20cd7be96478e31ec1` | 2027-03-18T07:34:22Z |
| K02 | C1 | 17218048584 | 17216083892 | `0b7cd5ff681f715b531e5db569bdfffd0b4ef728d606c52e6d2e057426da4385` | 2027-03-18T07:34:22Z |
| K03 | C0 | 17542060369 | 17538962499 | `dcbbc75968df77d3ec0305ba8731bec55e75e7fe879c1e9441240f29ff919bdd` | 2027-03-22T09:48:22Z |
| K03 | C1 | 17547942871 | 17546443054 | `e403d750c221aefd7a1d70773e8ccb9ed442ba68393a21a6420f9dcb43496276` | 2027-03-22T09:48:22Z |

## R10. Time of the keep and re-judge runs

**Decision**: three calls per file for keeping, one for fetching, one file at a time, 180 minutes per job, and resumable work.

**Measured**: the 22 archive steps of the old runs took 23526 seconds for 5052 files, 4.66 seconds per file (job steps read through the GitHub API, 2026-12-25). `archive.py` makes about six CLI calls per file, so one call takes about 0.8 seconds.

**Estimates** (2026-12-25, from that rate): keeping 2406 files takes about 5600 seconds, or 1.6 hours. Fetching them for `all-old` takes about 1900 seconds, or half an hour, plus the build and the judging, which are not measured. Even at the archive's own rate, keeping would take 3.1 hours and fit in two of the three runs.

**Alternatives considered**: `az storage blob download-batch` and `upload-batch` (the CLI wrapper stops a call after 60 seconds, and one call would cover a whole phase); parallel calls (the wrapper runs them one at a time); a server-side copy (the bytes would not pass the scan).
