#!/usr/bin/env python3
"""Week 7 lab, Steps 5 and 6: read EVERY device from the lab API, however it misbehaves.

Run it in the client container:
    Set LAB_USERNAME and LAB_PASSWORD in the environment.
    python3 inventory.py

It writes devices.json and prints how many devices each site has. Requests,
including login and retries, are counted. Each HTTP operation has six attempts.
"""
import json
import os
import random
import sys
import time
from collections import Counter
from urllib.parse import urljoin, urlsplit

import requests

API = os.environ.get("LAB_API_URL", "http://api:8000").rstrip("/")
MAX_ATTEMPTS = 6


def retry_delay(response, attempt):
    """Honor Retry-After; transient failures also use exponential backoff."""
    try:
        after = max(0, float(response.headers.get("Retry-After", "1"))) if response is not None else 0
    except ValueError:
        after = 1
    if response is not None and response.status_code == 429:
        return after
    return max(after, 2 ** (attempt - 1)) + random.uniform(0, 0.25)


class Client:
    """A logged-in session with the lab API."""

    def __init__(self):
        self.token = None
        self.requests = 0  # how many HTTP requests this client sent, retries included

    def login(self):
        """Get a fresh token, with the username and password from the environment."""
        try:
            user, password = os.environ["LAB_USERNAME"], os.environ["LAB_PASSWORD"]
        except KeyError:
            sys.exit("Set LAB_USERNAME and LAB_PASSWORD in the environment first.")
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self.requests += 1
            try:
                r = requests.post(f"{API}/api/v1/auth/token",
                                  json={"username": user, "password": password},
                                  headers={"Connection": "close"}, timeout=5,
                                  allow_redirects=False)
            except (requests.ConnectionError, requests.Timeout):
                if attempt == MAX_ATTEMPTS:
                    raise
                delay = retry_delay(None, attempt)
                print(f"login attempt {attempt}: no response; waiting {delay:.2f}s")
                time.sleep(delay)
                continue
            if r.status_code in (429, 503) and attempt < MAX_ATTEMPTS:
                delay = retry_delay(r, attempt)
                print(f"login attempt {attempt}: HTTP {r.status_code}; waiting {delay:.2f}s")
                time.sleep(delay)
                continue
            r.raise_for_status()
            if not 200 <= r.status_code < 300:
                raise RuntimeError(f"Unexpected login HTTP status {r.status_code}")
            self.token = r.json()["token"]
            print(f"logged in as {user}")
            return

    def get_page(self, url):
        """GET one URL and return the response once it's a success (2xx).

        Send the request with the token, then deal with what comes back:
          - 401: the token has expired (Step 6) — log in again, and send the same request again;
          - 429: wait the seconds in Retry-After, then send the same request again;
          - 503, or no response at all (requests.ConnectionError, requests.Timeout): wait, then
            try again — 1 s, then 2, 4, 8… plus a little randomness — and give up after 6 tries;
          - anything else that isn't a success: stop, loudly (r.raise_for_status()).
        Count every request you send in self.requests.
        """
        # Resolve relative links without decoding or inventing a cursor. Do not
        # forward credentials to an origin supplied by an untrusted next URL.
        url = urljoin(API + "/", url)
        if urlsplit(url)[:2] != urlsplit(API)[:2]:
            raise RuntimeError("Refusing a page URL outside LAB_API_URL's origin")
        if self.token is None:
            self.login()
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self.requests += 1
            try:
                r = requests.get(url, headers={"Authorization": f"Bearer {self.token}",
                                               "Connection": "close"},
                                 timeout=5, allow_redirects=False)
            except (requests.ConnectionError, requests.Timeout):
                if attempt == MAX_ATTEMPTS:
                    raise
                delay = retry_delay(None, attempt)
                print(f"GET attempt {attempt}: no response; waiting {delay:.2f}s")
                time.sleep(delay)
                continue
            if r.status_code == 401 and attempt < MAX_ATTEMPTS:
                print(f"GET attempt {attempt}: HTTP 401; logging in again")
                self.login()
                continue
            if r.status_code in (429, 503) and attempt < MAX_ATTEMPTS:
                delay = retry_delay(r, attempt)
                print(f"GET attempt {attempt}: HTTP {r.status_code}; waiting {delay:.2f}s")
                time.sleep(delay)
                continue
            r.raise_for_status()
            if not 200 <= r.status_code < 300:
                raise RuntimeError(f"Unexpected page HTTP status {r.status_code}")
            return r

    def get_all(self, url):
        """Follow the pages from url to the end. Return (all the items, the X-Total-Count header).

        Call get_page() for the first URL, collect its "items", and keep going with
        the response's "next" URL until it's null. Read X-Total-Count from the first response.
        """
        items, total = [], None
        seen = set()
        while url is not None:
            if not isinstance(url, str) or not url:
                raise RuntimeError("Page next must be a nonempty URL or null")
            url = urljoin(API + "/", url)
            if url in seen:
                raise RuntimeError("API repeated a pagination URL")
            seen.add(url)
            r = self.get_page(url)
            if len(seen) == 1:
                total = r.headers.get("X-Total-Count")
            page = r.json()
            if not isinstance(page.get("items"), list) or "next" not in page:
                raise RuntimeError("API page must contain items and next")
            items.extend(page["items"])
            url = page["next"]
        return items, total


def main():
    c = Client()
    devices, total = c.get_all(f"{API}/api/v1/devices?limit=10")
    if not devices:
        sys.exit("The API returned no devices.")
    if total is None or len(devices) != int(total):
        sys.exit("The count doesn't match X-Total-Count: some devices are missing.")
    if len({d["name"] for d in devices}) != len(devices):
        sys.exit("The inventory contains duplicate device names.")
    with open("devices.json", "w") as f:
        json.dump(devices, f, indent=2)
    print(f"{len(devices)} devices read (the API says {total}), in {c.requests} requests; saved devices.json")
    for site, n in sorted(Counter(d["site"] for d in devices).items()):
        print(f"  {site}: {n}")


if __name__ == "__main__":
    main()
