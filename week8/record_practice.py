#!/usr/bin/env python3
"""Replay practice Steps 1-7 with real pyang/yanglint output and assertions."""

import copy
import json
from pathlib import Path
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
MODULES = Path("/usr/local/share/yang/modules")
INTERFACES = [
    str(MODULES / "ietf/ietf-interfaces.yang"),
    str(MODULES / "ietf/ietf-ip.yang"),
    str(MODULES / "iana/iana-if-type.yang"),
]


def write_json(path, data):
    destination = ROOT / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def prepare_fixtures():
    interfaces = json.loads((ROOT / "interfaces.json").read_text())
    variants = {}
    data = copy.deepcopy(interfaces)
    data["ietf-interfaces:interfaces"]["interface"][0]["ietf-ip:ipv4"]["address"][0]["prefix-length"] = 33
    variants["prefix-33"] = data
    data = copy.deepcopy(interfaces)
    data["ietf-interfaces:interfaces"]["interface"][0]["type"] = "iana-if-type:ethernet"
    variants["identity"] = data
    data = copy.deepcopy(interfaces)
    data["ietf-interfaces:interfaces"]["interface"][0]["ietf-ip:ipv4"]["address"][0]["ip"] = "10.3.1.300"
    variants["address"] = data
    data = copy.deepcopy(interfaces)
    del data["ietf-interfaces:interfaces"]["interface"][1]["name"]
    variants["missing-name"] = data
    for name, data in variants.items():
        write_json(f"scratch/interfaces-{name}.json", data)

    wifi = json.loads((ROOT / "wifi-good.json").read_text())
    data = copy.deepcopy(wifi)
    del data["example-wifi:wifi"]["network"][1]["passphrase"]
    write_json("wifi-bad-1.json", data)
    data = copy.deepcopy(wifi)
    data["example-wifi:wifi"]["network"][0]["vlan"] = 999
    write_json("wifi-bad-2.json", data)
    data = copy.deepcopy(wifi)
    data["example-wifi:wifi"]["network"][0]["clients"] = 12
    write_json("wifi-clients.json", data)

    source = (ROOT / "example-wifi.yang").read_text()
    replacements = {
        "mandatory": (
            '      leaf passphrase {\n        type string {',
            '      leaf passphrase {\n        mandatory true;\n        type string {',
        ),
        "removed": (
            '      leaf hidden {\n        type boolean;\n        default "false";\n      }\n',
            '',
        ),
        "length": ('length "8..63";', 'length "12..63";'),
    }
    for name, (old, new) in replacements.items():
        assert source.count(old) == 1, name
        path = ROOT / f"scratch/wifi-{name}/example-wifi.yang"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source.replace(old, new), encoding="utf-8")

    data = copy.deepcopy(wifi)
    data["example-wifi:wifi"]["network"][1]["passphrase"] = "eight888"
    write_json("scratch/wifi-eight.json", data)
    data = copy.deepcopy(wifi)
    data["example-wifi:wifi"]["network"][0]["hidden"] = True
    write_json("scratch/wifi-hidden.json", data)


def main():
    prepare_fixtures()
    evidence = ROOT / "evidence"
    evidence.mkdir(exist_ok=True)
    failures = []
    results = []
    with (evidence / "lab.txt").open("w", encoding="utf-8") as transcript:
        def note(message):
            transcript.write(message + "\n")
            transcript.flush()

        def run(title, command, accepted=True, contains=None):
            result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            note(f"\n== {title} ==\n$ {shlex.join(command)}")
            note(result.stdout.rstrip() or "(no output)")
            success = (result.returncode == 0) == accepted
            if contains is not None:
                success = success and contains in result.stdout
            label = "PASS" if success else "FAIL"
            note(f"exit={result.returncode}; expected={'accept' if accepted else 'reject'}; {label}")
            results.append({"case": title, "command": command, "exit": result.returncode, "expected_accept": accepted, "passed": success})
            if not success:
                failures.append(title)
            print(f"{label}: {title}")

        note("Week 8 practice Steps 1-7: actual outputs captured by record_practice.py.")
        note("Execution was automated by ChatGPT / Codex; this is not a claim of manual student execution.")
        run("Tool version: pyang", ["pyang", "--version"])
        run("Tool version: yanglint", ["yanglint", "--version"])
        run("Step 0: installed IETF modules", ["ls", str(MODULES / "ietf")], contains="ietf-interfaces.yang")
        run("Step 1: real interface tree", ["pyang", "-f", "tree", INTERFACES[0]], contains="interface* [name]")
        run("Step 1: IANA Ethernet identity", ["python3", "-c", "from pathlib import Path; p=Path('/usr/local/share/yang/modules/iana/iana-if-type.yang'); lines=p.read_text().splitlines(); print('\\n'.join(f'{i+1}: {s}' for i,s in enumerate(lines) if 'identity ethernetCsmacd' in s))"], contains="identity ethernetCsmacd")
        run("Step 2: IP augment tree", ["pyang", "-f", "tree", INTERFACES[1]])
        run("Step 2: address subtree", ["pyang", "-f", "tree", "--tree-path", "/interfaces/interface/ipv4/address", *INTERFACES[:2]], contains="ip:address* [ip]")
        run("Step 3: personalised interfaces", ["yanglint", "-t", "config", "-p", str(MODULES), *INTERFACES, "interfaces.json"])
        for name in ("prefix-33", "identity", "address", "missing-name"):
            run(f"Step 3: reject {name}", ["yanglint", "-t", "config", "-p", str(MODULES), *INTERFACES, f"scratch/interfaces-{name}.json"], accepted=False)
        run("Step 4: strict VLAN module", ["pyang", "--strict", "example-vlans.yang"])
        run("Step 4: VLAN tree", ["pyang", "-f", "tree", "example-vlans.yang"])
        run("Step 4: good VLAN data", ["yanglint", "-t", "config", "example-vlans.yang", "vlans-good.json"])
        for path in sorted(ROOT.glob("vlans-bad-*.json")):
            run(f"Step 4: reject {path.name}", ["yanglint", "-t", "config", "example-vlans.yang", path.name], accepted=False)
        run("Step 5: strict Wi-Fi initial module", ["pyang", "--strict", "old/example-wifi.yang"])
        run("Step 5: initial Wi-Fi tree", ["pyang", "-f", "tree", "old/example-wifi.yang"])
        run("Step 5: strict submitted Wi-Fi module", ["pyang", "--strict", "example-wifi.yang"])
        run("Step 5: good Wi-Fi data", ["yanglint", "-t", "config", "example-wifi.yang", "wifi-good.json"])
        for name in ("wifi-bad-1.json", "wifi-bad-2.json"):
            run(f"Step 5: reject {name}", ["yanglint", "-t", "config", "example-wifi.yang", name], accepted=False)
        run("Step 6: VLAN state rejected as config", ["yanglint", "-t", "config", "example-vlans.yang", "vlans-state.json"], accepted=False)
        run("Step 6: VLAN state accepted as all data", ["yanglint", "example-vlans.yang", "vlans-state.json"])
        run("Step 6: interfaces incomplete as all data", ["yanglint", "-p", str(MODULES), *INTERFACES, "interfaces.json"], accepted=False)
        run("Step 6: clients rejected as config", ["yanglint", "-t", "config", "example-wifi.yang", "wifi-clients.json"], accepted=False)
        run("Step 6: clients accepted as all data", ["yanglint", "example-wifi.yang", "wifi-clients.json"])
        run("Step 7: optional max-clients compatible", ["pyang", "-P", ".", "--check-update-from", "old/example-wifi.yang", "example-wifi.yang"])
        for name in ("mandatory", "removed", "length"):
            run(f"Step 7: update check {name}", ["pyang", "-p", ".", "-P", ".", "--check-update-from", "old/example-wifi.yang", f"scratch/wifi-{name}/example-wifi.yang"], accepted=name == "length")
        run("Step 7: old model accepts open network without passphrase", ["yanglint", "-t", "config", "-p", ".", "old/example-wifi.yang", "wifi-good.json"])
        run("Step 7: mandatory change rejects old data", ["yanglint", "-t", "config", "-p", ".", "scratch/wifi-mandatory/example-wifi.yang", "wifi-good.json"], accepted=False)
        run("Step 7: old model accepts hidden", ["yanglint", "-t", "config", "-p", ".", "old/example-wifi.yang", "scratch/wifi-hidden.json"])
        run("Step 7: removed leaf rejects old data", ["yanglint", "-t", "config", "-p", ".", "scratch/wifi-removed/example-wifi.yang", "scratch/wifi-hidden.json"], accepted=False)
        run("Step 7: old model accepts eight-character passphrase", ["yanglint", "-t", "config", "-p", ".", "old/example-wifi.yang", "scratch/wifi-eight.json"])
        run("Step 7: narrowed length rejects old data", ["yanglint", "-t", "config", "-p", ".", "scratch/wifi-length/example-wifi.yang", "scratch/wifi-eight.json"], accepted=False)
        note(f"\nSummary: {len(results) - len(failures)}/{len(results)} assertions passed.")
    (evidence / "lab-results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if failures:
        print("Unexpected results: " + ", ".join(failures), file=sys.stderr)
        return 1
    print(f"All {len(results)} practice assertions passed; evidence/lab.txt saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
