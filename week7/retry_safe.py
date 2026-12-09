#!/usr/bin/env python3
"""Append one ACL entry safely when the response may be lost.

    python3 retry_safe.py 4903

Read LAB_API_TOKEN from the environment. One invocation is one logical append:
its random Idempotency-Key and serialized body are reused for every retry. A
new invocation intentionally requests a new append; use sync.py for convergence.
"""
import json
import os
import random
import sys
import time
import uuid

import requests


def main():
    if len(sys.argv) != 2 or len(sys.argv[1]) != 4 or not sys.argv[1].isascii() or not sys.argv[1].isdigit():
        sys.exit("usage: python3 retry_safe.py <last 4 digits of your student ID>")
    token = os.environ.get("LAB_API_TOKEN")
    if not token:
        sys.exit("Set LAB_API_TOKEN in the environment first.")
    nn = int(sys.argv[1][2:])
    api = os.environ.get("LAB_API_URL", "http://api:8000").rstrip("/")
    entry = {"action": "deny", "src": f"10.{nn}.30.0/24", "dst": f"10.{nn}.20.0/24",
             "protocol": "tcp", "port": 22, "description": "guests may not SSH to servers"}
    # The server fingerprints the request bytes, so freeze those bytes as well
    # as the key before attempting this logical operation.
    body = json.dumps(entry, sort_keys=True).encode("utf-8")
    headers = {"Authorization": f"Bearer {token}", "Idempotency-Key": str(uuid.uuid4()),
               "Content-Type": "application/json", "Connection": "close"}
    for attempt in range(1, 7):
        try:
            r = requests.post(f"{api}/api/v1/acl/entries", data=body, headers=headers,
                              timeout=5, allow_redirects=False)
        except (requests.ConnectionError, requests.Timeout) as exc:
            if attempt == 6:
                sys.exit("gave up after 6 attempts; outcome unknown, do not blindly append again")
            delay = 2 ** (attempt - 1) + random.uniform(0, 0.25)
            print(f"attempt {attempt}: no response ({type(exc).__name__}); waiting {delay:.2f}s")
            time.sleep(delay)
            continue
        if r.status_code in (429, 503) and attempt < 6:
            try:
                after = max(0, float(r.headers.get("Retry-After", "1")))
            except ValueError:
                after = 1
            delay = after if r.status_code == 429 else max(after, 2 ** (attempt - 1)) + random.uniform(0, 0.25)
            print(f"attempt {attempt}: HTTP {r.status_code}; waiting {delay:.2f}s")
            time.sleep(delay)
            continue
        r.raise_for_status()
        if not 200 <= r.status_code < 300:
            sys.exit(f"Unexpected HTTP status {r.status_code}")
        print(f"attempt {attempt}: {r.status_code} {r.reason}; "
              f"Idempotent-Replayed={r.headers.get('Idempotent-Replayed', 'false')}; {r.json()}")
        return


if __name__ == "__main__":
    main()
