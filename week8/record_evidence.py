#!/usr/bin/env python3
"""Re-run assignment evidence against the isolated, disposable Compose API.

Requires LAB_USERNAME / LAB_PASSWORD for the course's demo API. Resets only that
API's in-memory data. Run inside the yanglab service from /lab.
"""
import copy
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests
import yaml

from validate import to_json

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
EVIDENCE = HERE / "evidence"
EVIDENCE.mkdir(exist_ok=True)
BASE = "http://api:8000"
M = "/usr/local/share/yang/modules"


def run(log, args, expected=0, env=None):
    log.write("$ " + shlex.join(args) + "\n")
    result = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, env=env)
    log.write(result.stdout + f"[exit {result.returncode}]\n\n")
    log.flush()
    assert (result.returncode != 0 if expected == "nonzero" else result.returncode == expected), (args, result.returncode, result.stdout)
    return result.stdout


def api(method, path, **kwargs):
    response = requests.request(method, BASE + path, timeout=10, **kwargs)
    response.raise_for_status()
    return response


def main():
    username, password = os.environ["LAB_USERNAME"], os.environ["LAB_PASSWORD"]
    with (EVIDENCE / "environment.txt").open("w") as log:
        log.write("AI-assisted execution in the user's local Docker environment.\n")
        for args in (["python3", "--version"], ["pyang", "--version"],
                     ["yanglint", "--version"], ["pip", "freeze"]):
            run(log, args)

    with (EVIDENCE / "model.txt").open("w") as log:
        run(log, ["pyang", "--strict", "wic2005-intent.yang"])
        run(log, ["pyang", "-f", "tree", "wic2005-intent.yang"])
        run(log, ["python3", "validate.py", "intent.yaml", "--emit-json", "intent.json"])
    with (EVIDENCE / "tests.txt").open("w") as log:
        run(log, ["sh", "run_tests.sh"])

    # Check the same invalid files directly against YANG, bypassing validate().
    # This also verifies that the converter neither drops nor repairs values.
    with (EVIDENCE / "independent.txt").open("w") as log, tempfile.TemporaryDirectory() as tmp:
        for source in sorted((HERE / "tests").glob("*.yaml")):
            intent = yaml.safe_load(source.read_text())
            converted = to_json(intent)
            assert converted == {"wic2005-intent:intent": intent}
            target = Path(tmp) / (source.stem + ".json")
            target.write_text(json.dumps(converted))
            run(log, ["yanglint", "-t", "config", "wic2005-intent.yang", str(target)],
                expected=0 if source.name.startswith("good") else "nonzero")
        log.write("All test values were preserved; direct yanglint verdicts agree.\n")

    # A counting HTTP endpoint proves absence of even a login or GET request.
    requests_seen = []

    class Sentinel(BaseHTTPRequestHandler):
        def do_GET(self):
            requests_seen.append((self.command, self.path))
            self.send_error(500)

        do_POST = do_GET
        do_PUT = do_GET
        do_DELETE = do_GET

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Sentinel)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with (EVIDENCE / "gate.txt").open("w") as log:
            endpoint = f"http://127.0.0.1:{server.server_port}"
            args = ["python3", "sync.py", "tests/bad-vlan-4095.yaml", "--dry-run", "--base-url", endpoint]
            for label, env in (("With demo credentials", os.environ.copy()),
                               ("Without credentials", {k: v for k, v in os.environ.items()
                                if k not in ("LAB_USERNAME", "LAB_PASSWORD")})):
                log.write(label + "\n")
                output = run(log, args, expected=1, env=env)
                assert "INVALID:" in output and "PLAN:" not in output
                assert "set LAB_USERNAME" not in output
            assert requests_seen == []
            log.write("Sentinel HTTP request count: 0 (includes authentication and reads).\n")
            run(log, ["python3", "validate.py", "tests/bad-vlan-4095.yaml", "--emit-json",
                      "evidence/bad-vlan-4095.json"], expected=1)
            bad_json = json.loads((EVIDENCE / "bad-vlan-4095.json").read_text())
            assert bad_json["wic2005-intent:intent"]["vlans"][0]["id"] == 4095
            log.write("--emit-json retained the invalid VLAN id 4095.\n")
    finally:
        server.shutdown()
        server.server_close()
        worker.join()

    with (EVIDENCE / "update.txt").open("w") as log:
        run(log, ["pyang", "-P", M + "/ietf", "--check-update-from",
                  "old/wic2005-intent.yang", "wic2005-intent.yang"])
        log.write("COMPATIBLE\n\n")
        run(log, ["pyang", "-P", M + "/ietf", "--check-update-from",
                  "old/wic2005-intent.yang", "scratch/wic2005-intent.yang"], expected=1)

    with (EVIDENCE / "sync.txt").open("w") as log:
        api("POST", "/api/v1/lab/reset")
        log.write("Reset the isolated course API's in-memory data.\n")
        before = api("GET", "/api/v1/lab/audit").json()["writes"]
        run(log, ["python3", "sync.py", "intent.yaml", "--dry-run"])
        assert api("GET", "/api/v1/lab/audit").json()["writes"] == before
        log.write("Dry-run configuration writes: 0.\n\n")
        run(log, ["python3", "sync.py", "intent.yaml"])
        after_first = api("GET", "/api/v1/lab/audit").json()["writes"]
        output = run(log, ["python3", "sync.py", "intent.yaml"])
        after_second = api("GET", "/api/v1/lab/audit").json()["writes"]
        assert "PLAN: 0 change(s)" in output and after_first == after_second
        log.write(f"Applied writes: {after_first}; second-run additional writes: 0.\n")

    # The deliberately noncanonical prefix is syntactically legal to our model.
    # The unchanged API supplies the strict IPv4 network semantics.
    with (EVIDENCE / "host-bits.txt").open("w") as log, tempfile.TemporaryDirectory() as tmp:
        intent = copy.deepcopy(yaml.safe_load((HERE / "intent.yaml").read_text()))
        intent["acl"][0]["src"] = "10.3.40.5/24"
        source = Path(tmp) / "host-bits.yaml"
        source.write_text(yaml.safe_dump(intent, sort_keys=False))
        run(log, ["python3", "validate.py", str(source)])
        token = api("POST", "/api/v1/auth/token", json={"username": username, "password": password}).json()["token"]
        body = {k: v for k, v in intent["acl"][0].items() if k != "log"}
        response = requests.post(BASE + "/api/v1/acl/entries", json=body,
                                 headers={"Authorization": f"Bearer {token}"}, timeout=10)
        log.write("POST /api/v1/acl/entries with src 10.3.40.5/24\n")
        log.write(f"HTTP {response.status_code}\n{response.text}\n")
        assert response.status_code == 422
    print("Assignment evidence recorded; every assertion passed.")


if __name__ == "__main__":
    main()
