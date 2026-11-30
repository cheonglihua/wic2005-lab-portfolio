#!/usr/bin/env python3
"""Validate the intent with YANG, then plan, apply and verify the Week 7 API.

    python3 sync.py intent.yaml --dry-run
    python3 sync.py intent.yaml

LAB_API_URL defaults to http://api:8000. Read credentials from LAB_USERNAME and
LAB_PASSWORD. This client was written for Week 8 because this portfolio did not
contain a Week 7 sync.py to copy. Every intent rule belongs in the YANG module.
"""
import argparse
import json
import os
from pathlib import Path
import random
import sys
import time
from urllib.parse import urljoin, urlsplit
import uuid

import requests
import yaml

from validate import validate


class ApiError(RuntimeError):
    pass


class Api:
    """Bounded retries: GET/PUT/DELETE, or POST with one key per planned change."""

    def __init__(self, base, username, password):
        self.base = base.rstrip("/") + "/"
        self.username, self.password = username, password
        self.session = requests.Session()
        self.token = None

    def login(self):
        response = self.request("POST", "/api/v1/auth/token",
                                {"username": self.username, "password": self.password},
                                login=True)
        self.token = response["token"]

    def request(self, method, path, body=None, key=None, login=False):
        url = urljoin(self.base, path)
        # Follow API pagination only within this API; never forward a bearer token
        # to a different origin supplied by a response.
        if urlsplit(url)[:2] != urlsplit(self.base)[:2]:
            raise ApiError("API returned a next URL on a different origin")
        if not login and self.token is None:
            self.login()
        encoded = json.dumps(body, sort_keys=True) if body is not None else None
        retry_safe = method in ("GET", "PUT", "DELETE") or key is not None or login
        for attempt in range(8):
            # The teaching server can reject a write (429/503) before reading its
            # body. A fresh connection prevents an unread body from being parsed
            # as the next request on that same HTTP/1.1 connection.
            headers = {"Accept": "application/json", "Connection": "close"}
            if encoded is not None:
                headers["Content-Type"] = "application/json"
            if not login:
                headers["Authorization"] = f"Bearer {self.token}"
            if key:
                headers["Idempotency-Key"] = key
            try:
                response = self.session.request(method, url, headers=headers,
                                                data=encoded, timeout=5,
                                                allow_redirects=False)
            except (requests.ConnectionError, requests.Timeout) as e:
                if not retry_safe or attempt == 7:
                    raise ApiError(f"{method} {path}: connection failed after bounded retries") from e
                print(f"Retry {method} {path}: response lost or connection unavailable")
                time.sleep(min(2 ** attempt, 8) + random.uniform(0, 0.25))
                continue
            # Backoff can outlast a short-lived refreshed token too. Permit
            # another refresh within the same bounded request-attempt budget.
            if response.status_code == 401 and not login and attempt < 7:
                print("Token expired or invalid; logging in again.")
                self.login()
                continue
            if response.status_code in (429, 503) and retry_safe and attempt < 7:
                delay = min(2 ** attempt, 8)
                try:
                    delay = max(delay, float(response.headers.get("Retry-After", 0)))
                except ValueError:
                    pass  # The course API supplies Retry-After as seconds.
                print(f"Retry {method} {path}: HTTP {response.status_code}")
                time.sleep(delay + random.uniform(0, 0.25))
                continue
            # An earlier DELETE may have succeeded before its response was lost.
            if method == "DELETE" and response.status_code == 404:
                return None
            if not 200 <= response.status_code < 300:
                try:
                    message = response.json().get("error", response.reason)
                except (ValueError, AttributeError):
                    message = response.reason
                raise ApiError(f"{method} {path}: HTTP {response.status_code}: {message}")
            if not response.content:
                return None
            try:
                return response.json()
            except ValueError as e:
                raise ApiError(f"{method} {path}: API response is not JSON") from e
        raise ApiError(f"{method} {path}: retry limit exceeded")

    def collection(self, path):
        rows, seen = [], set()
        while path:
            if path in seen:
                raise ApiError("API pagination repeated a next URL")
            seen.add(path)
            page = self.request("GET", path)
            rows.extend(page["items"])
            path = page.get("next")
        return rows


def acl_body(entry):
    """Project desired or observed entries onto fields implemented by labapi.py.

    The optional revision-2 log leaf illustrates schema evolution. The Week 7
    API has no logging capability, so it is not part of this API projection.
    Protocol and port defaults here compare API representations after validation;
    they do not validate or modify the JSON supplied to yanglint.
    """
    return {"action": entry["action"], "src": entry["src"], "dst": entry["dst"],
            "protocol": entry.get("protocol", "any"), "port": entry.get("port"),
            "description": entry["description"]}


def read_state(api):
    return api.collection("/api/v1/vlans"), api.collection("/api/v1/acl/entries")


def plan_changes(intent, vlans, acl):
    desired = {row["id"]: row["name"] for row in intent["vlans"]}
    current = {row["id"]: row["name"] for row in vlans}
    plan = []
    for vid, name in sorted(desired.items()):
        if current.get(vid) != name:
            plan.append(("PUT", f"/api/v1/vlans/{vid}", {"id": vid, "name": name}, None))
    for vid in sorted(current.keys() - desired.keys() - {1}):
        plan.append(("DELETE", f"/api/v1/vlans/{vid}", None, None))
    wanted_acl = [acl_body(entry) for entry in intent["acl"]]
    if [acl_body(entry) for entry in acl] != wanted_acl:
        # The API supports append and delete, but no ACL update or move. Rebuild
        # an unequal ACL in intent order to preserve first-match rule priority.
        for entry in acl:
            plan.append(("DELETE", f"/api/v1/acl/entries/{entry['id']}", None, None))
        for entry in wanted_acl:
            plan.append(("POST", "/api/v1/acl/entries", entry, str(uuid.uuid4())))
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("intent")
    parser.add_argument("--base-url", default=os.environ.get("LAB_API_URL", "http://api:8000"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true", help="apply changes (also the default)")
    args = parser.parse_args()

    # Keep this before loading credentials, constructing an API client, reading
    # state, or producing any plan. Invalid data never reaches the network.
    ok, message = validate(args.intent)
    if not ok:
        print(f"INVALID: {args.intent}")
        print(message)
        return 1
    print(f"VALID: {args.intent}; YANG gate passed.")

    username, password = os.environ.get("LAB_USERNAME"), os.environ.get("LAB_PASSWORD")
    if not username or not password:
        print("ERROR: set LAB_USERNAME and LAB_PASSWORD in the environment.", file=sys.stderr)
        return 1
    try:
        intent = yaml.safe_load(Path(args.intent).read_text(encoding="utf-8"))
        api = Api(args.base_url, username, password)
        vlans, acl = read_state(api)
        plan = plan_changes(intent, vlans, acl)
        print(f"PLAN: {len(plan)} change(s)")
        for method, path, body, key in plan:
            print(f"  {method} {path}" + (" " + json.dumps(body, sort_keys=True) if body else ""))
        if args.dry_run:
            print("DRY RUN: no configuration writes sent.")
            return 0
        for method, path, body, key in plan:
            api.request(method, path, body, key)
        vlans, acl = read_state(api)
        if plan_changes(intent, vlans, acl):
            raise ApiError("verification failed: the API does not match the intent")
        print("MATCH: VLANs and ordered ACL match intent; VLAN 1 preserved.")
        return 0
    except (ApiError, OSError, yaml.YAMLError, KeyError, TypeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
