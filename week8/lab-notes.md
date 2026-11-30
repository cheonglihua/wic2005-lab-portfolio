# Week 8 practice lab: models, data and state

These are **AI-generated worked examples for study**. The course permits
**Level 3 (Open)** for the assignment, while in-class exercises use
**Level 2 (Limited)**. Codex wrote the Wi-Fi model, generated the deliberate
mistakes and ran the commands in Docker. The transcript is real tool output,
not a claim that the student manually executed the steps. These notes are
not a declaration of the student's own in-class work; the student should
perform those exercises and write their own explanations under Level 2.

The practice uses student suffix `4903`, so the address block is `10.3.0.0/16`.
The downloaded `interfaces.json` has been customised to `10.3.1.1/24` on `eth1`
and `10.3.255.1/32` on `lo0`. Unmodified downloads remain in
[`upstream/week-08/`](upstream/week-08/).

## Reproduce the evidence

From PowerShell at the repository root, after the lab containers are running:

```powershell
docker compose -f week8/compose.yaml exec -T yanglab python3 record_practice.py
```

[`record_practice.py`](record_practice.py) captures every command, its actual
output and exit code in [`evidence/lab.txt`](evidence/lab.txt), and records
structured results in [`evidence/lab-results.json`](evidence/lab-results.json).
All **40 assertions passed** with `pyang 2.7.1` and `yanglint 3.12.2`.
The deliberate failures are successful experiments: the runner checks that
those commands reject their input. Scratch fixtures are generated separately,
so every mistake starts from the original valid data.

## Step 1: read the interface model

The `interface` list is keyed by `name`. A single interface is selected with
`/interfaces/interface[name='eth1']`; including its module gives
`/ietf-interfaces:interfaces/interface[name='eth1']`.

Three configurable leaves (`rw`) are `description`, `type` and `enabled`.
Three reported state leaves (`ro`) are `oper-status`, `if-index` and
`statistics/in-octets`. Configuration expresses what the operator wants;
state reports what the device sees and measures. The deprecated
`interfaces-state` subtree is retained for older clients; NMDA uses a common
tree with different datastores instead.

The type leaf is an `identityref` based on `ietf-interfaces:interface-type`.
`iana-if-type` derives identities such as `ethernetCsmacd` from that base.
This is extensible: IANA can add another interface-type identity in its module
without editing the type enumeration inside `ietf-interfaces`.

## Step 2: augment and paths

`ietf-ip` augments an interface with IPv4 and IPv6 configuration. This keeps the
general interface model usable for interfaces with different protocol families,
and lets IP-specific configuration evolve independently. The tree prefixes
its added nodes with `ip:`. `ipv4!` is a presence container; the address list is
keyed by `ip`; its subnet choice allows a prefix length or a netmask.

The lecture-style path for this configuration is:

```text
/interfaces/interface[name='eth1']/ipv4/address[ip='10.3.1.1']/prefix-length
```

With module qualifications at boundaries:

```text
/ietf-interfaces:interfaces/interface[name='eth1']/ietf-ip:ipv4/address[ip='10.3.1.1']/prefix-length
```

The RESTCONF URL is:

```text
/restconf/data/ietf-interfaces:interfaces/interface=eth1/ietf-ip:ipv4/address=10.3.1.1/prefix-length
```

## Step 3: validate interface data

The personalised `interfaces.json` passes configuration validation. Each of
the four single-mistake copies fails. The first error gives the root cause;
later errors may be consequences of the rejected value.

| Deliberate mistake | First diagnostic | Reported data path |
| --- | --- | --- |
| Prefix length `33` | Unsatisfied range | `/ietf-interfaces:interfaces/interface[name='eth1']/ietf-ip:ipv4/address[ip='10.3.1.1']/prefix-length` |
| Type `iana-if-type:ethernet` | Identity not found in `iana-if-type` | `/ietf-interfaces:interfaces/interface[name='eth1']/type` |
| Address `10.3.1.300` | Failed to convert IPv4 address | `/ietf-interfaces:interfaces/interface[name='eth1']/ietf-ip:ipv4/address/ip` |
| Missing `lo0` name | List instance is missing its key `name` | `/ietf-interfaces:interfaces/interface` |

The invalid address is rejected before it becomes a list key, so its diagnostic
does not contain an address-key predicate. Similarly, the nameless interface
cannot be identified by `name='lo0'` in the reported path.

## Step 4: VLAN rules

`pyang --strict example-vlans.yang` succeeds, and `vlans-good.json` passes
`yanglint -t config`. All four downloaded bad files are rejected:

| File | Enforcing statement in `example-vlans.yang` |
| --- | --- |
| `vlans-bad-range.json` | Line 16: typedef `vlan-id` has `range "1..4094"`, rejecting `5000` |
| `vlans-bad-name.json` | Line 34: name pattern `'[a-z][a-z0-9-]*'`, rejecting `Guest WiFi` |
| `vlans-bad-voice.json` | Line 25: `must "not(purpose = 'voice') or qos-priority"` |
| `vlans-bad-port.json` | Line 72: `access-vlan` leafref must resolve to an existing VLAN id |

## Step 5: Wi-Fi model

[`example-wifi.yang`](example-wifi.yang) defines `wifi/network`, keyed by
`ssid`. SSIDs have length `1..32`, the required VLAN is a leafref into
`example-vlans`, security defaults to `wpa3-personal`, and a secured network
needs a passphrase of `8..63` characters. `bands` has `min-elements 1` and
enumerates `2.4`, `5` and `6` GHz. Hidden defaults to false. `clients` is
read-only `uint32` state.

The initial revision is saved in [`old/example-wifi.yang`](old/example-wifi.yang).
Its tree matches the lab's expected tree. Both the initial and submitted
revision pass `pyang --strict`; the downloaded `wifi-good.json` passes the
submitted module.

The `Staff` network deliberately omits `security`, so the default makes it a
secured WPA3 network. In [`wifi-bad-1.json`](wifi-bad-1.json), removing its
passphrase fails the list's `must` rule at
`/example-wifi:wifi/network[ssid='Staff']`. In
[`wifi-bad-2.json`](wifi-bad-2.json), changing only the guest network's VLAN to
`999` fails the leafref at
`/example-wifi:wifi/network[ssid='Cafe-Guest']/vlan`.

## Step 6: configuration and operational state

`vlans-state.json` is rejected with `-t config` because `member-count` and
`oper-status` are `config false`. It passes validation as all data when that
option is omitted. The interface file behaves differently: it passes as
configuration but fails as full data because it lacks mandatory reported
`admin-status`, `oper-status`, `if-index`, and
`statistics/discontinuity-time` for both interfaces. The device supplies
these values; the operator cannot set them as desired configuration.

[`wifi-clients.json`](wifi-clients.json) is a copy of the good Wi-Fi data with
`clients: 12` on `Cafe-Guest`. It fails as configuration and passes as all data.
The original desired Wi-Fi configuration belongs in `<candidate>` before a
commit, `<running>` after commit, and `<intended>` after processing. A device's
answer that includes the current client count belongs in `<operational>`.
It cannot be written into the configuration datastores.

## Step 7: compatibility

The submitted Wi-Fi model keeps the original `2026-11-30` revision and adds a
`2026-12-01` revision with optional `max-clients` (`uint16`). The later date is
the lab's simulated next revision; it is not a claim that execution happened
on that date. `pyang --check-update-from` returns 0 for this change, and old
valid data still validates without the new leaf.

The three deliberate breaking changes are kept in independent scratch
directories; the submitted module remains compatible.

| Scratch change | Actual pyang 2.7.1 result | Data regression test |
| --- | --- | --- |
| Make `passphrase` mandatory | Exit 1: mandatory true is illegally added | Previously valid open network without a passphrase is rejected |
| Remove `hidden` | Exit 1: leaf hidden is illegally removed | Previously valid data containing hidden is rejected as an unknown node |
| Narrow passphrase length to `12..63` | Exit 0: no warning | An eight-character passphrase accepted by the old model is rejected |

All three changes break backward compatibility. The update checker missed the
length restriction change; a zero exit status is therefore insufficient proof
that every old client still works. The explicit old/new `yanglint` regression
test in `record_practice.py` catches the eight-character case.

## Wrap-up

`identityref` lets another module extend a shared base identity without changing
the interface model. An enumeration would close the values inside that leaf's
type definition. IP is supplied through an augment so protocol-specific
configuration stays modular and can evolve independently.

`pyang --strict` checks the schema: syntax, types, statement placement,
references and model consistency. `yanglint` checks actual JSON instances:
values outside ranges, missing mandatory data, missing keys, unresolved
leafrefs and failed `must` expressions. Those depend on the supplied data,
which `pyang --strict` never reads. `yanglint` also enforces the distinction
between configuration and state.

The compatibility experiment demonstrates why both checks are useful:
schema update checks caught the mandatory and removed-leaf changes, while
instance regression tests caught the narrowed length that pyang missed.
