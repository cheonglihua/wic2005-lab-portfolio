#!/usr/bin/env python3
"""Record the full Week 7 lab across the actual client-to-api Docker network.

Run from the host after `docker compose up -d --build`, with LAB_USERNAME,
LAB_PASSWORD and LAB_VIEWER_PASSWORD in its environment. Each phase executes
inside the existing client container; API restarts use Compose overrides in a
temporary host directory. No credentials are written into those overrides.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose", "-f", str(HERE / "compose.yaml")]


def run(args, timeout=480):
    print("$ " + " ".join(str(value) for value in args), flush=True)
    subprocess.run(args, cwd=HERE, check=True, timeout=timeout)


def ready():
    code = """import time, requests
for attempt in range(100):
    try:
        r = requests.get('http://api:8000/api/v1/', timeout=0.5)
        r.raise_for_status()
    except requests.RequestException:
        time.sleep(0.1)
    else:
        print('Ready: client -> http://api:8000/api/v1/ HTTP', r.status_code)
        break
else:
    raise SystemExit('API did not become ready through the Docker network')
"""
    subprocess.run([*COMPOSE, "exec", "-T", "client", "python3", "-c", code],
                   cwd=HERE, check=True, timeout=75)


def restart(student, directory, ttl=600, rate=5):
    override = Path(directory) / "api-override.json"
    override.write_text(json.dumps({"services": {"api": {
        "command": ["python3", "labapi.py", "--id", student,
                    "--token-ttl", str(ttl), "--rate", str(rate)]
    }}}), encoding="utf-8")
    run([*COMPOSE, "-f", str(override), "up", "-d", "--no-deps", "--force-recreate", "api"], timeout=120)
    ready()


def phase(name):
    run([*COMPOSE, "exec", "-T", "-e", "LAB_USERNAME", "-e", "LAB_PASSWORD",
         "-e", "LAB_VIEWER_PASSWORD", "-e", "LAB_EXTERNAL_API=http://api:8000",
         "client", "python3", "-u", "record_evidence.py", "--only", name])


def main():
    for name in ("LAB_USERNAME", "LAB_PASSWORD", "LAB_VIEWER_PASSWORD"):
        if not os.environ.get(name):
            raise SystemExit(f"Set {name} in the host environment; no credential file is needed.")
    # Reading this one quoted scalar needs no additional host dependencies.
    intent_text = (HERE / "intent.yaml").read_text(encoding="utf-8")
    suffix = re.search(r'^student_id_last4:\s*["\']([0-9]{4})["\']\s*$', intent_text, re.MULTILINE)
    if not suffix:
        raise SystemExit("intent.yaml must contain a quoted four-digit student_id_last4")
    student = suffix.group(1)
    with tempfile.TemporaryDirectory(prefix="wic2005-week7-") as directory:
        restart(student, directory)
        phase("lab-basics")
        restart(student, directory, ttl=5, rate=2)
        phase("lab-expiry")
        restart(student, directory)
        phase("dry-run")
        restart(student, directory)
        phase("apply")
        # Preserve the exact same API process, fault settings, state and audit.
        phase("second-run")
        restart(student, directory, ttl=3, rate=2)
        phase("sync-expiry")
    print("PASS: all required evidence recorded through the actual two-container Docker network.", flush=True)


if __name__ == "__main__":
    main()
