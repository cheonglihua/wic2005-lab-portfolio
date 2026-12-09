#!/usr/bin/env python3
"""Verify sync over the actual client-to-api Docker network (disposable API)."""
import json
import os
from pathlib import Path
import subprocess
import sys

import requests
import yaml


def main():
    base = os.environ.get("LAB_API_URL", "http://api:8000").rstrip("/")
    intent = yaml.safe_load(Path("intent.yaml").read_text())
    transcript = [f"Client container -> {base}; real HTTP, unmodified labapi.py"]

    def control(method, path, body=None):
        r = requests.request(method, base + path, json=body, timeout=5)
        r.raise_for_status()
        return r.json()

    def run(*args):
        result = subprocess.run([sys.executable, "sync.py", "intent.yaml", *args],
                                capture_output=True, text=True, timeout=240)
        transcript.extend([("$ python3 sync.py intent.yaml " + " ".join(args)).rstrip(),
                           result.stdout, result.stderr, f"exit={result.returncode}"])
        assert result.returncode == 0, result.stderr
        return result.stdout

    try:
        control("POST", "/api/v1/lab/reset")
        run("--dry-run")
        assert control("GET", "/api/v1/lab/audit")["writes"] == 0
        transcript.append("Dry-run audit: 0 writes")
        control("PUT", "/api/v1/lab/chaos", {"lose_responses": 0.3, "errors_503": 0.2})
        run()
        audit = control("GET", "/api/v1/lab/audit")
        transcript.extend(["APPLY AUDIT", json.dumps(audit, indent=2)])
        second = run()
        assert "PLAN: 0 change(s)" in second
        assert control("GET", "/api/v1/lab/audit") == audit
        transcript.append(f"Second-run audit unchanged: {audit['writes']} writes")
        # Disable faults only after both CLI runs; final state is checked independently.
        control("PUT", "/api/v1/lab/chaos", {})
        login = requests.post(base + "/api/v1/auth/token",
                              json={"username": os.environ["LAB_USERNAME"],
                                    "password": os.environ["LAB_PASSWORD"]}, timeout=5)
        login.raise_for_status()
        headers = {"Authorization": "Bearer " + login.json()["token"]}
        vlans = requests.get(base + "/api/v1/vlans", headers=headers, timeout=5).json()["items"]
        acl = requests.get(base + "/api/v1/acl/entries", headers=headers, timeout=5).json()["items"]
        assert vlans == sorted([{"id": 1, "name": "default"}] + intent["vlans"], key=lambda x: x["id"])
        assert [{k: v for k, v in entry.items() if k != "id"} for entry in acl] == [
            {"protocol": "any", "port": None, "description": "", **entry} for entry in intent["acl"]]
        transcript.append("PASS: exact VLANs, ordered ACL, VLAN 1 preserved, no duplicate ACLs")
    finally:
        Path("evidence/network-sync.txt").write_text("\n".join(transcript) + "\n", encoding="utf-8")
    print(transcript[-1])


if __name__ == "__main__":
    main()
