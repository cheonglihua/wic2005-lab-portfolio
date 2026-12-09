"""Focused regressions for safety properties not guaranteed by a happy-path run."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests
import yaml

import sync


def response(status, body=None, headers=None):
    result = requests.Response()
    result.status_code = status
    result.reason = str(status)
    result._content = b"" if body is None else json.dumps(body).encode()
    result.headers.update(headers or {})
    return result


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.intent = yaml.safe_load(Path(__file__).with_name("intent.yaml").read_text())
        self.output = io.StringIO()
        self.stdout = redirect_stdout(self.output)
        self.stderr = redirect_stderr(self.output)
        self.stdout.__enter__()
        self.stderr.__enter__()
        self.addCleanup(self.stdout.__exit__, None, None, None)
        self.addCleanup(self.stderr.__exit__, None, None, None)

    def api(self):
        api = sync.Api("http://127.0.0.1:8000", "test-user", "test-value")
        api.token = "test-token"
        api.session = Mock()
        return api

    def test_invalid_intent_never_constructs_api(self):
        intent = deepcopy(self.intent)
        intent["acl"][0]["src"] = "10.4.0.0/16"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.yaml"
            path.write_text(yaml.safe_dump(intent))
            with patch.object(sync, "Api") as api_class, patch("sys.argv", ["sync.py", str(path)]):
                self.assertEqual(sync.main(), 1)
                api_class.assert_not_called()

    def test_rejects_reserved_duplicate_and_boolean_vlan_ids(self):
        for invalid in (1, True, 4095, self.intent["vlans"][1]["id"]):
            with self.subTest(vid=invalid):
                intent = deepcopy(self.intent)
                intent["vlans"][0]["id"] = invalid
                with self.assertRaises(ValueError):
                    sync.validate_intent(intent)

    def test_rejects_invalid_acl_network_and_port_semantics(self):
        for values in ({"src": "10.3.1.1/24"}, {"dst": "10.3.0.0/15"},
                       {"src": "::/0"}, {"port": True}, {"port": 65536},
                       {"protocol": "icmp", "port": 22}):
            with self.subTest(values=values):
                intent = deepcopy(self.intent)
                intent["acl"][0].update(values)
                with self.assertRaises(ValueError):
                    sync.validate_intent(intent)

    def test_dry_run_reads_state_but_never_applies_plan(self):
        fake = Mock()
        fake.requests = 3
        fake.collection.side_effect = [[{"id": 1, "name": "default"}], []]
        with patch.object(sync, "Api", return_value=fake), patch.dict(sync.os.environ, {
            "LAB_USERNAME": "test-user", "LAB_PASSWORD": "test-value"
        }), patch("sys.argv", ["sync.py", str(Path(__file__).with_name("intent.yaml")), "--dry-run"]):
            self.assertEqual(sync.main(), 0)
        self.assertEqual(fake.collection.call_count, 2)
        fake.request.assert_not_called()
        self.assertIn("DRY RUN", self.output.getvalue())

    def test_second_run_normalizes_defaults_and_ignores_server_ids(self):
        current = [dict(sync.acl_body(row), id=index + 100) for index, row in enumerate(self.intent["acl"])]
        vlans = [{"id": 1, "name": "default"}] + self.intent["vlans"]
        self.assertEqual(sync.plan_changes(self.intent, vlans, current), [])

    def test_reorder_and_duplicate_removal_rebuild_acl_in_intent_order(self):
        current = [dict(sync.acl_body(row), id=index + 1) for index, row in enumerate(self.intent["acl"])]
        current = list(reversed(current)) + [dict(current[0], id=99)]
        original = deepcopy(current)
        plan = sync.plan_changes(self.intent, [{"id": 1, "name": "default"}] + self.intent["vlans"], current)
        deletes = [change for change in plan if change[0] == "DELETE"]
        appends = [change for change in plan if change[0] == "POST"]
        self.assertEqual([change[1] for change in deletes], [f"/api/v1/acl/entries/{row['id']}" for row in current])
        self.assertEqual([change[2] for change in appends], [sync.acl_body(row) for row in self.intent["acl"]])
        self.assertEqual(len({change[3] for change in appends}), len(appends))
        self.assertEqual(current, original)
        self.assertEqual(plan[:len(current)], deletes)
        fresh = sync.plan_changes(self.intent, self.intent["vlans"], current)
        self.assertTrue({p[3] for p in appends}.isdisjoint({p[3] for p in fresh if p[0] == "POST"}))

    def test_prunes_extra_vlan_but_preserves_vlan_one(self):
        current = [dict(sync.acl_body(row), id=index) for index, row in enumerate(self.intent["acl"])]
        plan = sync.plan_changes(self.intent, self.intent["vlans"] + [{"id": 1, "name": "default"}, {"id": 99, "name": "stale"}], current)
        self.assertEqual(plan, [("DELETE", "/api/v1/vlans/99", None, None)])

    def test_key_and_exact_body_survive_drop_and_token_refresh(self):
        api = self.api()
        api.session.request.side_effect = [requests.ConnectionError("lost"), response(401, {"error": "expired"}), response(200, {"token": "fresh"}), response(201, {"id": 7})]
        with patch.object(sync.time, "sleep"), patch.object(sync.random, "uniform", return_value=0):
            self.assertEqual(api.request("POST", "/api/v1/acl/entries", {"action": "deny"}, "one-operation"), {"id": 7})
        calls = [call for call in api.session.request.call_args_list if call.args[1].endswith("/acl/entries")]
        self.assertEqual(len(calls), 3)
        self.assertEqual({call.kwargs["data"] for call in calls}, {'{"action": "deny"}'})
        self.assertEqual({call.kwargs["headers"]["Idempotency-Key"] for call in calls}, {"one-operation"})
        self.assertEqual(calls[-1].kwargs["headers"]["Authorization"], "Bearer fresh")
        self.assertEqual(api.requests, 4)

    def test_unkeyed_post_is_not_retried_after_ambiguous_failure(self):
        api = self.api()
        api.session.request.side_effect = requests.Timeout("unknown outcome")
        with self.assertRaises(sync.ApiError):
            api.request("POST", "/api/v1/acl/entries", {})
        self.assertEqual(api.requests, 1)

    def test_delete_drop_then_not_found_is_success(self):
        api = self.api()
        api.session.request.side_effect = [requests.ConnectionError("lost"), response(404, {"error": "not found"})]
        with patch.object(sync.time, "sleep"):
            self.assertIsNone(api.request("DELETE", "/api/v1/vlans/99"))
        self.assertEqual(api.requests, 2)

    def test_401_refresh_is_bounded_and_does_not_retry_forever(self):
        api = self.api()
        api.session.request.return_value = response(401, {"error": "expired"})
        api.login = Mock()
        with self.assertRaises(sync.ApiError):
            api.request("GET", "/api/v1/vlans")
        self.assertEqual(api.requests, 8)
        self.assertEqual(api.login.call_count, 7)

    def test_persistent_503_is_bounded_and_retry_after_is_honored(self):
        api = self.api()
        api.session.request.return_value = response(503, {"error": "temporary"}, {"Retry-After": "20"})
        with patch.object(sync.time, "sleep") as sleep, patch.object(sync.random, "uniform", return_value=0):
            with self.assertRaises(sync.ApiError):
                api.request("GET", "/api/v1/vlans")
        self.assertEqual(api.requests, 8)
        self.assertEqual(sleep.call_count, 7)
        self.assertTrue(all(call.args[0] >= 20 for call in sleep.call_args_list))

    def test_rejects_foreign_pagination_origin_before_sending_token(self):
        api = self.api()
        with self.assertRaises(sync.ApiError):
            api.request("GET", "https://other.invalid/api/v1/devices")
        api.session.request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
