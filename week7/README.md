# Week 7 — Make the API match the intent

This lab uses the supplied REST API to manage a campus study hub: six VLANs
and five ordered ACL entries. The student suffix is `4903`, as recorded in
the earlier [Week 2](../week-02/README.md), [Week 3](../week-03/README.md) and
[Week 6](../week-06/README.md) work. Therefore `NN = 3`, the address block is
`10.3.0.0/16`, and the API generates `200 + 3 = 203` devices.

The [course lab and assignment](https://firdaussahran.github.io/wic2005/weeks/week-07/#tab-lab)
are the requirements for this folder. The recorded checks use real HTTP and
the unmodified supplied `labapi.py`. No mocked response is presented as lab
evidence. The separate unit tests deliberately simulate failures to check
specific client safety properties.

## Files and evidence

| File | Purpose |
| --- | --- |
| [`intent.yaml`](intent.yaml) | Whole desired state, personalized to suffix `4903` |
| [`sync.py`](sync.py) | Validate, read, plan, apply safely, then read back and verify |
| [`inventory.py`](inventory.py) | Completed starter: pagination, retries, token refresh and request counting |
| [`retry_safe.py`](retry_safe.py) | One keyed ACL append per invocation, including when its response is lost |
| [`labapi.py`](labapi.py), [`retry_naive.py`](retry_naive.py) | Unmodified supplied API and unsafe comparison client |
| [`devices.json`](devices.json) | Actual 203-device inventory |
| [`lab7/`](lab7/) | Practice-lab network, status, audit, inventory, expiry and OpenAPI transcripts |
| [`evidence/`](evidence/) | Assignment dry-run, apply, second-run, expiry and cross-container checks |
| [`record_evidence.py`](record_evidence.py) | Reproduce the practice and assignment HTTP experiments with assertions |
| [`record_docker.py`](record_docker.py) | Restart the separate API service and record every required phase through the client container |
| [`check_network.py`](check_network.py) | Additional check from the client container to the API container |
| [`test_sync.py`](test_sync.py) | Focused regression tests for validation, planning and retry safety |
| [`audit/`](audit/) | Final rubric audit, complete Docker rerun and independent live client checks |
| [`Dockerfile`](Dockerfile), [`compose.yaml`](compose.yaml), [`requirements.txt`](requirements.txt) | Reproducible Python client and separate API service |

The run was recorded on **10 December 2026, Malaysia time**; transcript
timestamps use UTC and therefore begin on 9 December. The Docker client and
API used Python 3.12.16 on Linux under WSL2. All required practice-lab and
assignment transcripts now use the client container talking to the separate
API service at `http://api:8000` through Docker DNS. The API service is
recreated fresh for each independent experiment, with the required token
TTL and rate. Apply and second run intentionally share one process and state.
[`evidence/network-sync.txt`](evidence/network-sync.txt) provides an additional
cross-container check. The optional native recorder mode uses loopback
subprocesses for convenience; the submitted primary transcripts use Docker.

## Intent and measured result

The file is authoritative: unmanaged VLANs and ACL entries must disappear,
except for API-owned VLAN 1. This design keeps staff, applications, guests,
administration, sensors and shared services in separate VLANs.

| VLAN | Name | Change from a fresh API |
| --- | --- | --- |
| 10 | `staff` | Rename `users` |
| 20 | `applications` | Rename `servers` |
| 30 | `guests` | Create |
| 40 | `management` | Create |
| 50 | `iot_sensors` | Create |
| 60 | `shared-services` | Create |

VLAN 99 (`old-guest`) is deleted; VLAN 1 (`default`) remains. The ACL has this
order, which the client preserves when comparing and rebuilding it:

| Order | Action | Source | Destination | Protocol / port | Description |
| --- | --- | --- | --- | --- | --- |
| 1 | deny | `10.3.30.0/24` | `10.3.40.0/24` | TCP / 22 | `guests-no-admin-ssh` |
| 2 | permit | `10.3.10.0/24` | `10.3.20.10/32` | TCP / 443 | `staff-app-https` |
| 3 | permit | `10.3.50.0/24` | `10.3.60.53/32` | UDP / 53 | `sensors-internal-dns` |
| 4 | permit | `10.3.40.0/24` | `10.3.20.10/32` | ICMP | `management-app-ping` |
| 5 | deny | `10.3.30.0/24` | `10.3.0.0/16` | any | `guests-no-campus` |

The specific rules precede the broader guest denial. This API stores ACL
configuration; it does not forward packets or demonstrate traffic enforcement.

| Required check | Recorded result |
| --- | --- |
| [`dry-run.txt`](evidence/dry-run.txt) | 12 planned changes; 3 HTTP requests; audit has **0 writes** |
| [`apply.txt`](evidence/apply.txt) | Response-loss probability 0.3 and 503 probability 0.2; 30 HTTP requests; exact desired state and **12 writes**, without duplicate ACL entries |
| [`second-run.txt`](evidence/second-run.txt) | Same state, chaos still on; empty plan; 6 HTTP requests; complete audit unchanged at **12 writes** |
| [`expiry.txt`](evidence/expiry.txt) | Fresh API with token TTL 3 seconds and rate 2; actual 401s, reauthentication, convergence; 28 HTTP requests and **12 writes** |
| [`network-sync.txt`](evidence/network-sync.txt) | Separate Docker API service: dry run writes 0, apply writes 12, second run writes 0; exact state and no duplicate ACL entries |

Twelve writes comprise two VLAN renames, four VLAN creations, one VLAN
deletion and five ACL appends. Request totals include authentication and
retries, so they exceed configuration writes. Random fault sequences vary
between runs; the checked properties are the final state, audit and absence
of extra writes, rather than a fixed retry count.

## Reproduce

Install Python 3 on the host and start Docker Desktop. Use the public
demonstration accounts defined in the supplied `labapi.py`.
Set `LAB_USERNAME`, `LAB_PASSWORD` and `LAB_VIEWER_PASSWORD` in the current
shell. Do not put their values into an intent file or commit a credential file.
For example, PowerShell can prompt without echoing the passwords:

```powershell
$env:LAB_USERNAME = Read-Host 'Lab read-write username'
$env:LAB_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Lab read-write password' -AsSecureString)).Password
$env:LAB_VIEWER_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Lab viewer password' -AsSecureString)).Password
.\week7\run_lab.ps1
```

From the repository root, the equivalent individual Docker steps are:

```powershell
docker compose -f week7/compose.yaml up -d --build
docker network inspect apilab
python week7/record_docker.py
docker compose -f week7/compose.yaml exec -T -e LAB_USERNAME -e LAB_PASSWORD client python3 check_network.py
docker compose -f week7/compose.yaml exec -T client python3 -m unittest -v test_sync
docker compose -f week7/compose.yaml down
```

The Docker recorder recreates the API container between independent
experiments and executes the HTTP recorder inside the client container.
`check_network.py` resets the Compose API's in-memory state.
Run them against this lab environment. `compose.yaml` does not publish the
API port onto the host.

To run only the core experiments without Docker, after setting the same
credential variables:

```powershell
cd week7
python -m pip install -r requirements.txt
python record_evidence.py
python -m unittest -v test_sync
```

That records real local HTTP behavior; it does not reproduce the Docker
network check. For interactive use inside the client container, export the
same credential variables, then run the required interface:

```bash
python3 sync.py intent.yaml --dry-run
python3 sync.py intent.yaml
```

`LAB_API_URL` defaults to `http://api:8000`. The optional native recorder
sets it to each temporary API's loopback address. An invalid intent exits before
authentication or any HTTP request. An unrecoverable HTTP error or exhausted
retry budget exits with an error; a partially applied plan is not described
as successful.

## Practice-lab answers

### 1. What does `docker network inspect apilab` show?

[`lab7/network.txt`](lab7/network.txt) records a Docker network using the
`bridge` driver, subnet `172.19.0.0/16` and gateway `172.19.0.1`. The API
container has `172.19.0.2/16` and the client has `172.19.0.3/16`; both have
separate endpoint IDs and MAC addresses. The client resolves `api` to
`172.19.0.2` and receives HTTP 200 from `http://api:8000/api/v1/`.

As in Week 6, each container has its own network namespace. A veth pair
connects each container's interface to the host-side Linux bridge, which
switches Ethernet frames between the endpoints. Docker creates these pieces
and provides DNS for service names on the user-defined network. The Docker
transport subnet is separate from the simulated devices' `10.3.0.0/16`
management addresses.

### 2. What should a client do after each status code?

[`lab7/status.txt`](lab7/status.txt) records all six deliberate Step 2 errors,
plus the unauthenticated request, authenticated read and rate-limit burst.
The response body format is identified by `Content-Type: application/json`.

| Status | Observed cause | Next action |
| --- | --- | --- |
| 400 | Broken JSON in VLAN POST | Fix the JSON; never automatically retry the unchanged request |
| 403 | Viewer tried a VLAN PUT | Use an account authorized to write; never retry with the same insufficient permissions |
| 404 | Read missing VLAN 77 | Check the resource ID; never keep retrying that unchanged read. For DELETE, an already absent resource satisfies the requested end state |
| 405 | POST to one VLAN | Read `Allow` and choose a supported method; never retry the same method unchanged |
| 409 | POST tried to create existing VLAN 10 | Read current state and use an appropriate update such as PUT; do not blindly repeat the conflicting create |
| 422 | VLAN ID 5000 | Correct the invalid input; never retry the unchanged request |
| 429 | More requests than the token's allowance | Wait at least `Retry-After`, then retry a safe operation |
| 401 | Missing or expired token | Authenticate or refresh, then resend the same request within a bounded budget; stop if authentication itself is rejected |
| 503 | Deliberate transient server failure | Back off with jitter and retry only an idempotent operation or a keyed ACL POST |

The recorded ten-GET burst produced five 200s followed by five 429s. A lost
response is ambiguous: the operation may already have happened, so an
unkeyed append must not simply be resent.

### 3. Why did the naive script duplicate entries, and why choose one key first?

The server applies an ACL POST before deliberately dropping its response.
`retry_naive.py` treats that lost response as a reason to append again, and
the API allocates a different entry ID. In
[`lab7/audit-step4.txt`](lab7/audit-step4.txt), the first naive invocation
created two entries and the second created one: three applied changes for
two intended additions.

`retry_safe.py` chooses a UUID once before the first attempt and freezes the
JSON bytes. Every retry sends that same `Idempotency-Key` and body. The API
returns the cached first result with `Idempotent-Replayed: true`, rather than
appending again. The three recorded safe invocations each caused exactly
one audit change while response loss remained enabled. A new key on each
attempt would make every retry look like a new operation and recreate the
duplicates. A new invocation deliberately represents a new append; this
small demonstration script is not a convergence tool.

[`lab7/audit-step3.txt`](lab7/audit-step3.txt) also shows why idempotency is
about effects rather than identical status codes: repeated PUT returned
201 then 200, and DELETE returned 204 then 404, while the final state was
the same as after one operation. Two unkeyed POSTs created two entries;
the keyed pair created only one.

### 4. How many inventory requests were needed, and why more than pages?

At `limit=10`, 203 devices require 21 data pages. In
[`lab7/inventory.txt`](lab7/inventory.txt), `inventory.py` sent **29 HTTP
requests**: 21 successful data requests, one login, six 503 retries and
one 429 retry. It followed each opaque `next` URL and checked the first
response's `X-Total-Count` against the final count. The output contains 203
unique names on the correct address block: KL HQ 51, PJ DC 51, Penang 51
and Johor 50.

With TTL 5 seconds and rate 2, [`lab7/expiry.txt`](lab7/expiry.txt) records
**36 requests**: 21 successful page requests, three logins, ten 429s and
two expired-token 401s. Both 401s triggered login and a retry of the same
page; the client still fetched all 203 devices. Every sent login and retry
is counted, rather than reporting only successful pages.

### 5. What did the OpenAPI document reveal?

[`lab7/openapi.txt`](lab7/openapi.txt) records the live documentation and a
site-filtered request made with curl. The maximum device `limit` is **50**;
an individual ACL entry supports **GET and DELETE**, without PUT or PATCH.
Reusing an idempotency key with a different body returns **422**.

The useful additional feature is `site`: for example,
`/api/v1/devices?site=kl-hq&limit=50` filters to KL HQ. Its recorded first
page contains 50 devices, while `X-Total-Count` is 51 and `next` carries the
same site filter. The recorded curl exercise follows that link, fetches the
remaining device and verifies all 51 unique KL-HQ devices. Increasing the
limit does not make that 51st device disappear.

## Assignment E4 answers

### 1. How does `sync.py` decide what to change?

It first validates the entire YAML: a quoted four-digit suffix, at least six
unique VLAN IDs in 2–4094 with valid names, and at least four ACL entries
within the suffix's IPv4 block, including permit, deny and a TCP/UDP port.
It then logs in and reads both current collections before planning writes.

VLANs are compared by ID and name. VLAN 30 is missing initially, so the
plan contains `PUT /api/v1/vlans/30` with `guests`. VLAN 10 exists as
`users`, so PUT changes it to `staff`; VLAN 99 exists only in current state,
so DELETE removes it. The plan always excludes VLAN 1 from pruning.

For ACLs, it compares the ordered semantic fields, excludes server-assigned
IDs, and supplies the API defaults for absent protocol, port and description.
On a fresh server the ACL is empty, so it appends the five intent rules in
order. The first append denies guest SSH to `10.3.40.0/24`. If an existing
ACL differs in content, multiplicity or order, the client deletes its entries
and recreates the declared sequence, because this API has no ACL update or
move operation. Finally it reads both collections back and uses the same
comparison to verify an empty remaining plan.

### 2. Why is each kind of request safe to retry?

GET only reads. PUT sets a named VLAN to the same complete desired value.
DELETE leaves a resource absent; a later 404 is accepted as that end state.
ACL POST is retried only with its operation's fixed key and exact serialized
body, so the API can replay the result without adding another entry.

Login POST is separately retryable here: it issues an ephemeral token and
does not modify VLANs or ACLs. If a login response is lost, another login
may issue an additional token, but configuration is unchanged. A 401 on an
authenticated request triggers login again and repeats that same operation.
The key survives refresh and retries.

`Api.request()` permits at most eight attempts for an operation, waits at
least `Retry-After` on 429/503, and uses exponential backoff capped at eight
seconds plus jitter for transient failures. It does not retry an ambiguous
unkeyed configuration POST or unchanged permanent errors such as 403/422.
`Connection: close` avoids reusing a connection on which the teaching server
rejected a write before consuming its body. The inventory client has its
own six-attempt budget, following the supplied starter's requirement.

### 3. How did PUT versus POST affect the design and keys?

VLAN IDs give PUT a stable resource URL, so the same desired replacement
can be sent again safely. An ACL append instead receives a fresh ID from
the server; repeating it without a key creates another rule. Each planned
append gets its own UUID before application, and retries reuse that key
and the same JSON serialization.

A new key for every attempt would duplicate a rule after a lost reply. One
key for all changes would either replay the wrong first result or produce
422 when a different body arrived. Reusing keys across later runs is also
unsafe: this API retains key results even when the corresponding entry was
deleted, so a later rebuild could replay an old result without recreating
the missing rule. New planned logical operations get new keys. If state
already matches on a second run, there are no ACL appends and no writes.

### 4. What if two people run different intents simultaneously?

Each client plans from a snapshot that may become stale. Their VLAN updates
could overwrite each other, and their ACL delete-and-append sequences could
interleave. The server's per-request lock does not make an entire plan
atomic. A final read can detect a mismatch, but cannot prevent another
client from changing state immediately afterward.

Safe shared operation needs server support, such as a configuration revision
or ETag with `If-Match`, a transaction that applies the full intended state
atomically, or a server-enforced lock/lease covering read, apply and commit.
This client is for one writer against the disposable lab API. Rebuilding an
ACL is sequential and exposes intermediate state; it is not an atomic
production ACL replacement.

### 5. Where are credentials, and how were secrets kept out of the work?

The clients read `LAB_USERNAME`, `LAB_PASSWORD` or `LAB_API_TOKEN` from the
process environment. Issued tokens stay in memory and are sent in the
Authorization header. They are not written into source, intent, device
output or plans. The recorder redacts bearer-token patterns and the supplied
password values before saving subprocess output; curl receives its token
configuration over standard input rather than recording the value in the
transcript. Credential files and temporary environments are ignored by Git.

The supplied, unchanged `labapi.py` contains the instructor's public demo
account fixtures by design. Those built-in fixtures are the source of the
expected demonstration passwords, rather than personal credentials. Keeping
that supplied server does not mean no password-shaped text exists anywhere
in the repository. The requirement for the authored clients is that no
issued bearer token or credential value is embedded or committed there.

## Verification limits and remaining work

The real HTTP checks demonstrate the recorded state transitions, rate
limits, random response loss, 503 recovery and actual token refresh.
Thirteen focused regression tests also pass, covering invalid intent before
network access, dry-run behavior, ACL ordering and duplicate removal,
stable keys through lost responses and 401s, DELETE replay, retry bounds
and rejection of foreign pagination origins. Unit tests are supplementary
and are not substituted for the real server transcripts.

The [final audit](audit/README.md) adds an independent real-server review of
drift repair, ACL order and duplicate removal, retained idempotency caches,
read-only access and two additional random chaos trials. Six supplementary
inventory and safe-retry branch tests also pass. The exact executed
assertions and outputs are preserved with that review.

The recorded checks do not prove packet enforcement, concurrent-writer
safety or completion of a Spectrum submission. This folder was completed
after the course page's 27 November 2026 deadline. The student still needs
to review and be able to explain the work, and submit the required GitHub
folder link through Spectrum if accepted. No grade or personal understanding
is inferred from passing automated checks.

## AI use

**Level 3 (Open): ChatGPT / Codex was used.** It read the course requirements
and supplied attachments, inspected the repository to derive suffix `4903`,
personalized the intent, completed the inventory client, wrote the safe
retry demonstration, adapted the existing Week 8 API client into this
Week 7 `sync.py`, and wrote the evidence recorder, regression tests and this
explanation. Codex executed the local tests and Docker experiments and
recorded their actual outputs. AI assistance included code and prose, not
only proofreading.

The repository had a Week 8 implementation but no completed Week 7 folder
when this work began. Reusing that later client is declared explicitly;
this does not recreate an earlier Week 7 submission or claim the student
personally carried out the new experiments. The supplied server and naive
client remain unchanged, and no prior weeks are modified by this addition.
