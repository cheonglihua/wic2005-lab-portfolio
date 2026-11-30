#!/usr/bin/env python3
"""Check inherited Week 7 behavior against the unchanged local teaching API.

The token-refresh regression uses explicitly controlled responses; integration
cases start the real downloaded HTTP handler on loopback. No live API is used.
"""
import argparse
from contextlib import redirect_stdout
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import requests
import yaml
import sync


def refresh_regression():
    client = sync.Api("http://127.0.0.1:1", "unused-test-user", "unused-test-password")
    client.token = "controlled-expired-token"
    statuses = iter([401, 503, 503, 401, 200])
    logins = []

    def login():
        logins.append(1)
        client.token = f"controlled-refreshed-token-{len(logins)}"

    def request(*args, **kwargs):
        response = requests.Response()
        response.status_code = next(statuses)
        response._content = b'{"items": []}'
        response.reason = "Controlled regression response"
        return response

    client.login = login
    client.session.request = request
    with patch.object(sync.time, "sleep"), patch.object(sync.random, "uniform", return_value=0):
        result = client.request("GET", "/api/v1/vlans")
    assert result == {"items": []} and len(logins) == 2
    print("Controlled sequence 401,503,503,401,200 recovered; two refreshes.")


def integration(log, ttl, rate, chaos, name):
    spec = importlib.util.spec_from_file_location("audit_labapi", ROOT / "upstream/week-07/labapi.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    state = module.State(3, ttl, rate)
    state.rng.seed(4903)
    state.chaos.update(chaos)
    server = ThreadingHTTPServer(("127.0.0.1", 0), module.make_handler(state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    env = os.environ.copy()
    # Public demonstration credentials are defined by the unchanged course API.
    env.update(LAB_USERNAME="netops", LAB_PASSWORD="netops-pass")
    base = f"http://127.0.0.1:{server.server_port}"
    command = ["python3", "sync.py", "intent.yaml", "--base-url", base]
    intent = yaml.safe_load((ROOT / "intent.yaml").read_text())
    try:
        log.write(f"Real course API: {name}; ttl={ttl}, rate={rate}, chaos={chaos}\n")
        dry = subprocess.run(command + ["--dry-run"], cwd=ROOT, env=env,
                             text=True, capture_output=True, timeout=180)
        log.write(dry.stdout + dry.stderr + f"[dry-run exit {dry.returncode}]\n")
        assert dry.returncode == 0 and not state.audit
        applied = subprocess.run(command, cwd=ROOT, env=env, text=True,
                                 capture_output=True, timeout=300)
        log.write(applied.stdout + applied.stderr + f"[apply exit {applied.returncode}]\n")
        assert applied.returncode == 0, applied.stdout + applied.stderr
        assert state.vlans == {1: "default", **{v["id"]: v["name"] for v in intent["vlans"]}}
        assert [sync.acl_body(x) for x in state.acl.values()] == [sync.acl_body(x) for x in intent["acl"]]
        writes = len(state.audit)
        second = subprocess.run(command, cwd=ROOT, env=env, text=True,
                                capture_output=True, timeout=180)
        log.write(second.stdout + second.stderr + f"[second-run exit {second.returncode}]\n")
        assert second.returncode == 0 and "PLAN: 0 change(s)" in second.stdout
        assert len(state.audit) == writes
        assert len(state.acl) == len(intent["acl"])
        if ttl == 3:
            assert "logging in again" in (dry.stdout + applied.stdout + second.stdout)
        print(f"{name}: exact convergence, {writes} applied writes, no duplicates, zero second-run writes.")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regression-only", action="store_true")
    parser.add_argument("--output", default="api-compat")
    args = parser.parse_args()
    rows = []
    destination = ROOT / "audit"
    with (destination / (args.output + ".txt")).open("w", encoding="utf8") as log, redirect_stdout(log):
        cases = [("repeated-token-refresh", refresh_regression)]
        if not args.regression_only:
            cases += [
                ("chaos", lambda: integration(log, 600, 5,
                    {"lose_responses": 0.3, "errors_503": 0.2}, "chaos")),
                ("expiry", lambda: integration(log, 3, 2, {}, "expiry")),
            ]
        for name, callback in cases:
            print(f"== {name} ==", flush=True)
            try:
                callback()
                rows.append({"case": name, "passed": True})
            except Exception as error:
                print(f"FAIL: {type(error).__name__}: {error}", flush=True)
                rows.append({"case": name, "passed": False, "error": str(error)})
        print(f"Summary: {sum(x['passed'] for x in rows)}/{len(rows)} cases passed.")
    (destination / (args.output + ".json")).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")
    print(f"API compatibility: {sum(x['passed'] for x in rows)}/{len(rows)} cases passed.")
    return 0 if all(x["passed"] for x in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
