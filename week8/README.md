# Week 8 — Give your intent a schema

This submission puts a YANG model in front of a network API: invalid intent
stops before credentials, a plan, or an HTTP request. It uses owner suffix
`4903` and IPv4 block `10.3.0.0/16`.

The [assignment and lab instructions](https://firdaussahran.github.io/wic2005/weeks/week-08/#assignment--give-your-intent-a-schema)
specify **AI Level 3 (Open)** for the assignment and a deadline of **Friday,
11 December 2026**, before the Week 9 class. The required submission is this
[`week8/` GitHub folder](https://github.com/cheonglihua/wic2005-lab-portfolio/tree/main/week8),
submitted through Spectrum.

## Final rubric check

| Marking criterion | Weight | Verification |
| --- | --- | --- |
| Model and every required rule | 25% | Strict pyang check is clean; direct yanglint tests exercise the rules |
| Validation gate | 20% | Invalid intent stops before a plan or credentials; zero HTTP requests |
| Tests | 20% | 29 single-rule negative files and two positive files have the expected outcomes |
| Model evolution | 10% | Optional revision 2 is compatible; removed VLAN name is flagged |
| Explanations | 20% | All six G5 questions are answered below, including the measured host-bits result |
| Git history and no secrets | 5% | Topic commits record this work without backdating; download provenance and secret checks are included |

This is a technical verification against the published rubric, not a predicted
grade. The [Week 8 commit history](https://github.com/cheonglihua/wic2005-lab-portfolio/commits/main/week8)
records the actual additions and finalization; it does not recreate earlier
development history. Student understanding and ownership are still assessed.

## Files and downloads

All **11 required Week 8 files** were downloaded. Unmodified originals and
the four Week 7 dependency downloads are in [`upstream/`](upstream/).
[`DOWNLOADS.md`](DOWNLOADS.md) lists every source; [`downloads.json`](downloads.json)
records SHA-256 hashes. Only the last four ID digits are used in the new work.

| File | Purpose |
| --- | --- |
| [`intent.yaml`](intent.yaml) | Six VLANs and five ordered ACL entries |
| [`wic2005-intent.yang`](wic2005-intent.yang) | Submitted revision 2; all intent rules live here |
| [`validate.py`](validate.py) | Completed course starter; unchanged values wrapped as RFC 7951 JSON, then checked by yanglint |
| [`sync.py`](sync.py) | Validates first, then plans, applies and verifies the course API |
| [`tests/`](tests/) | Two positive and 29 isolated negative intents |
| [`run_tests.sh`](run_tests.sh) | Unmodified course test runner |
| [`old/wic2005-intent.yang`](old/wic2005-intent.yang) | Revision 1, before the optional logging leaf |
| [`scratch/wic2005-intent.yang`](scratch/wic2005-intent.yang) | Deliberate breaking change: remove VLAN `name` |
| [`evidence/`](evidence/) | Actual command outputs, diagnostics and API checks |
| [`record_evidence.py`](record_evidence.py) | Reproduces the assignment evidence with assertions |
| [`lab-notes.md`](lab-notes.md) | Worked practice-lab notes and Steps 1–7 results |
| [`record_practice.py`](record_practice.py) | Reproduces the practice-lab experiments |
| [`Dockerfile`](Dockerfile), [`compose.yaml`](compose.yaml) | Course Python image, YANG tools and isolated API dependency |

No Week 7 `sync.py` or completed Week 7 intent existed in this repository.
The new client implements the required Week 7 API behavior, and this Week 8
intent completes and personalizes the downloaded starter. This does not claim
that a Week 7 submission already existed.

## Reproduce the results

From PowerShell at the repository root, with Docker Desktop running:

```powershell
.\week8\run_lab.ps1
```

The script builds the tools, starts only this lab's two Compose services,
records both sets of evidence, and removes those containers afterward. It
resets the disposable course API's in-memory state. It uses the public demo
account already documented in the supplied `labapi.py`; no personal login
is needed. Evidence contains no bearer tokens.

To inspect individual commands interactively:

```powershell
docker compose -f week8/compose.yaml up -d --build
docker compose -f week8/compose.yaml exec yanglab bash
```

Inside the container:

```bash
pyang --strict wic2005-intent.yang
python3 validate.py intent.yaml --emit-json intent.json
sh run_tests.sh
python3 sync.py tests/bad-vlan-4095.yaml --dry-run
env -u LAB_USERNAME -u LAB_PASSWORD python3 sync.py tests/bad-vlan-4095.yaml --dry-run

# Course demonstration account, used only in this local lab.
export LAB_USERNAME=netops LAB_PASSWORD=netops-pass
python3 sync.py intent.yaml --dry-run
python3 sync.py intent.yaml
python3 sync.py intent.yaml
```

`sync.py` applies by default, as in the Week 7 interface. `--dry-run` still
authenticates and reads current state after successful validation; it sends
no configuration writes. `LAB_API_URL` or `--base-url` can select another API.
After leaving the shell, stop this lab with
`docker compose -f week8/compose.yaml down`.

## G1 — The model and design

The campus study hub separates staff, applications, guests, management,
sensors and shared services. VLAN IDs and IP subnet numbers are independent.

| VLAN | Name | Intended subnet |
| --- | --- | --- |
| 110 | staff | `10.3.10.0/24` |
| 120 | applications | `10.3.20.0/24` |
| 130 | guests | `10.3.30.0/24` |
| 140 | management | `10.3.40.0/24` |
| 150 | iot_sensors | `10.3.50.0/24` |
| 160 | shared-services | `10.3.60.0/24` |

The ACL denies guest SSH to management, permits staff HTTPS to the application
server, permits sensor DNS to the internal resolver, denies other guest access
to the campus block, and permits management ICMP to the application server.
The broader guest rule omits `protocol`, exercising the model's `any` default.
This is intended policy data; the practice API stores it without forwarding
packets or assigning these subnets to interfaces.

| Requirement | YANG enforcement |
| --- | --- |
| At least six VLANs, IDs 2–4094, no duplicate ID | `min-elements 6`, `uint16` range, list key `id` |
| Required VLAN names, 1–32 allowed characters | `mandatory`, `length`, `[A-Za-z0-9_-]+` pattern |
| At least four ACL entries | `min-elements 4` |
| Required, unique, nonempty descriptions | List key `description`, string length `1..max` |
| IPv4 prefixes only inside the owner's block | `inet:ipv4-prefix`, extra `10.3.*` pattern and prefix length 16–32 |
| Required action, source and destination | `mandatory`; action enumeration `permit`/`deny` |
| At least one permit, deny and port | Three container `must` expressions using `count()` |
| Protocol choices and omitted value | Enumeration `tcp`, `udp`, `icmp`, `any`; default `any` |
| Port only with TCP/UDP, 1–65535 | `when` plus restricted `inet:port-number` |

ACL `ordered-by user` preserves the submitted sequence. The owner suffix is
required and fixed to `4903`. The JSON has one top-level member,
`wic2005-intent:intent`; the original YAML node names and values are preserved.
For example, the first VLAN's ID is at
`/wic2005-intent:intent/vlans[id='110']/id`.

## G2–G3 — Validation and gate evidence

[`model.txt`](evidence/model.txt) shows a clean strict check and the generated
tree. [`tests.txt`](evidence/tests.txt) shows **31/31 expected outcomes**.
The negative files cover VLAN ranges, duplicate IDs, missing/invalid names,
both list minimums, descriptions, action/source/destination requirements,
address ownership and prefix syntax, permit/deny/port presence, protocol
choices, and port ranges and conditions. Each changes one semantic rule;
follow-on parser messages can result from the same invalid node.

[`independent.txt`](evidence/independent.txt) also checks every converted test
directly with yanglint, bypassing `validate()`, and asserts that `to_json()`
has preserved all values. [`gate.txt`](evidence/gate.txt) shows that the invalid
VLAN stops with and without credentials. A counting HTTP endpoint observes
**zero requests**, including authentication and reads, and no plan is printed.
The same file proves `--emit-json` writes the invalid VLAN `4095` unchanged.

[`sync.txt`](evidence/sync.txt) shows the valid dry-run makes zero configuration
writes, the first apply makes **14 writes**, and the second apply has an empty
plan with **zero additional writes**. System VLAN 1 is preserved. The client
rebuilds a changed ACL in order because the API has no update/move operation.
It uses bounded retries, token refresh and stable per-operation idempotency
keys for ACL creation. The recorded run exercised rate limiting.
This API supplies individual operations, so a multi-operation sync is not an
atomic transaction.

## G4 — Model revision

Revision 1 is dated `2026-11-30`. Revision 2 uses `2026-12-01`, the lab's
suggested later-date exercise; this is model metadata, not a claim that the
experiment was run on that future date. It adds optional ACL `log`, a boolean
defaulting to false. Original intent remains valid; `good-log.yaml` exercises
the new field. [`update.txt`](evidence/update.txt) records the compatible check
and pyang rejecting the scratch copy's removal of VLAN `name`.

The Week 7 API has no logging capability. `sync.py` therefore projects only
the API's supported ACL fields; validating `log: true` does not enable device
logging. Implementing that effect would require extending the server/client.

## G5 — Answers about this model

### 1. Which rules are difficult to express, and where do they belong?

All assignment rules are in YANG. The extra distinction between a syntactically
valid IPv4 prefix and a canonical network prefix needs more care.
[`host-bits.txt`](evidence/host-bits.txt) records `10.3.40.5/24`: the model accepts
it, but the unchanged API returns HTTP 422 because host bits are set. The
imported `ipv4-prefix` type and owner pattern check syntax, ownership and prefix
length; they do not perform strict IPv4 network arithmetic. An exhaustive
pattern/XPath implementation would be awkward. A shared semantic validation
library at the server boundary should check canonical prefixes; clients may
reuse it for early feedback. That check must run server-side because other
clients can bypass this gate. The translator must not silently repair it.

Whether a VLAN can actually be installed, whether the authenticated user owns
the resources, and whether an ACL blocks needed traffic also depend on device
capabilities, authorization or network context. Those checks belong in the
controller/device and policy analysis, alongside the reusable schema rules.

### 2. How could a shared class model express the owner's block?

Replace the hard-coded suffix/pattern with an owner context, for example a
required `owner-nn` leaf restricted to 0–99 and a four-digit owner suffix.
Keep `inet:ipv4-prefix` for syntax and a prefix-length restriction of at least
16. A `must` expression can compare each address's start with
`concat('10.', /wi:intent/wi:owner-nn, '.')`; the leaf's numeric type avoids
leading-zero ambiguity. A shared prefix typedef/server function can handle
network containment more generally. The server must derive or verify owner
context against the authenticated account, so a caller cannot claim another
student's block just by changing the owner leaf.

### 3. Which three API data items would be `config false`?

The read-only device inventory's reported `model`, reported `os_version`, and
the lab audit's recorded `seq` would be `config false`: the client observes
them instead of setting them. The API's generated ACL `id` is also assigned by
the server, unlike the description used as the intent model's key. VLAN names
and the intended ACL match/action fields are configuration.

### 4. What could a model-backed 422 tell the client?

The current API supplies an unstructured `error` string. A schema-aware error
could identify the exact instance path, failing range/mandatory/must/when
constraint, and the model's `error-message` or an `error-app-tag`. For an invalid
VLAN it could point to the ID leaf and the allowed range `2..4094`, rather
than requiring clients to interpret prose. Merely using YANG does not choose
the HTTP error representation: the server must expose those diagnostics in
its protocol's error format. The model can also be obtained ahead of time so
clients can reject the same error locally.

### 5. Which G4 change breaks clients, and why is revision 2 safe?

The scratch model removes VLAN `name`. This client's translator preserves that
field, so its existing intent would contain an unknown node and fail validation.
A client that reads or sends VLAN names also loses its contract. pyang flags
the removed leaf. Revision 2 instead adds an optional `log` leaf with a default;
existing clients omit it and existing documents remain valid. An older server
still needs capability/revision negotiation before a new client sends a new
field. This client's old-API projection explicitly excludes it.

### 6. Where does measured round-trip time belong?

A measured RTT is operational state. Add, for example, `rtt-ms` with
`config false`, a suitable numeric type and `units "milliseconds"`, supplied
by the device or measurement system. Read it from NMDA's `<operational>`
datastore. It does not belong in desired intent or `<candidate>`, `<running>`
or `<intended>` configuration. A separately configured RTT threshold would
be configuration.

## AI use

**Declared level: Level 3 (Open), for the Week 8 assignment.**

**Tool:** OpenAI ChatGPT / Codex, including collaborating Codex agents.
AI read the supplied instructions, downloaded the course files, proposed the
campus-hub design, drafted the YANG modules, completed the converter, wrote
the API sync client, generated test mutations and evidence runners, and
drafted these explanations. Codex executed the commands against real local
Docker containers and checked their outcomes. The evidence is actual tool
output, not invented examples. Unchanged course starters are attributed in
the download manifest.

These files do **not** claim that the student personally designed, reviewed
or ran work performed by Codex. Before submission, the student must review
and personalize the design and answers, rerun the experiments themselves,
and be able to explain and defend every part under the
[course AI-use policy](https://firdaussahran.github.io/wic2005/#ai-use).
The separately labelled practice notes are AI-generated worked examples;
the course specifies Level 2 (Limited) for in-class exercises, so they are
study support rather than a declaration of the student's own in-class work.
Codex also committed and published the files to the existing portfolio after
the final audit. The topic commits record actual changes from this work;
they are not backdated and do not claim a student's manual development history.
Submit the published folder URL through Spectrum after completing the
student review and rerun described above.
