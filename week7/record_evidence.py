#!/usr/bin/env python3
"""Exercise the supplied API over real HTTP and save reproducible lab evidence.

Set LAB_USERNAME, LAB_PASSWORD and LAB_VIEWER_PASSWORD in the environment, then:
    python record_evidence.py

The API is started as an unmodified subprocess on an unused loopback port. This
tests the HTTP lab on hosts without Docker too; it does not claim to demonstrate
Docker's two-container network. Use the README's separate Docker commands for that.
Chaos uses the server's real random behaviour, without seeding or fake responses.
"""
import argparse
import hashlib
import ipaddress
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml


HERE = Path(__file__).resolve().parent
RUN_AT = datetime.now(timezone.utc).isoformat()
SECRETS = [os.environ.get(k, "") for k in ("LAB_PASSWORD", "LAB_VIEWER_PASSWORD")]


def redact(value):
    text = re.sub(r"lab_[0-9a-f]{32}", "<redacted-token>", str(value))
    for secret in SECRETS:
        if secret:
            text = text.replace(secret, "<redacted-password>")
    return text


class Record:
    def __init__(self, name, note):
        self.path = HERE / name
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("", encoding="utf-8")
        self.add(f"Recorded UTC: {RUN_AT}\nPython: {platform.python_version()}\n"
                 f"Platform: {platform.platform()}\nMode: real HTTP; unmodified labapi.py subprocess\n{note}")

    def add(self, text):
        separate = self.path.stat().st_size > 0
        with self.path.open("a", encoding="utf-8") as stream:
            if separate:
                stream.write("\n")
            stream.write(redact(text).rstrip() + "\n")


@contextmanager
def server(student, ttl=600, rate=5):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    args = [sys.executable, "-u", "labapi.py", "--id", student,
            "--port", str(port), "--token-ttl", str(ttl), "--rate", str(rate)]
    with tempfile.TemporaryFile(mode="w+b") as log:
        proc = subprocess.Popen(args, cwd=HERE, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("labapi.py exited before becoming ready")
                try:
                    requests.get(base + "/api/v1/", timeout=0.3).raise_for_status()
                    break
                except requests.RequestException:
                    time.sleep(0.1)
            else:
                raise RuntimeError("labapi.py did not become ready")
            yield base
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def login(base, viewer=False):
    user_key = "LAB_VIEWER_USERNAME" if viewer else "LAB_USERNAME"
    pass_key = "LAB_VIEWER_PASSWORD" if viewer else "LAB_PASSWORD"
    username = os.environ.get(user_key, "viewer" if viewer else "")
    password = os.environ[pass_key]
    response = requests.post(base + "/api/v1/auth/token",
                             json={"username": username, "password": password}, timeout=5)
    response.raise_for_status()
    return response.json()["token"]


def call(base, method, path, token=None, body=None, data=None, key=None):
    headers = {"Connection": "close"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if key:
        headers["Idempotency-Key"] = key
    if data is not None:
        headers["Content-Type"] = "application/json"
    return requests.request(method, base + path, headers=headers, json=body,
                            data=data, timeout=5)


def show_response(record, method, path, response, body=None, key=None):
    command = f"{method} $LAB_API_URL{path}"
    if body is not None:
        command += "\nBody: " + (body if isinstance(body, str) else json.dumps(body, sort_keys=True))
    if key:
        command += "\nIdempotency-Key: " + key
    lines = [command, f"HTTP/1.1 {response.status_code} {response.reason}"]
    for header in ("Content-Type", "WWW-Authenticate", "Allow", "Retry-After",
                   "Location", "Idempotent-Replayed", "X-Total-Count"):
        if header in response.headers:
            lines.append(f"{header}: {response.headers[header]}")
    if response.text:
        lines.append(response.text)
    record.add("\n".join(lines))


def control(base, method, resource, body=None):
    response = call(base, method, "/api/v1/lab/" + resource, body=body)
    response.raise_for_status()
    return response.json() if response.content else None


class Observer:
    """Independent read-only assertions; retries actual transient API responses."""
    def __init__(self, base):
        self.base, self.token = base, login(base)

    def get(self, path):
        for attempt in range(12):
            try:
                response = call(self.base, "GET", path, token=self.token)
            except (requests.ConnectionError, requests.Timeout):
                time.sleep(min(2 ** attempt, 8))
                continue
            if response.status_code == 401:
                self.token = login(self.base)
                continue
            if response.status_code in (429, 503):
                time.sleep(float(response.headers.get("Retry-After", "1")))
                continue
            response.raise_for_status()
            return response.json()
        raise RuntimeError("Evidence observer exhausted retries: " + path)


def cli(record, base, args, token=None, expected=0):
    env = os.environ.copy()
    env["LAB_API_URL"] = base
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    if token:
        env["LAB_API_TOKEN"] = token
    result = subprocess.run([sys.executable, *args], cwd=HERE, env=env,
                            text=True, encoding="utf-8", errors="replace",
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
    record.add("$ python " + " ".join(args) + "\n" + result.stdout
               + f"\nExit code: {result.returncode}")
    if expected is not None:
        assert result.returncode == expected, f"{' '.join(args)} failed: {redact(result.stdout)}"
    return result


def acl_normalized(item):
    return {"action": item["action"], "src": item["src"], "dst": item["dst"],
            "protocol": item.get("protocol", "any"), "port": item.get("port"),
            "description": item.get("description", "")}


def assert_state(base, intent, record):
    observer = Observer(base)
    vlans = observer.get("/api/v1/vlans")
    acl = observer.get("/api/v1/acl/entries")
    record.add("GET /api/v1/vlans\n" + json.dumps(vlans, indent=2))
    record.add("GET /api/v1/acl/entries\n" + json.dumps(acl, indent=2))
    actual_vlans = {v["id"]: v["name"] for v in vlans["items"]}
    assert actual_vlans.pop(1) == "default", "Default VLAN was changed"
    assert actual_vlans == {v["id"]: v["name"] for v in intent["vlans"]}
    encode = lambda item: json.dumps(acl_normalized(item), sort_keys=True)
    actual_acl = Counter(map(encode, acl["items"]))
    desired_acl = Counter(map(encode, intent["acl"]))
    assert actual_acl == desired_acl, "ACL does not exactly match intent"
    assert list(map(encode, acl["items"])) == list(map(encode, intent["acl"])), "ACL order differs from intent"
    assert all(n == 1 for n in actual_acl.values()), "Duplicate ACL entry"
    record.add("PASS: VLAN 1 preserved; VLANs and ACL exactly match intent; no duplicate ACL entries.")


def audit(base, record):
    result = control(base, "GET", "audit")
    record.add("GET /api/v1/lab/audit\n" + json.dumps(result, indent=2))
    return result


def check_inventory(record, result, student):
    devices_path = HERE / "devices.json"
    raw = devices_path.read_bytes()
    devices = json.loads(raw)
    expected = 200 + int(student[-2:])
    assert len(devices) == expected
    assert len({d["name"] for d in devices}) == expected
    block = ipaddress.ip_network(f"10.{int(student[-2:])}.0.0/16")
    assert all(ipaddress.ip_address(d["mgmt_ip"]) in block for d in devices)
    counts = Counter(d["site"] for d in devices)
    expected_counts = {site: expected // 4 + (i < expected % 4)
                       for i, site in enumerate(("kl-hq", "pj-dc", "penang", "johor"))}
    assert counts == expected_counts
    summary = re.search(r"(\d+) devices read.*?in (\d+) requests", result.stdout)
    assert summary and int(summary[1]) == expected, "Missing actual inventory count"
    pages = (expected + 9) // 10
    assert int(summary[2]) > pages, "Request count should include login and retries"
    record.add(f"PASS: {expected} unique devices in own address block; {pages} data pages.\n"
               f"Site counts: {json.dumps(dict(sorted(counts.items())))}\n"
               f"devices.json SHA256: {hashlib.sha256(raw).hexdigest()}")


def lab_evidence(student):
    print("Recording lab Steps 1-5 and OpenAPI against a fresh API...", flush=True)
    with server(student) as base:
        status = Record("lab7/status.txt", f"Fresh API --id {student} --token-ttl 600 --rate 5\nBase URL: {base}")
        response = call(base, "GET", "/api/v1/vlans")
        assert response.status_code == 401
        show_response(status, "GET", "/api/v1/vlans", response)
        token, viewer = login(base), login(base, viewer=True)
        response = call(base, "GET", "/api/v1/vlans", token=token)
        assert response.status_code == 200
        show_response(status, "GET", "/api/v1/vlans", response)
        cases = [("GET", "/api/v1/vlans/77", None, None, token, 404),
                 ("POST", "/api/v1/vlans/10", {}, None, token, 405),
                 ("POST", "/api/v1/vlans", None, '{"id":30,"name":guest}', token, 400),
                 ("PUT", "/api/v1/vlans/5000", {"name": "invalid"}, None, token, 422),
                 ("POST", "/api/v1/vlans", {"id": 10, "name": "users"}, None, token, 409),
                 ("PUT", "/api/v1/vlans/30", {"name": "guests"}, None, viewer, 403)]
        for method, path, body, data, auth, expected in cases:
            time.sleep(0.25)
            response = call(base, method, path, token=auth, body=body, data=data)
            show_response(status, method, path, response, body if data is None else data)
            assert response.status_code == expected
        time.sleep(1)
        burst = [call(base, "GET", "/api/v1/vlans", token=token).status_code for _ in range(10)]
        status.add("Ten consecutive GET /api/v1/vlans requests:\n" + " ".join(map(str, burst)))
        assert 429 in burst, "Rate-limit experiment did not reach 429"
        status.add("PASS: observed 401, 200, 404, 405, 400, 422, 409, 403, and 429.")

        step3 = Record("lab7/audit-step3.txt", "Step 3: repeated PUT, DELETE, unkeyed POST and keyed POST.")
        token = login(base)
        entry = {"action": "deny", "src": f"10.{int(student[-2:])}.30.0/24",
                 "dst": f"10.{int(student[-2:])}.20.0/24", "protocol": "tcp", "port": 22,
                 "description": "guests-no-ssh"}
        operations = [("PUT", "/api/v1/vlans/30", {"name": "guests"}, None, (201, 200)),
                      ("DELETE", "/api/v1/vlans/99", None, None, (204, 404)),
                      ("POST", "/api/v1/acl/entries", entry, None, (201, 201)),
                      ("POST", "/api/v1/acl/entries", entry, "guests-no-ssh-1", (201, 201))]
        for method, path, body, key, expected in operations:
            for expected_code in expected:
                time.sleep(0.25)
                response = call(base, method, path, token=token, body=body, key=key)
                show_response(step3, method, path, response, body, key)
                assert response.status_code == expected_code
        assert response.headers.get("Idempotent-Replayed") == "true"
        result = audit(base, step3)
        assert result["writes"] == 5
        assert len(Observer(base).get("/api/v1/acl/entries")["items"]) == 3
        step3.add("PASS: one VLAN create, one delete, two unkeyed ACL appends, one keyed ACL append; replay did not write.")

        step4 = Record("lab7/audit-step4.txt", "Step 4: real response loss at probability 0.5. No seeded or fabricated faults.")
        control(base, "PUT", "chaos", {"lose_responses": 0.5})
        control(base, "DELETE", "audit")
        duplicate_seen = False
        for run in range(1, 9):
            before = control(base, "GET", "audit")["writes"]
            result = cli(step4, base, ["retry_naive.py", student], token=token, expected=None)
            after = control(base, "GET", "audit")["writes"]
            step4.add(f"Naive invocation {run}: {after - before} applied changes; exit {result.returncode}.")
            duplicate_seen |= after - before > 1
            if run >= 2 and duplicate_seen:
                break
        assert duplicate_seen, "No naive duplication observed within bounded experiment"
        audit(base, step4)
        control(base, "DELETE", "audit")
        safe_retry_seen = False
        for run in range(1, 9):
            before = control(base, "GET", "audit")["writes"]
            result = cli(step4, base, ["retry_safe.py", student], token=token)
            after = control(base, "GET", "audit")["writes"]
            assert after - before == 1, "Safe invocation applied something other than one change"
            safe_retry_seen |= "Idempotent-Replayed=true" in result.stdout
            step4.add(f"Safe invocation {run}: exactly {after - before} applied change.")
            if run >= 3 and safe_retry_seen:
                break
        assert safe_retry_seen, "Safe run did not observe a replay under response loss"
        audit(base, step4)
        control(base, "PUT", "chaos", {})
        step4.add("PASS: naive duplicate observed; every safe invocation applied exactly one change; keyed replay observed. Chaos switched off.")

        inventory = Record("lab7/inventory.txt", "Step 5: --rate 5; errors_503=0.2; limit=10; actual random transient responses.")
        control(base, "PUT", "chaos", {"errors_503": 0.2})
        result = cli(inventory, base, ["inventory.py"])
        assert "503" in result.stdout, "No 503 observed in inventory experiment"
        assert "429" in result.stdout, "No 429 observed in inventory experiment"
        check_inventory(inventory, result, student)
        control(base, "PUT", "chaos", {})

        docs = Record("lab7/openapi.txt", "Step 7: answers extracted from the live /openapi.json; site-filtered request.")
        schema = call(base, "GET", "/openapi.json").json()
        parameters = schema["paths"]["/api/v1/devices"]["get"]["parameters"]
        maximum = next(p["schema"]["maximum"] for p in parameters if p["name"] == "limit")
        methods = sorted(k.upper() for k in schema["paths"]["/api/v1/acl/entries/{id}"] if k != "parameters")
        idem = schema["paths"]["/api/v1/acl/entries"]["post"]["parameters"][0]["description"]
        sites = next(p["schema"]["enum"] for p in parameters if p["name"] == "site")
        docs.add(f"Maximum limit: {maximum}\nIndividual ACL methods: {', '.join(methods)}\n"
                 f"Idempotency-Key: {idem}\nDocumented sites: {', '.join(sites)}")
        assert maximum == 50 and methods == ["DELETE", "GET"]
        token = login(base)
        path = "/api/v1/devices?site=kl-hq&limit=50"
        response = call(base, "GET", path, token=token)
        show_response(docs, "GET", path, response)
        response.raise_for_status()
        assert all(d["site"] == "kl-hq" for d in response.json()["items"])
        curl = shutil.which("curl")
        if curl:
            config = f'url = "{base}{path}"\nheader = "Authorization: Bearer {token}"\n'
            result = subprocess.run([curl, "--silent", "--show-error", "--include", "--config", "-"],
                                    input=config, text=True, encoding="utf-8", errors="replace",
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
            docs.add('$ curl -i "$LAB_API_URL' + path + '" -H "Authorization: Bearer $LAB_API_TOKEN"\n'
                     + result.stdout + f"\nExit code: {result.returncode}")
            assert result.returncode == 0 and "200 OK" in result.stdout
        else:
            docs.add("curl is unavailable in this environment; the recorded site-filtered HTTP request used requests.")

    print("Recording inventory expiry against a fresh 5-second-token API...", flush=True)
    with server(student, ttl=5, rate=2) as base:
        expiry = Record("lab7/expiry.txt", f"Fresh API --id {student} --token-ttl 5 --rate 2\nBase URL: {base}")
        result = cli(expiry, base, ["inventory.py"])
        assert "401" in result.stdout, "Inventory did not demonstrate token expiry"
        check_inventory(expiry, result, student)
        expiry.add("PASS: actual HTTP 401 observed, client logged in again and fetched every device.")


def assignment_evidence(student, intent):
    print("Recording assignment dry run against a fresh API...", flush=True)
    with server(student) as base:
        record = Record("evidence/dry-run.txt", f"Fresh API --id {student} --token-ttl 600 --rate 5\nBase URL: {base}")
        cli(record, base, ["sync.py", "intent.yaml", "--dry-run"])
        assert audit(base, record)["writes"] == 0
        record.add("PASS: dry run applied zero writes.")

    print("Recording assignment apply and second run with real chaos...", flush=True)
    with server(student) as base:
        record = Record("evidence/apply.txt", f"Fresh API --id {student} --token-ttl 600 --rate 5\nBase URL: {base}")
        faults = {"lose_responses": 0.3, "errors_503": 0.2}
        control(base, "PUT", "chaos", faults)
        record.add("PUT /api/v1/lab/chaos\n" + json.dumps(faults))
        cli(record, base, ["sync.py", "intent.yaml"])
        first = audit(base, record)
        assert first["writes"] > 0
        assert_state(base, intent, record)

        second = Record("evidence/second-run.txt", "Same API process and state as apply.txt; chaos remains enabled.")
        second.add("GET /api/v1/lab/chaos\n" + json.dumps(control(base, "GET", "chaos")))
        second.add(f"Audit writes before second run: {first['writes']}")
        cli(second, base, ["sync.py", "intent.yaml"])
        after = audit(base, second)
        assert after == first, "Second run sent writes or changed the audit"
        assert_state(base, intent, second)
        second.add("PASS: second run left the complete audit unchanged; no new writes.")

    print("Recording assignment expiry against a fresh 3-second-token API...", flush=True)
    with server(student, ttl=3, rate=2) as base:
        record = Record("evidence/expiry.txt", f"Fresh API --id {student} --token-ttl 3 --rate 2\nBase URL: {base}")
        result = cli(record, base, ["sync.py", "intent.yaml"])
        assert "401" in result.stdout, "Sync did not demonstrate token expiry"
        audit(base, record)
        assert_state(base, intent, record)
        record.add("PASS: actual HTTP 401 observed; client reauthenticated and converged.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("all", "lab", "assignment"), default="all")
    args = parser.parse_args()
    needed = ["LAB_USERNAME", "LAB_PASSWORD"]
    if args.only in ("all", "lab"):
        needed.append("LAB_VIEWER_PASSWORD")
    for name in needed:
        if not os.environ.get(name):
            parser.error(f"Set {name} in the environment; credentials are never saved.")
    intent = yaml.safe_load((HERE / "intent.yaml").read_text(encoding="utf-8"))
    student = str(intent["student_id_last4"])
    if not re.fullmatch(r"[0-9]{4}", student):
        parser.error("intent.yaml needs a quoted four-digit student_id_last4")
    if args.only in ("all", "lab"):
        lab_evidence(student)
    if args.only in ("all", "assignment"):
        assignment_evidence(student, intent)
    print("PASS: all requested real local HTTP checks completed; evidence saved.", flush=True)


if __name__ == "__main__":
    main()
