# Week 8 strict submission review

Reviewed on **1 December 2026**, using the client date in Asia/Kuala Lumpur.

**Verdict: NOT READY TO SUBMIT as an unconditionally compliant, full-mark submission.**
The corrected technical implementation passes all executed checks. Personal
completion and explanation, original Week 7 continuity, and earlier development
history remain unverified. An unsubmitted Spectrum form is a final student
submission step, rather than a technical code defect.

The earlier technical-readiness statement was too broad for this stricter scope.
This review does not treat real Codex-run experiments as proof of personal
student execution, and does not claim a guaranteed mark or full-mark eligibility.

## Sources and audit scope

- [Complete Week 8 instructions and marking rubric](https://firdaussahran.github.io/wic2005/weeks/week-08/)
- [Week 7 instructions and required client behavior](https://firdaussahran.github.io/wic2005/weeks/week-07/)
- [Course AI-use policy](https://firdaussahran.github.io/wic2005/#ai-use)

The complete current pages were read, not just the assignment anchor. All 11
Week 8 downloads and four Week 7 dependencies were downloaded again temporarily;
their SHA-256 hashes match the preserved originals. The original history scan
covered every local Git commit/blob, including branches, tags, reflogs and
dangling history. The scripts and redacted results are included below.
Raw headers and messages from all 129 local commit objects at `d2269b1` were
also scanned: no recognizable secret candidates or full-ID matches were found.

The supplied request's prior 93–100 estimate was not used as evidence.
No original Week 7 submission was found, and the student confirmed that no other
copy is available. The existing README explains this accurately. The new client
is compatible with the available official API; it is not a proven extension of
missing coursework.

## Actual execution results

All results below were freshly executed during this review. Existing transcripts
were not accepted as proof without rerunning their producers.

| Execution | Actual result | Evidence |
| --- | --- | --- |
| Complete `run_lab.ps1` workflow | Exit 0; its two local containers and network removed afterward | [workflow.txt](workflow.txt) |
| Submitted schema, strict pyang | Exit 0, clean | [model.txt](../evidence/model.txt), [independent-schema.txt](independent-schema.txt) |
| Submitted positive/negative intents | 31/31 expected outcomes: 2 accept, 29 reject | [tests.txt](../evidence/tests.txt) |
| Practice Steps 0–7 and regressions | 40/40 assertions, including explicit IETF directory listing | [lab-results.json](../evidence/lab-results.json), [lab.txt](../evidence/lab.txt) |
| New independent direct-YANG cases | 96 new mutations: 29 accepted and 67 rejected as expected | [independent-schema.json](independent-schema.json) |
| Entire independent suite | 109/109 checks | [independent-schema.txt](independent-schema.txt) |
| Invalid gate, both credential modes | Exit 1; no plan; exactly 0 HTTP requests | [gate.txt](../evidence/gate.txt), [independent-schema.txt](independent-schema.txt) |
| Invalid `--emit-json` | Invalid 4095 and other supplied values retained unchanged | [bad-vlan-4095.json](../evidence/bad-vlan-4095.json), independent suite |
| Revision checks | Compatible submitted revision accepted; scratch removal rejected | [update.txt](../evidence/update.txt) |
| Normal API convergence | Dry-run writes 0; apply writes 14; second-run writes 0 | [sync.txt](../evidence/sync.txt) |
| Retry regression before correction | Controlled 401/503/503/401/200 sequence failed at the second 401 | [api-compat-before.txt](api-compat-before.txt) |
| Retry regression after correction | Same controlled sequence recovered with two token refreshes | [api-compat.txt](api-compat.txt) |
| Real course API with chaos | Loss probability 0.3 and HTTP 503 probability 0.2; exact convergence, no duplicates, second-run writes 0 | [api-compat.txt](api-compat.txt) |
| Real course API with expiry | Token TTL 3 seconds, rate 2/second; refresh and convergence; second-run writes 0 | [api-compat.txt](api-compat.txt) |
| API compatibility suite | 3/3 scenarios passed | [api-compat.json](api-compat.json) |
| Host-bit prefix experiment | Model accepts `10.3.40.5/24`; unchanged API returns HTTP 422 | [host-bits.txt](../evidence/host-bits.txt) |
| Git/security snapshot at `d2269b1` | 129 raw commit objects, 381 file blobs and 186 current worktree files checked; no recognizable personal secrets or published-history full IDs | [history-security.json](history-security.json), [history-security.txt](history-security.txt) |

The controlled-response regression is a labelled simulation of response order,
not an invented real API transcript. The chaos and expiry cases use the actual,
unchanged downloaded API's HTTP handler on loopback in a network-isolated Docker
container. The 96 independent mutations bypass Python business rules and feed
RFC 7951 JSON directly to yanglint. `to_json()` preservation is checked separately.

Tool versions observed: Python 3.12.16, pyang 2.7.1 and yanglint 3.12.2.

## Issues discovered and disposition

| Issue | Disposition | Remaining action |
| --- | --- | --- |
| Repeated token expiry after retry backoff stopped prematurely | Reproduced before editing; fixed by permitting refresh within the existing eight-attempt budget; regression and real API tests pass | None for the verified behavior |
| Step 0 IETF module listing absent from the practice transcript | Added the exact directory-listing check; practice suite now passes 40 assertions | Student still performs the exercise personally |
| Ignore policy protected only Python caches | Added environment/credential/key, local environment and disposable-output exclusions; ignore probes pass | Keep real credentials outside Git |
| Original Week 7 client and intent unavailable | All local history searched; absence documented; no replacement history or coursework fabricated | Discuss continuity expectations with lecturer if necessary |
| Early commits do not prove original incremental implementation | First four Week 8 publication/topic commits were within 66 seconds; later audit/fix commits record real new work | Do not misrepresent publication grouping as earlier student development |
| Local historical full student-ID text | Public branch histories and current files are clean; nine occurrences are in private agent checkpoints and 34 in local reflog/dangling objects at the initial scan | Optional local-retention review; no public-history rewrite is warranted by this finding |
| Personal ownership, runs and explanation | Accurate concise AI declaration retained; practice notes remain labelled study examples | Student reviews/personalizes, runs/observes, and can explain the work |
| Spectrum submission | Not performed by Codex | Student submits the exact folder URL before the deadline |

No recognizable personal token/private-key/password candidates were found by
the pattern scan. The API's published demonstration accounts and two explicitly
controlled test fixtures are classified separately. This does not prove the
absence of every possible unknown secret. No destructive Git operation or live
network configuration change was performed.

## Conditional mark estimate

| Component | Maximum | Strict conditional estimate | Reason for uncertainty |
| --- | --- | --- | --- |
| G1 model | 25 | 24–25 | Every tested schema rule passes; original Week 7 continuity cannot be verified |
| G2 validation gate | 20 | 19–20 | Exact gate behavior and available API compatibility pass; preservation of a missing original client cannot be compared |
| G3 tests | 20 | 20 | 29 isolated negative fixtures plus two positive fixtures and independent direct-YANG checks |
| G4 model evolution | 10 | 10 | Compatible addition and flagged breaking scratch change verified |
| G5 written answers | 20 | 19–20 | All six answers are technically supported; personal explanation/ownership unverified |
| Git history and security | 5 | 2–4 | Public branch histories pass the security/privacy scan; earlier incremental implementation or student-authorship proof remains limited |
| **Total** | **100** | **94–99** | **Technical estimate only; academic-compliance decisions may override it** |

This is an estimate, not a lecturer's award. An unknown academic-integrity ruling
cannot honestly be converted into a fixed point deduction. **100/100 eligibility
is not established while mandatory matters remain unresolved.**

## Changed files and reasons

| File or group | Reason |
| --- | --- |
| [`sync.py`](../sync.py) | Minimal repeated-token-refresh correction; existing bounded retries retained |
| [`record_practice.py`](../record_practice.py) | Explicit Step 0 installed-module listing |
| [`lab-notes.md`](../lab-notes.md) | Correct assertion total from 39 to 40 |
| [Root `.gitignore`](../../.gitignore) | Exclude environment secrets, private keys, caches, virtual environments and temporary output |
| [`.gitattributes`](../.gitattributes) | Preserve actual padded audit transcripts without whitespace diagnostics |
| [Week 8 README](../README.md) | Link this strict review, refine history/continuity claims and document compatibility checks |
| [`evidence/gate.txt`](../evidence/gate.txt) | Regenerated actual zero-request gate run |
| [`evidence/host-bits.txt`](../evidence/host-bits.txt) | Regenerated actual model/API comparison |
| [`evidence/independent.txt`](../evidence/independent.txt) | Regenerated direct checks of submitted fixtures |
| [`evidence/lab.txt`](../evidence/lab.txt), [`lab-results.json`](../evidence/lab-results.json) | Regenerated practice output including the new Step 0 check |
| [`evidence/sync.txt`](../evidence/sync.txt), [`update.txt`](../evidence/update.txt) | Actual corrected-client execution and model-update evidence |
| [`independent_schema.py`](independent_schema.py), [`independent-schema.json`](independent-schema.json), [`independent-schema.txt`](independent-schema.txt) | New independent constraint, converter and gate verification |
| [`verify_api_compat.py`](verify_api_compat.py), [`api-compat.json`](api-compat.json), [`api-compat.txt`](api-compat.txt) | New regression and real-API chaos/expiry verification |
| [`api-compat-before.json`](api-compat-before.json), [`api-compat-before.txt`](api-compat-before.txt) | Preserve actual reproduction of the defect before fixing it |
| [`history_security.py`](history_security.py), [`history-security.json`](history-security.json), [`history-security.txt`](history-security.txt) | Reproducible read-only history and redacted security/privacy review |
| [`requirements-review.json`](requirements-review.json), this report, [`workflow.txt`](workflow.txt) | Complete per-requirement review and actual workflow transcript |

Unchanged original downloads, business constraints and functioning model/client
logic were preserved. Fresh execution can produce different temporary paths,
ports and retry logs without changing the validation verdicts.

## Actions the student must complete

1. Review and choose the intended design; personalize the explanations where
   appropriate and understand every YANG statement, test and sync operation.
2. Run the assignment experiments personally, observe the results, and record
   only what actually happened. Codex's real runs do not establish this step.
3. Perform practice Steps 0–7 and write personal notes under **Level 2**, using
   the supplied AI-generated worked examples only as study support. The
   assignment permits **Level 3**, with honest attribution and personal defense.
4. Keep the truthful missing-Week-7 explanation. Ask the lecturer how to handle
   unavailable prior coursework; do not invent it or its Git history.
5. Optionally review local retention of private checkpoint/reflog objects.
   This is not a public-submission privacy failure. No history rewrite or
   cleanup has been authorized or performed.
6. Submit [this exact GitHub folder](https://github.com/cheonglihua/wic2005-lab-portfolio/tree/main/week8)
   on Spectrum before the Week 9 class on **Friday, 11 December 2026**.

## Reproduce this review

From PowerShell at the repository root:

```powershell
.\week8\run_lab.ps1

docker run --rm --network none -e AUDIT_OUTPUT=/audit `
  -v "${PWD}/week8:/lab:ro" -v "${PWD}/week8/audit:/audit" -w /lab `
  wic2005-week8-yanglab python3 /lab/audit/independent_schema.py

docker run --rm --network none `
  -v "${PWD}/week8:/lab:ro" -v "${PWD}/week8/audit:/lab/audit" -w /lab `
  wic2005-week8-yanglab python3 audit/verify_api_compat.py

python .\week8\audit\history_security.py
```

These commands regenerate evidence and exercise only the disposable course API.
The history scanner is read-only with respect to Git and prints redacted paths,
counts and categories, not secret values.

## Complete requirement by requirement table

`PASS` means the named artifact or behavior has been verified within the stated
scope. `FAIL` records a found mismatch. `UNVERIFIED` means evidence or personal
action is unavailable; it is not silently treated as a pass. Potential deductions
are risks inferred from the published rubric, not an official penalty schedule.

At this report snapshot: **60 requirements**, **55 PASS**, **0 FAIL**, **5 UNVERIFIED**.

Publication was verified at commit `d2269b1`: clean working tree, matching local/remote HEAD, all **114** Week 8 blob hashes matching the public GitHub tree, and folder HTTP **200**. This report finalization changes documentation only.

### General

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| GEN-01 | Work in the netlab repository in a week8 folder. | The repository contains week8/ with the required module, client, intent, tests and evidence. | [`week8/README.md`](../README.md); [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/validate.py`](../validate.py); [`week8/sync.py`](../sync.py) | PASS | None identified from the reviewed implementation. | None. |
| GEN-02 | Download interfaces.json, example-vlans.yang, vlans-good.json, four vlans-bad-*.json, vlans-state.json and wifi-good.json for practice, plus validate.py and run_tests.sh for the assignment. | All 11 required Week 8 downloads are present as working copies and exact preserved originals. All 15 manifest entries including the four Week 7 dependencies were re-downloaded from official URLs on 2026-12-01 and each SHA-256 matched. | [`week8/DOWNLOADS.md`](../DOWNLOADS.md); [`week8/downloads.json`](../downloads.json); [`week8/upstream/week-08/`](../upstream/week-08); [`week8/upstream/week-07/`](../upstream/week-07) | PASS | None identified from the reviewed implementation. | None. |
| GEN-03 | Use personal NN and NNNN; never expose the full student ID. | Working intent uses suffix 4903 and 10.3.0.0/16; interfaces.json uses 10.3.*. Current source review found no need for IPv6 instances in this lab. | [`week8/intent.yaml`](../intent.yaml); [`week8/interfaces.json`](../interfaces.json); [`week8/wic2005-intent.yang`](../wic2005-intent.yang) | PASS | None identified from the reviewed implementation. | None. |
| GEN-04 | Submit the GitHub week8 folder link on Spectrum before the Week9 class, Fri 11 Dec 2026. | README gives https://github.com/cheonglihua/wic2005-lab-portfolio/tree/main/week8 and the correct deadline. Actual Spectrum submission is not observable. | [`week8/README.md`](../README.md) | UNVERIFIED | Administrative submission may be late/missing if the student does not submit; not a code defect. | Student must submit the folder link on Spectrum before 11December2026. |

### Continuity

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| CONT-01 | Copy the original Week 7 intent.yaml and sync.py; extend the client to validate first and remove its Python business-rule checks. | All local Git refs, reflogs and dangling commit/blob objects were searched. No original completed Week 7 sync.py or personalized intent was found; the student confirmed no other copy is available. README accurately explains the reconstructed Week 8 client and official starter provenance. API compatibility was independently tested, but historical extension of an original Week 7 submission cannot be proven. | [`week8/README.md`](../README.md); [`week8/sync.py`](../sync.py); [`week8/upstream/week-07/intent.yaml`](../upstream/week-07/intent.yaml); [`week8/audit/history-security.json`](history-security.json); [`week8/audit/api-compat.txt`](api-compat.txt) | UNVERIFIED | Lecturer discretion: historical continuity cannot be proven without the original work. | Retain the accurate explanation and obtain lecturer acceptance of the reconstructed API-compatible client if literal Week 7 continuity is required. Do not invent original coursework. |

### PracticeStep 0

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P0-01 | Run Python 3.12 with pyang, pyyaml and libyang3-tools; show versions and locate bundled IETF modules. | The fresh end-to-end workflow used Python 3.12, pyang 2.7.1 and yanglint 3.12.2; the IETF module-directory listing was added and executed. All 40 final practice assertions passed. | [`week8/Dockerfile`](../Dockerfile); [`week8/compose.yaml`](../compose.yaml); [`week8/record_practice.py`](../record_practice.py); [`week8/evidence/lab.txt`](../evidence/lab.txt); [`week8/evidence/environment.txt`](../evidence/environment.txt) | PASS | None identified in fresh execution and source review. | None. |

### PracticeStep1

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P1-01 | Generate and read the complete ietf-interfaces tree. | Practice runner generates the full real-model tree, not just the course excerpt. | [`week8/record_practice.py`](../record_practice.py); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |
| P1-02 | Note the list key and a path selecting one interface. | Notes identify key name and /interfaces/interface[name='eth1']. | [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified from the reviewed implementation. | None. |
| P1-03 | Find three writable nodes and three read-only nodes. | Notes give description/type/enabled and oper-status/if-index/statistics/in-octets. | [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified from the reviewed implementation. | None. |
| P1-04 | Find ethernetCsmacd in iana-if-type and explain deprecated interfaces-state. | Runner reads the actual IANA module; notes explain identityref, extension, and deprecated state subtree retained for old clients. | [`week8/record_practice.py`](../record_practice.py); [`week8/lab-notes.md`](../lab-notes.md); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |

### PracticeStep2

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P2-01 | Generate the ietf-ip augment tree and the combined IPv4 address subtree. | Practice runner executes both pyang tree queries. Notes explain module prefixes, presence container, choice and feature. | [`week8/record_practice.py`](../record_practice.py); [`week8/lab-notes.md`](../lab-notes.md); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |
| P2-02 | Write the prefix-length path and RESTCONF URL for personal 10.NN.1.1/24 on eth1. | Notes use10.3.1.1 and include both list keys, plus ietf-ip qualification at the module boundary. | [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified from the reviewed implementation. | None. |

### PracticeStep3

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P3-01 | Replace every10.7. in interfaces.json and validate it as configuration with interfaces, IP and IANA models. | Working interfaces.json is personalized; runner loads all three required modules with -tconfig. | [`week8/interfaces.json`](../interfaces.json); [`week8/record_practice.py`](../record_practice.py); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |
| P3-02 | Independently try prefix33, invalid interface identity, address octet300, and missing lo0 name; undo between tests and note first error/path. | Four independent scratch copies are generated from valid data. Notes tabulate the first diagnostic and data path. | [`week8/scratch/interfaces-prefix-33.json`](../scratch/interfaces-prefix-33.json); [`week8/scratch/interfaces-identity.json`](../scratch/interfaces-identity.json); [`week8/scratch/interfaces-address.json`](../scratch/interfaces-address.json); [`week8/scratch/interfaces-missing-name.json`](../scratch/interfaces-missing-name.json); [`week8/lab-notes.md`](../lab-notes.md); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |

### PracticeStep4

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P4-01 | Strict-check/draw example-vlans, validate the good data, reject all four bad files and identify the enforcing statement. | Runner performs all checks. Notes map each bad case to range/pattern/must/leafref and the original model line. | [`week8/example-vlans.yang`](../example-vlans.yang); [`week8/vlans-good.json`](../vlans-good.json); `week8/vlans-bad-*.json`; [`week8/lab-notes.md`](../lab-notes.md); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |

### PracticeStep5

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P5-01 | Create example-wifi with namespaceurn:example:wifi, prefixwf, dated revision, importexample-vlans prefixvl, wifi/network keyed byssid. | Both old and current WiFi modules implement the exact names and structure. Initial revision matches original creation date; later revision is the course evolution exercise. | [`week8/example-wifi.yang`](../example-wifi.yang); [`week8/old/example-wifi.yang`](../old/example-wifi.yang) | PASS | None identified from the reviewed implementation. | None. |
| P5-02 | Enforce SSID1..32, required existing VLAN, security open/wpa2/wpa3 defaultwpa3, passphrase8..63 required unlessopen, one-or-more bands2.4/5/6, hiddenboolean default false, read-only clientsuint32. | The WiFi model uses the stated length, leafref, enumeration/default, must, min-elements, boolean/default and configfalse statements. | [`week8/example-wifi.yang`](../example-wifi.yang); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |
| P5-03 | Strict-check the module, compare its initial tree, accept wifi-good, reject missing secured passphrase and nonexistent VLAN in wifi-bad-1/2. | The practice runner executes the old and new strict checks/tree, supplied good data and required bad fixtures. | [`week8/record_practice.py`](../record_practice.py); [`week8/wifi-good.json`](../wifi-good.json); [`week8/wifi-bad-1.json`](../wifi-bad-1.json); [`week8/wifi-bad-2.json`](../wifi-bad-2.json); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |

### PracticeStep6

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P6-01 | Compare vlans-state with and without -tconfig, and interfaces as complete device data. | Runner has all three commands; notes explain state exclusion and missing mandatory reported leaves. | [`week8/vlans-state.json`](../vlans-state.json); [`week8/interfaces.json`](../interfaces.json); [`week8/evidence/lab.txt`](../evidence/lab.txt); [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified in fresh execution and source review. | None. |
| P6-02 | Copy wifi-good to wifi-clients, addclients12, check as configuration and all-data; explain datastore. | Fixture adds12 to Cafe-Guest. Runner checks both modes; notes place desired config in candidate/running/intended and measured clients in operational. | [`week8/wifi-clients.json`](../wifi-clients.json); [`week8/record_practice.py`](../record_practice.py); [`week8/lab-notes.md`](../lab-notes.md); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |

### PracticeStep7

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| P7-01 | Preserve old WiFi model, add later revision and optional max-clientsuint16, show compatibility using -P. | Old version is preserved; current module adds optional max-clients and later revision. | [`week8/old/example-wifi.yang`](../old/example-wifi.yang); [`week8/example-wifi.yang`](../example-wifi.yang); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |
| P7-02 | Try mandatory passphrase, removal ofhidden, and narrowed passphrase12..63 independently; report which pyang misses. | Independent scratch modules retain real module compatibility. Runner checks all3 update verdicts and old/new instance regressions; notes explain the length-change blind spot. | [`week8/scratch/wifi-mandatory/example-wifi.yang`](../scratch/wifi-mandatory/example-wifi.yang); [`week8/scratch/wifi-removed/example-wifi.yang`](../scratch/wifi-removed/example-wifi.yang); [`week8/scratch/wifi-length/example-wifi.yang`](../scratch/wifi-length/example-wifi.yang); [`week8/record_practice.py`](../record_practice.py); [`week8/lab-notes.md`](../lab-notes.md); [`week8/evidence/lab.txt`](../evidence/lab.txt) | PASS | None identified in fresh execution and source review. | None. |

### PracticeWrapup

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| PW-01 | Explain identityref versus enumeration and IANA extension. | Notes explain derived identities can be added without editing ietf-interfaces. | [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified from the reviewed implementation. | None. |
| PW-02 | Explain why IP is an augment instead of part of generic interface model. | Notes explain protocol modularity and independent evolution. | [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified from the reviewed implementation. | None. |
| PW-03 | Explain missing state in interfaces.json and who supplies it. | Notes identify admin-status, oper-status, if-index, statistics/discontinuity-time and device ownership. | [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified from the reviewed implementation. | None. |
| PW-04 | Distinguish pyang schema checks from yanglint instance checks and explain why pyang cannot find data errors. | Notes distinguish the schema from actual supplied JSON values/references/constraints. | [`week8/lab-notes.md`](../lab-notes.md) | PASS | None identified from the reviewed implementation. | None. |
| PW-05 | Explain the breaking change missed by the update checker and a test that catches it. | Notes identify narrowed passphrase length and use old/new eight-character regression checks. | [`week8/lab-notes.md`](../lab-notes.md); [`week8/record_practice.py`](../record_practice.py) | PASS | None identified from the reviewed implementation. | None. |

### G1(25)

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| G1-01 | Module named wic2005-intent in week8/wic2005-intent.yang; pyang --strict must be clean. | Correct module/file names and strict-check command are present. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/evidence/model.txt`](../evidence/model.txt) | PASS | None identified in fresh execution and source review. | None. |
| G1-02 | At least 6 VLANs; unique IDs 2..4094. | VLAN list has min-elements 6, key id, uint16 range 2..4094; valid intent has 6 VLANs. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/intent.yaml`](../intent.yaml); [`week8/tests/`](../tests) | PASS | None identified in fresh execution and source review. | None. |
| G1-03 | Required VLAN names,1..32 letters/digits/-/_. | VLAN name uses mandatory true, length 1..32 and ASCII allowed-character pattern. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/tests/`](../tests) | PASS | None identified in fresh execution and source review. | None. |
| G1-04 | At least 4 ACL entries; every description required and unique. | ACL list min-elements 4 and key description; nonempty string descriptions; valid intent has 5 entries. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/intent.yaml`](../intent.yaml); [`week8/tests/`](../tests) | PASS | None identified in fresh execution and source review. | None. |
| G1-05 | Source/destination must be IPv4 prefixes with a prefix length, inside personal 10.NN.0.0/16. | Both leaves are mandatory owner-prefix: inet:ipv4-prefix plus10.3 pattern and lengths 16..32. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/intent.yaml`](../intent.yaml); [`week8/tests/`](../tests) | PASS | None identified in fresh execution and source review. | None. |
| G1-06 | At least one permit, one deny and one entry with a port. | Container has three count() must expressions. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/tests/bad-no-permit.yaml`](../tests/bad-no-permit.yaml); [`week8/tests/bad-no-deny.yaml`](../tests/bad-no-deny.yaml); [`week8/tests/bad-no-port.yaml`](../tests/bad-no-port.yaml) | PASS | None identified in fresh execution and source review. | None. |
| G1-07 | Protocol enum tcp/udp/icmp/any; omitted protocol means any. | Model enumeration and default any are present; one good ACL omitsprotocol. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/intent.yaml`](../intent.yaml); [`week8/tests/`](../tests) | PASS | None identified in fresh execution and source review. | None. |
| G1-08 | Port allowed only for TCP/UDP,1..65535. | Port uses when relative protocol tcp/udp and inet:port-number restricted 1..65535. | [`week8/wic2005-intent.yang`](../wic2005-intent.yang); [`week8/tests/`](../tests) | PASS | None identified in fresh execution and source review. | None. |

### G2(20)

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| G2-01 | Complete the downloaded validate.py to_json(), preserving wrong values; every business rule lives in YANG. | to_json wraps the full original mapping under wic2005-intent:intent without field filtering, type coercion, repaired values or business rules. | [`week8/validate.py`](../validate.py); [`week8/upstream/week-08/validate.py`](../upstream/week-08/validate.py); [`week8/evidence/independent.txt`](../evidence/independent.txt) | PASS | None identified in fresh execution and source review. | None. |
| G2-02 | Valid input succeeds; invalid input prints why and exits1. | Validator invokes yanglint-tconfig, returns its verdict/diagnostics, and CLI returns0/1. | [`week8/validate.py`](../validate.py); [`week8/evidence/model.txt`](../evidence/model.txt); [`week8/evidence/tests.txt`](../evidence/tests.txt) | PASS | None identified in fresh execution and source review. | None. |
| G2-03 | --emit-json must write even invalid intent. | Emit occurs before yanglint; regression retains the illegal VLAN 4095. | [`week8/validate.py`](../validate.py); [`week8/evidence/gate.txt`](../evidence/gate.txt); [`week8/evidence/bad-vlan-4095.json`](../evidence/bad-vlan-4095.json) | PASS | None identified in fresh execution and source review. | None. |
| G2-04 | sync.py calls validate() first; invalid intent has no plan and no API request, even missing credentials. | Validation occurs before credential lookup/client construction. Counting endpoint checks both credential modes. | [`week8/sync.py`](../sync.py); [`week8/record_evidence.py`](../record_evidence.py); [`week8/evidence/gate.txt`](../evidence/gate.txt) | PASS | None identified in fresh execution and source review. | None. |
| G2-05 | Install requests, supply credentials through environment; API and tools share network; ignore __pycache__. | Dockerfile installs requests; Compose joins the two services; sync reads LAB_API_URL/LAB_USERNAME/LAB_PASSWORD; .gitignore includes caches. | [`week8/Dockerfile`](../Dockerfile); [`week8/compose.yaml`](../compose.yaml); [`week8/sync.py`](../sync.py); [`.gitignore`](../../.gitignore) | PASS | None identified from the reviewed implementation. | None. |
| G2-06 | Retain prior Week 7 sync behavior while moving input business rules into the model. | Fresh tests verified read/plan/dry-run/apply/readback, exact convergence under the unchanged API chaos, no duplicate ACLs and a zero-write second run; a separate short-token-TTL run succeeded. A repeated-expiry defect was reproduced, fixed by allowing refreshes within the existing eight-attempt bound, and its deterministic regression passed. | [`week8/sync.py`](../sync.py); [`week8/evidence/sync.txt`](../evidence/sync.txt); [`week8/README.md`](../README.md); [`week8/audit/verify_api_compat.py`](verify_api_compat.py); [`week8/audit/api-compat-before.txt`](api-compat-before.txt); [`week8/audit/api-compat.txt`](api-compat.txt); [`week8/audit/api-compat.json`](api-compat.json) | PASS | None identified in fresh execution and source review. | None. |

### G3(20)

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| G3-01 | tests/good.yaml is the intent; at least 8 bad-*.yaml, each a copy breaking exactly one rule and named accordingly. | The submitted suite has 29 negative fixtures plus good.yaml and good-log.yaml. Fresh execution confirmed all 31 expected outcomes; source inspection checked isolated semantic changes. An independent suite also passed 96 newly generated direct-schema cases. | [`week8/tests/`](../tests); [`week8/intent.yaml`](../intent.yaml) | PASS | None identified from the reviewed implementation. | None. |
| G3-02 | Download run_tests.sh and save its expected accepted/rejected results as evidence/tests.txt. | Unmodified course runner is preserved and called by the evidence workflow; output is captured with command and exit status. | [`week8/run_tests.sh`](../run_tests.sh); [`week8/record_evidence.py`](../record_evidence.py); [`week8/evidence/tests.txt`](../evidence/tests.txt) | PASS | None identified in fresh execution and source review. | None. |
| G3-03 | Save gate.txt showing a bad dry-run with credentials and without credentials stopping at the model. | Evidence runner executes both modes against a counting HTTP sentinel, checks exit 1/no PLAN/no-login-error and asserts zero requests. | [`week8/record_evidence.py`](../record_evidence.py); [`week8/evidence/gate.txt`](../evidence/gate.txt) | PASS | None identified in fresh execution and source review. | None. |

### G4(10)

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| G4-01 | Preserve old/wic2005-intent.yang next to old/example-wifi.yang; submit revision 2 with a later revision and new optional field. | Both old modules exist; current intent module adds log boolean default false with 2026-12-01 revision over2026-11-30 initial version. | [`week8/old/wic2005-intent.yang`](../old/wic2005-intent.yang); [`week8/old/example-wifi.yang`](../old/example-wifi.yang); [`week8/wic2005-intent.yang`](../wic2005-intent.yang) | PASS | None identified in fresh execution and source review. | None. |
| G4-02 | Show compatible update using -P $M/ietf and a breaking scratch copy flagged; save both runs in evidence/update.txt. | Evidence runner runs the required import-aware check, prints COMPATIBLE, and verifies removal of VLAN name is rejected. Submitted current module remains compatible. | [`week8/record_evidence.py`](../record_evidence.py); [`week8/evidence/update.txt`](../evidence/update.txt); [`week8/scratch/wic2005-intent.yang`](../scratch/wic2005-intent.yang) | PASS | None identified in fresh execution and source review. | None. |

### G5(20)

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| G5-01 | Explain awkward/unexpressed constraints and their proper location; try host bits 10.NN.40.5/24 in model and API. | Answer explains syntax/ownership versus canonical subnet arithmetic and controller semantic checks; evidence runner tests both model and API. | [`week8/README.md`](../README.md); [`week8/record_evidence.py`](../record_evidence.py); [`week8/evidence/host-bits.txt`](../evidence/host-bits.txt) | PASS | None identified from the reviewed implementation. | None. |
| G5-02 | Explain a shared class model expressing addresses from the owner's block. | Answer proposes typed owner context and XPath prefix comparison while server authenticates ownership; preserves prefix-length containment. | [`week8/README.md`](../README.md) | PASS | None identified from the reviewed implementation. | None. |
| G5-03 | Name three Week 7API data items that would be config false. | Answer names reported device model, os_version and audit seq, which are observed/read-only in the provided API. The generated ACL id is an extra observation, not needed for the three. | [`week8/README.md`](../README.md); [`week8/upstream/week-07/labapi.py`](../upstream/week-07/labapi.py) | PASS | None identified from the reviewed implementation. | None. |
| G5-04 | Explain what model validation could add to a bad VLAN 422 response. | Answer identifies exact instance path, constraint/error-message/error-app-tag and client-side prevalidation; correctly notes the API must expose structured diagnostics. | [`week8/README.md`](../README.md); [`week8/upstream/week-07/labapi.py`](../upstream/week-07/labapi.py) | PASS | None identified from the reviewed implementation. | None. |
| G5-05 | Explain which G4 change breaks clients and why your revision does not. | Answer ties removed name to existing JSON/client contract; optional defaulted log remains compatible and unsupported old API projection is explicit. | [`week8/README.md`](../README.md); [`week8/sync.py`](../sync.py); [`week8/scratch/wic2005-intent.yang`](../scratch/wic2005-intent.yang) | PASS | None identified from the reviewed implementation. | None. |
| G5-06 | Classify measured RTT, mark it in YANG, and name the NMDA datastore. | Answer uses config false, rtt-ms and milliseconds and reads from operational; distinguishes configured threshold. | [`week8/README.md`](../README.md) | PASS | None identified from the reviewed implementation. | None. |

### AcademicPolicy

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| AI-01 | Declare AI tools and their roles under an AI use section in week8/README.md for the Level 3 (Open) assignment. | The README names ChatGPT/Codex and describes concept explanations, discussion of approaches, implementation, debugging, tests, writing assistance and actual Codex Docker execution. This is a concise, accurate declaration; personal review and defense remain separately unverified. | [`week8/README.md`](../README.md) | PASS | None identified from the reviewed implementation. | None. |
| AI-02 | Under Level 3, the design, runs and evidence must be the student's own; the student must explain and defend the work. | The actual recorded automated runs are real but do not prove the student performed or independently reviewed them. There is no confirmed student rerun, personal design endorsement or oral defense. | [`week8/README.md`](../README.md); [`week8/evidence/environment.txt`](../evidence/environment.txt) | UNVERIFIED | Academic-compliance consequences are lecturer-dependent and cannot be converted honestly to a fixed deduction. | Student must review/personalize the design and answers, perform actual runs and observations, and be able to explain the code/model/tests. Record only real personal work. |
| AI-03 | Practice Level 2 Limited: AI can explain concepts/errors/commands, but commands, outputs and write-up must be the student's own. | lab-notes explicitly labels AI-generated study examples and actualCodexexecution. That is honest study support, not evidence of the student completing the practice exercise. | [`week8/lab-notes.md`](../lab-notes.md); [`week8/record_practice.py`](../record_practice.py); [`week8/evidence/lab.txt`](../evidence/lab.txt) | UNVERIFIED | Practice-portfolio academic compliance cannot be marked complete from AI-generated worked examples. | Student must personally perform Steps 0-7, observe outputs and write their own explanations under Level 2; retain transparent attribution. |

### GitSecurity(5)

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| GIT-01 | Git history should show the work progressing. | The first four Week 8 topic/publication commits are genuine but occurred within 66 seconds and do not independently prove incremental implementation or student authorship. No fabricated or backdated history was introduced. The new audit and correction commits can record only real current work. | [`week8/README.md`](../README.md); [`week8/audit/history-security.json`](history-security.json); [`week8/audit/history-security.txt`](history-security.txt) | UNVERIFIED | Up to the relevant part of 5 marks is lecturer-dependent; cannot fabricate missing development evidence. | Preserve honest current history; add only genuine audit/fix commits without backdating; examine history/security audit. |
| GIT-02 | All required files tracked and pushed; no caches or credentials accidentally included. | At published commit d2269b1, the working tree was clean and origin/main matched HEAD. Public GitHub API verification compared all 114 Week8 file paths and Git blob hashes; all matched, and the folder returned HTTP 200. | [`.gitignore`](../../.gitignore); `git status --short`; `git ls-files week8`; `git ls-remote origin refs/heads/main` | PASS | None identified for the verified tracked and published file set. | None. Student still submits the folder URL on Spectrum. |

### Git security (5)

| ID | Official requirement summarized | Actual implementation | Evidence | Status | Potential deduction | Corrective action |
| --- | --- | --- | --- | --- | --- | --- |
| GIT-03 | Only the last four student-ID digits should appear in public work; historical commits also require privacy review. | The corrected reachability audit found zero full student-ID matches in the published main and week-02-ai-declaration branches and their origin refs, and zero in current HEAD/worktree files. Nine occurrences are confined to private refs/agents checkpoints; another 34 are retained only in reflog/dangling/unreferenced local objects. Reachability from all local refs must not be confused with public branch history. | [`week8/audit/history-security.json`](history-security.json); [`week8/audit/history-security.txt`](history-security.txt) | PASS | No public student-ID exposure or associated deduction was identified in the verified submission branches. | Keep private checkpoint refs and local Git metadata private. No public history rewrite is required for this finding; do not perform destructive cleanup merely to fix the earlier classification error. |
| GIT-04 | Do not commit personal passwords, API tokens, credentials or other secrets. | All 354 local blob objects across 127 commit objects were scanned, including reachable, reflog-only and dangling content. No recognizable personal secret or live token was found. Public course demo credentials were classified separately; their presence is expected in the original API and lab instructions. This scan is evidence, not a mathematical guarantee that no unknown-format secret exists. | `week8/audit/history-security.py`; [`week8/audit/history-security.json`](history-security.json); [`week8/audit/history-security.txt`](history-security.txt) | PASS | No secret-related deduction identified by the executed scan; historical full-ID privacy is assessed separately. | None for personal secrets identified in this audit. |
| GIT-05 | Exclude Python caches, local credentials, private keys, temporary files and unnecessary local environments from Git. | The original ignore file excluded Python caches only. During this audit it was expanded to cover local .env files, common credential/private-key files, .aws, virtual environments, pytest caches and disposable temporary/log files. Ignore probes passed; intentionally required JSON and text evidence remains trackable. | [`.gitignore`](../../.gitignore); [`week8/audit/history_security.py`](history_security.py); [`week8/audit/history-security.json`](history-security.json) | PASS | None after the correction. | Commit the verified ignore-file change with the final audit updates. |
