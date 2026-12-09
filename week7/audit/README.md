# Final Week 7 requirements audit

Checked on **10 December 2026 (Asia/Kuala_Lumpur)** against the instructor's
[current Week 7 lab and assignment](https://firdaussahran.github.io/wic2005/weeks/week-07/#tab-lab)
and its [source page](https://github.com/firdaussahran/wic2005/blob/main/weeks/week-07/index.html).
The source was unchanged from the initial requirements review.

**Result: all published technical requirements are covered and the final
two-container execution passed. No unresolved implementation or test failure
was found.** This records technical compliance, not a mark awarded by the
instructor. Explanation quality, personal understanding, timing and Spectrum
submission remain matters for the student and instructor.

## Published marking criteria

| Criterion | Weight | Checked evidence |
| --- | --- | --- |
| Personalized intent | 10% | Suffix `4903` from three earlier weeks; six valid unique VLANs; five ordered ACL entries inside `10.3.0.0/16`, with permit, deny and TCP/UDP ports |
| Convergence | 20% | Fresh API reaches exactly the intent; VLAN 1 retained; 12 actual writes; no duplicate ACL entries |
| Idempotent second run | 15% | Empty plan; complete audit unchanged; no new writes while chaos remains enabled |
| Chaos and expiry | 20% | Actual response loss 0.3, 503 probability 0.2 and rate limiting; actual 401 recovery with TTL 3/rate 2; safe keyed POST retries |
| Evidence | 10% | All four exact E3 filenames plus all five required practice transcripts, Docker network inspection, actual curl status tests and full site pagination |
| Explanations | 20% | All five practice questions and all five E4 questions answered using this code and actual measurements; AI use declared |
| Git history and secrets | 5% | Authentic implementation, execution, explanation and final-review commits; all new paths under `week7/`; no detected issued tokens or personal secrets |

Weights reproduce the published rubric; they are not a predicted score.

## Exact Docker setup and evidence

[`docker-run.txt`](docker-run.txt) records the complete final invocation of
[`run_lab.ps1`](../run_lab.ps1). The client executes every required phase
against the separate API service through `http://api:8000` on `apilab`.
[`record_docker.py`](../record_docker.py) recreates the API container between
independent experiments using the unmodified uploaded server:

| Phase | Token TTL / rate | Outcome |
| --- | --- | --- |
| Practice Steps 1–5 and 7 | 600 seconds / 5 per second | Every required status, naive duplication, safe keyed replay, 203-device inventory, all 51 KL-HQ devices through curl |
| Practice expiry | 5 seconds / 2 per second | All 203 devices; two actual 401 refreshes |
| Assignment dry run | 600 seconds / 5 per second, fresh API | 12 planned changes; zero audit writes |
| Assignment apply | 600 seconds / 5 per second, fresh API | Required chaos active; exact state; 12 writes |
| Assignment second run | Same API process as apply | Same chaos; empty plan; zero additional writes |
| Assignment expiry | 3 seconds / 2 per second, fresh API | Two actual 401 refreshes; exact state; 12 writes |

Keeping the same apply process for the second run is necessary to test an
already converged state. Restarting it would discard the state and invalidate
the intended second-run check. Every independent experiment uses a fresh API.

The final evidence uses separate containers throughout. Earlier loopback
experiments remain visible in Git history; they have been replaced in the
required named transcripts. Optional native recorder mode is still available.

## Independent checks

[`independent-client-review.json`](independent-client-review.json) preserves
the actual outputs and executed assertions from an additional reviewer:

- Fresh convergence followed by a write-free repeat.
- Repair of renamed, missing and extra VLANs, reversed ACL order and two
  duplicate ACL entries; the repair made 15 writes, then the repeat made zero.
- Switching intents and restoring the original while old idempotency results
  remain cached, checking that fresh logical operations use fresh keys.
- Viewer access failing with 403 and zero configuration writes.
- Real short-token expiry and two separate unseeded chaos trials, each
  converging in 12 writes with zero additional writes on repetition.
- Six supplementary inventory and retry-safe branch tests. These controlled
  tests supplement live results; they are not presented as live fault evidence.

The 13 core regression tests pass separately in the pinned Python 3.12 Docker
environment. Uploaded `labapi.py` and `retry_naive.py` retain their original
SHA-256 hashes listed in [`SOURCES.md`](../SOURCES.md).

The history/security review checked every Week 7 file version in the first
three commits and scanned the final changes again before publication. The
only committed demonstration password fixtures are in the unchanged supplied
server. Issued tokens and authored-client credential values were not found.

## Remaining limits

The API has no transaction or revision-precondition mechanism: this client
assumes one writer, and ACL replacement is sequential. Sustained faults can
exhaust bounded retries and cause an explicit failure. Neither behavior is
presented as a production-grade guarantee beyond the lab API's capabilities.

The course deadline was 27 November 2026; this work was completed afterward.
The student must review and be able to defend the AI-assisted work and submit
the [main-branch Week 7 folder](https://github.com/cheonglihua/wic2005-lab-portfolio/tree/main/week7)
through Spectrum if accepted. No submission or guaranteed full mark is claimed.
