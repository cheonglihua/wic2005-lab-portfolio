#!/usr/bin/env python3
"""Validate intent, then plan, apply and verify the Week 7 API.

    python3 sync.py intent.yaml --dry-run
    python3 sync.py intent.yaml

LAB_API_URL defaults to http://api:8000. Read credentials from LAB_USERNAME and
LAB_PASSWORD. Adapted from this portfolio's existing Week 8 client; this Week 7
version validates the YAML directly, without a YANG tool dependency.
"""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import random
import re
import sys
import time
from urllib.parse import urljoin, urlsplit
import uuid

import requests
import yaml

class ApiError(RuntimeError):
    pass


def validate_intent(intent):
    """Reject unsafe or incomplete desired state before contacting the API."""
    if not isinstance(intent, dict):
        raise ValueError("intent must be a mapping")
    if set(intent) != {"student_id_last4", "vlans", "acl"}:
        raise ValueError("intent needs exactly student_id_last4, vlans and acl")
    suffix = intent["student_id_last4"]
    if not isinstance(suffix, str) or not re.fullmatch(r"[0-9]{4}", suffix):
        raise ValueError("student_id_last4 must be a quoted four-digit suffix")
    block = ipaddress.ip_network(f"10.{int(suffix[-2:])}.0.0/16")
    vlans, acl = intent["vlans"], intent["acl"]
    if not isinstance(vlans, list) or len(vlans) < 6:
        raise ValueError("at least six VLANs are required")
    seen = set()
    for row in vlans:
        if not isinstance(row, dict) or set(row) != {"id", "name"}:
            raise ValueError("each VLAN needs exactly id and name")
        vid, name = row["id"], row["name"]
        if type(vid) is not int or not 2 <= vid <= 4094 or vid in seen:
            raise ValueError("VLAN IDs must be unique integers in 2..4094; VLAN 1 is reserved")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name):
            raise ValueError("VLAN names need 1..32 letters, digits, '-' or '_'")
        seen.add(vid)
    if not isinstance(acl, list) or len(acl) < 4:
        raise ValueError("at least four ACL entries are required")
    actions, has_port = set(), False
    for row in acl:
        if not isinstance(row, dict) or not {"action", "src", "dst"} <= row.keys():
            raise ValueError("each ACL entry needs action, src and dst")
        if row.keys() - {"action", "src", "dst", "protocol", "port", "description"}:
            raise ValueError("unsupported ACL field")
        if row["action"] not in ("permit", "deny"):
            raise ValueError("ACL action must be permit or deny")
        actions.add(row["action"])
        for field in ("src", "dst"):
            if not isinstance(row[field], str):
                raise ValueError(f"ACL {field} must be a CIDR string")
            prefix = ipaddress.ip_network(row[field], strict=True)
            if prefix.version != 4 or not prefix.subnet_of(block):
                raise ValueError(f"ACL {field} must be inside {block}")
        protocol, port = row.get("protocol", "any"), row.get("port")
        if protocol not in ("any", "tcp", "udp", "icmp"):
            raise ValueError("invalid ACL protocol")
        if port is not None:
            if protocol not in ("tcp", "udp") or type(port) is not int or not 1 <= port <= 65535:
                raise ValueError("ports must be integers in 1..65535, for tcp/udp only")
            has_port = True
        if not isinstance(row.get("description", ""), str):
            raise ValueError("ACL description must be a string")
    if actions != {"permit", "deny"} or not has_port:
        raise ValueError("ACL needs both permit and deny and at least one tcp/udp port")
    return intent


class Api:
    """Bounded retries: GET/PUT/DELETE, or POST with one key per planned change."""

    def __init__(self, base, username, password):
        self.base = base.rstrip("/") + "/"
        self.username, self.password = username, password
        self.session = requests.Session()
        self.session.trust_env = False  # local course API; ignore unrelated proxy settings
        self.token = None
        self.requests = 0

    def login(self):
        response = self.request("POST", "/api/v1/auth/token",
                                {"username": self.username, "password": self.password},
                                login=True)
        self.token = response["token"]
        print(f"Logged in as {self.username}")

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
                self.requests += 1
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
                print("HTTP 401: token expired or invalid; logging in again.")
                self.login()
                continue
            if response.status_code in (429, 503) and retry_safe and attempt < 7:
                delay = min(2 ** attempt, 8)
                try:
                    delay = max(delay, float(response.headers.get("Retry-After", 0)))
                except ValueError:
                    pass  # The course API supplies Retry-After as seconds.
                print(f"Retry {method} {path}: HTTP {response.status_code}; waiting {delay:.2f}s plus jitter")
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
    """Compare semantic fields, ignoring server IDs and supplying API defaults."""
    return {"action": entry["action"], "src": entry["src"], "dst": entry["dst"],
            "protocol": entry.get("protocol", "any"), "port": entry.get("port"),
            "description": entry.get("description", "")}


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

    # Validate the whole intent before login, HTTP requests or a partial apply.
    try:
        intent = validate_intent(yaml.safe_load(Path(args.intent).read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError, ValueError, TypeError, KeyError) as e:
        print(f"INVALID: {e}", file=sys.stderr)
        return 1
    print(f"VALID: {args.intent}; student suffix {intent['student_id_last4']}.")

    username, password = os.environ.get("LAB_USERNAME"), os.environ.get("LAB_PASSWORD")
    if not username or not password:
        print("ERROR: set LAB_USERNAME and LAB_PASSWORD in the environment.", file=sys.stderr)
        return 1
    try:
        api = Api(args.base_url, username, password)
        vlans, acl = read_state(api)
        plan = plan_changes(intent, vlans, acl)
        print(f"PLAN: {len(plan)} change(s)")
        for method, path, body, key in plan:
            print(f"  {method} {path}" + (" " + json.dumps(body, sort_keys=True) if body else ""))
        if args.dry_run:
            print("DRY RUN: no configuration writes sent.")
            print(f"HTTP requests including login/retries: {api.requests}")
            return 0
        for method, path, body, key in plan:
            api.request(method, path, body, key)
        vlans, acl = read_state(api)
        if plan_changes(intent, vlans, acl):
            raise ApiError("verification failed: the API does not match the intent")
        print("MATCH: VLANs and ordered ACL match intent; VLAN 1 preserved.")
        print(f"HTTP requests including login/retries: {api.requests}")
        return 0
    except (ApiError, OSError, yaml.YAMLError, KeyError, TypeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
