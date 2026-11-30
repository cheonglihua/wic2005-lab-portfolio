#!/usr/bin/env python3
"""Independent mutation audit; run in the YANG image, with no external network.

Does not import record_evidence.py or reuse submitted test fixtures. Every
schema verdict is obtained from direct RFC 7951 JSON and yanglint first.
"""
import copy
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("AUDIT_OUTPUT", str(Path(__file__).resolve().parent)))
sys.path.insert(0, str(ROOT))
from validate import to_json


def baseline():
    return {
        "student_id_last4": "4903",
        "vlans": [{"id": 201 + i, "name": f"Audit_{i}"} for i in range(6)],
        "acl": [
            {"description": "audit-https", "action": "permit", "src": "10.3.1.0/24", "dst": "10.3.2.8/32", "protocol": "tcp", "port": 443},
            {"description": "audit-dns", "action": "permit", "src": "10.3.3.0/24", "dst": "10.3.4.53/32", "protocol": "udp", "port": 53},
            {"description": "audit-icmp", "action": "deny", "src": "10.3.5.0/24", "dst": "10.3.6.0/24", "protocol": "icmp"},
            {"description": "audit-default", "action": "deny", "src": "10.3.7.0/24", "dst": "10.3.0.0/16"},
            {"description": "audit-spare", "action": "deny", "src": "10.3.8.0/24", "dst": "10.3.9.0/24", "protocol": "tcp", "port": 22},
        ],
    }


def set_at(data, path, value):
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value


def del_at(data, path):
    node = data
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    cases = []

    def add(name, accepted, mutate=lambda d: None):
        data = baseline()
        mutate(data)
        cases.append((name, accepted, data))

    def field(name, accepted, path, value):
        add(name, accepted, lambda d: set_at(d, path, value))

    add("valid-independent-baseline", True)
    for value in (2, 4094):
        field(f"vlan-id-{value}-accepted", True, ("vlans", 0, "id"), value)
    for value in (0, 1, 4095, 65535, -1, 2.5, True, "invalid"):
        field(f"vlan-id-{str(value).lower()}-rejected", False, ("vlans", 0, "id"), value)
    add("vlan-id-missing", False, lambda d: del_at(d, ("vlans", 0, "id")))
    add("vlan-id-duplicate", False, lambda d: set_at(d, ("vlans", 1, "id"), d["vlans"][0]["id"]))
    add("vlan-six-exactly", True)
    add("vlan-five", False, lambda d: d["vlans"].pop())
    add("vlan-seven", True, lambda d: d["vlans"].append({"id": 299, "name": "extra"}))
    add("vlans-list-missing", False, lambda d: d.pop("vlans"))
    for name in ("a", "A0_-", "N" * 32):
        field(f"vlan-name-valid-{len(name)}-{name[:4]}", True, ("vlans", 0, "name"), name)
    for name in ("", "N" * 33, "bad name", "bad.name", "bad/name", "bad\n", "badé"):
        field(f"vlan-name-invalid-{repr(name)}", False, ("vlans", 0, "name"), name)
    add("vlan-name-missing", False, lambda d: del_at(d, ("vlans", 0, "name")))
    add("acl-four-exactly", True, lambda d: d["acl"].pop())
    add("acl-three", False, lambda d: d.update(acl=d["acl"][:3]))
    add("acl-list-missing", False, lambda d: d.pop("acl"))
    add("description-missing", False, lambda d: del_at(d, ("acl", 0, "description")))
    field("description-empty", False, ("acl", 0, "description"), "")
    add("description-duplicate", False, lambda d: set_at(d, ("acl", 1, "description"), d["acl"][0]["description"]))
    field("description-long-not-artificially-limited", True, ("acl", 0, "description"), "d" * 300)
    for missing in ("action", "src", "dst"):
        add(f"acl-{missing}-missing", False, lambda d, k=missing: del_at(d, ("acl", 0, k)))
    field("action-not-enumeration", False, ("acl", 0, "action"), "drop")
    add("no-permit-xpath", False, lambda d: [r.update(action="deny") for r in d["acl"]])
    add("no-deny-xpath", False, lambda d: [r.update(action="permit") for r in d["acl"]])
    add("no-port-xpath", False, lambda d: [r.pop("port", None) for r in d["acl"]])
    field("protocol-invalid", False, ("acl", 2, "protocol"), "sctp")
    field("protocol-tcp-without-port-valid", True, ("acl", 2, "protocol"), "tcp")
    field("protocol-udp-without-port-valid", True, ("acl", 2, "protocol"), "udp")
    field("protocol-any-without-port-valid", True, ("acl", 2, "protocol"), "any")
    field("protocol-icmp-without-port-valid", True, ("acl", 2, "protocol"), "icmp")
    add("protocol-default-any-without-port", True, lambda d: del_at(d, ("acl", 2, "protocol")))
    add("protocol-default-any-with-port-rejected", False, lambda d: del_at(d, ("acl", 0, "protocol")))
    for proto in ("icmp", "any"):
        field(f"port-on-{proto}-rejected", False, ("acl", 0, "protocol"), proto)
    for proto in ("tcp", "udp"):
        field(f"port-on-{proto}-accepted", True, ("acl", 0, "protocol"), proto)
    for port in (1, 65535):
        field(f"port-{port}-accepted", True, ("acl", 0, "port"), port)
    for port in (0, 65536, -1, 0.5, True, "https"):
        field(f"port-{str(port).lower()}-rejected", False, ("acl", 0, "port"), port)

    for member in ("src", "dst"):
        for prefix in ("10.3.0.0/16", "10.3.0.0/17", "10.3.128.0/17", "10.3.255.255/32"):
            field(f"{member}-{prefix}-accepted", True, ("acl", 0, member), prefix)
        for prefix in ("10.4.0.0/16", "10.30.0.0/16", "11.3.0.0/16", "10.3.0.0/15", "10.3.0.0/0", "10.3.0.0/33", "10.3.1.2", "10.3.1.300/32", "fd00:4903::/32", "10.03.0.0/16"):
            field(f"{member}-{prefix}-rejected", False, ("acl", 0, member), prefix)
    add("owner-suffix-missing", False, lambda d: d.pop("student_id_last4"))
    field("owner-suffix-wrong", False, ("student_id_last4",), "4904")
    field("owner-suffix-not-substring", False, ("student_id_last4",), "149030")
    field("log-true-accepted", True, ("acl", 0, "log"), True)
    field("log-false-accepted", True, ("acl", 0, "log"), False)
    field("log-invalid-rejected", False, ("acl", 0, "log"), "enabled")
    field("unknown-leaf-preserved-and-rejected", False, ("unsupported",), "do-not-drop")

    with (OUT / "independent-schema.txt").open("w", encoding="utf8") as log, tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        log.write("Independent strict audit: new baseline and mutations, direct yanglint before Python validation.\n")
        log.write("Executed by Codex in an isolated container; not a claim of student execution.\n")

        def execute(name, args, expect, required=None):
            p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
            combined = p.stdout + p.stderr
            good = (p.returncode == 0) == expect
            if required:
                good = good and required in combined
            results.append({"case": name, "command": args, "expected_accept": expect, "exit": p.returncode, "passed": good})
            log.write(f"\n== {name} ==\n$ {shlex.join(args)}\n{combined or '(no output)\n'}exit={p.returncode}; {'PASS' if good else 'FAIL'}\n")
            log.flush()
            return p, combined

        execute("strict-submitted-module", ["pyang", "--strict", str(ROOT / "wic2005-intent.yang")], True)
        execute("pyang-version", ["pyang", "--version"], True)
        execute("yanglint-version", ["yanglint", "--version"], True)
        for name, accepted, data in cases:
            path = tmp / "mutation.json"
            direct = {"wic2005-intent:intent": data}
            assert to_json(copy.deepcopy(data)) == direct, f"Converter changed {name}"
            path.write_text(json.dumps(direct), encoding="utf8")
            p, output = execute(name, ["yanglint", "-t", "config", str(ROOT / "wic2005-intent.yang"), str(path)], accepted,
                                required=None if accepted else "libyang err")

        module_search = "/usr/local/share/yang/modules/ietf"
        execute("compatible-current-vs-old", ["pyang", "-P", module_search, "--check-update-from", str(ROOT / "old/wic2005-intent.yang"), str(ROOT / "wic2005-intent.yang")], True)
        execute("breaking-scratch-vs-old", ["pyang", "-P", module_search, "--check-update-from", str(ROOT / "old/wic2005-intent.yang"), str(ROOT / "scratch/wic2005-intent.yang")], False, "illegally removed")
        path = tmp / "baseline.json"
        path.write_text(json.dumps({"wic2005-intent:intent": baseline()}))
        execute("old-module-accepts-original-data", ["yanglint", "-t", "config", str(ROOT / "old/wic2005-intent.yang"), str(path)], True)
        new_data = baseline()
        new_data["acl"][0]["log"] = True
        path.write_text(json.dumps({"wic2005-intent:intent": new_data}))
        execute("old-module-rejects-new-log", ["yanglint", "-t", "config", str(ROOT / "old/wic2005-intent.yang"), str(path)], False, "libyang err")
        execute("new-module-accepts-new-log", ["yanglint", "-t", "config", str(ROOT / "wic2005-intent.yang"), str(path)], True)

        bad = baseline()
        bad["vlans"][0]["id"] = 4095
        bad["unsupported"] = "preserved"
        source = tmp / "bad.yaml"
        source.write_text(yaml.safe_dump(bad, sort_keys=False))
        emitted = tmp / "emitted.json"
        execute("invalid-json-still-emitted", ["python3", str(ROOT / "validate.py"), str(source), "--emit-json", str(emitted)], False, "INVALID:")
        preserved = json.loads(emitted.read_text()) == {"wic2005-intent:intent": bad}
        results.append({"case": "invalid-emission-preserves-all-values", "passed": preserved})
        log.write(f"\nInvalid emitted JSON preserves all original values: {'PASS' if preserved else 'FAIL'}\n")
        good_path = tmp / "good.yaml"
        good_path.write_text(yaml.safe_dump(baseline(), sort_keys=False))
        execute("valid-cli-exit-zero", ["python3", str(ROOT / "validate.py"), str(good_path)], True, "VALID:")

        received = []
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                received.append((self.command, self.path))
                self.send_error(500)
            do_POST = do_GET
            do_PUT = do_GET
            do_DELETE = do_GET
            do_PATCH = do_GET
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for creds in (False, True):
                environment = {k: v for k, v in os.environ.items() if k not in ("LAB_USERNAME", "LAB_PASSWORD")}
                if creds:
                    environment.update(LAB_USERNAME="audit-demo", LAB_PASSWORD="unused-demo")
                args = ["python3", str(ROOT / "sync.py"), str(source), "--dry-run", "--base-url", f"http://127.0.0.1:{server.server_port}"]
                p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, env=environment)
                output = p.stdout + p.stderr
                passed = p.returncode == 1 and "INVALID:" in output and "PLAN:" not in output and "set LAB_USERNAME" not in output and received == []
                results.append({"case": f"invalid-gate-credentials-{creds}", "exit": p.returncode, "http_requests": len(received), "passed": passed})
                log.write(f"\n== invalid gate credentials={creds} ==\n$ {shlex.join(args)}\n{output}exit={p.returncode}; HTTP requests={len(received)}; {'PASS' if passed else 'FAIL'}\n")
        finally:
            server.shutdown()
            server.server_close()
            worker.join()

        passed = sum(r["passed"] for r in results)
        log.write(f"\nSummary: {passed}/{len(results)} checks passed, including {len(cases)} fresh direct schema cases.\n")
    report = {"executed_on_client_date": "2026-12-01", "new_schema_cases": len(cases), "passed": sum(r["passed"] for r in results), "total": len(results), "results": results}
    (OUT / "independent-schema.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(f"Independent audit: {report['passed']}/{report['total']} checks; {len(cases)} fresh schema cases.")
    for result in results:
        if not result["passed"]:
            print("FAIL: " + result["case"])
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
