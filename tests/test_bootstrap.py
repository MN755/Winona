"""No paid usage, network, provider, or real owner grants. Synthetic unit fixtures."""
import copy
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pilot"))
import pilotctl as p


class Grants(unittest.TestCase):
    def setUp(self):
        self.policy, self.digest = p.load_policy()
        self.t = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
        self.g = {
            "schema_version": 1, "grant_id": "fixture", "stage": "F0-smoke",
            "approved_by_owner": True, "approval_ref": "synthetic unit fixture, not real grant",
            "policy_sha256": self.digest, "issued_utc": self.t.isoformat(),
            "expires_utc": (self.t + dt.timedelta(minutes=4)).isoformat(),
            "model": "fixture", "effort": "medium", "speed": "standard",
            "max_wall_seconds": 60, "max_numeric_seconds": 10,
            "max_agent_sessions": 1, "max_jobs": 1, "paid_spend_allowed_usd": 0,
            "pilot_cap_pp": 2.0, "max_stage_quota_pp": 0.2, "pilot_spent_upper_pp": 0.0,
            "global_reserve_pp": 30.0, "global_remaining_pp": 90.0,
            "usage_observed_utc": self.t.isoformat(),
            "usage_reset_utc": (self.t + dt.timedelta(days=1)).isoformat(),
            "nonoverlap_verified": True, "prerequisite_evidence": {}, "prior_receipt_reviews": {}
        }

    def check(self, **updates):
        return p.validate({**self.g, **updates}, self.policy, self.digest, self.t)

    def test_valid(self):
        self.assertEqual(self.check()["numeric_seconds"], 10)

    def test_template_invalid(self):
        with self.assertRaises(p.Rejected):
            p.validate(json.loads((ROOT / "templates/grant.json").read_text()),
                       self.policy, self.digest, self.t)

    def test_rejects_missing_owner(self):
        with self.assertRaises(p.Rejected): self.check(approved_by_owner=False)

    def test_rejects_digest(self):
        with self.assertRaises(p.Rejected): self.check(policy_sha256="bad")

    def test_rejects_overlap(self):
        with self.assertRaises(p.Rejected): self.check(nonoverlap_verified=False)

    def test_rejects_two_jobs(self):
        with self.assertRaises(p.Rejected): self.check(max_jobs=2)

    def test_rejects_fast_mode(self):
        with self.assertRaises(p.Rejected): self.check(speed="fast")

    def test_rejects_paid_spend(self):
        with self.assertRaises(p.Rejected): self.check(paid_spend_allowed_usd=1)

    def test_rejects_exhausted_quota(self):
        with self.assertRaises(p.Rejected): self.check(pilot_spent_upper_pp=1.9)

    def test_rejects_reserve_breach(self):
        with self.assertRaises(p.Rejected): self.check(global_remaining_pp=30.1)

    def test_rejects_unknown_quota(self):
        with self.assertRaises(p.Rejected): self.check(global_remaining_pp=None)

    def test_rejects_nan(self):
        with self.assertRaises(p.Rejected): self.check(max_stage_quota_pp=float("nan"))

    def test_24_minute_snapshot_valid(self):
        self.assertEqual(self.check(usage_observed_utc=(self.t-dt.timedelta(minutes=24)).isoformat())["backend"], "stdlib")

    def test_rejects_expired_manual_snapshot(self):
        with self.assertRaises(p.Rejected):
            self.check(usage_observed_utc=(self.t-dt.timedelta(hours=4)).isoformat())

    def test_rejects_future_snapshot(self):
        with self.assertRaises(p.Rejected):
            self.check(usage_observed_utc=(self.t+dt.timedelta(seconds=1)).isoformat())

    def test_reused_snapshot_requires_margin(self):
        with self.assertRaises(p.Rejected):
            self.check(usage_observed_utc=(self.t-dt.timedelta(minutes=24)).isoformat(), global_remaining_pp=39)

    def test_reused_snapshot_charges_prior_work(self):
        with self.assertRaises(p.Rejected):
            self.check(usage_observed_utc=(self.t-dt.timedelta(minutes=24)).isoformat(),
                       global_remaining_pp=41, pilot_spent_upper_pp=1.1)

    def test_reused_snapshot_cannot_cross_reset(self):
        with self.assertRaises(p.Rejected):
            self.check(usage_observed_utc=(self.t-dt.timedelta(minutes=24)).isoformat(),
                       usage_reset_utc=(self.t+dt.timedelta(seconds=45)).isoformat())

    def test_rejects_expired(self):
        with self.assertRaises(p.Rejected): self.check(expires_utc=self.t.isoformat())

    def test_rejects_reset_crossing(self):
        with self.assertRaises(p.Rejected):
            self.check(usage_reset_utc=(self.t+dt.timedelta(seconds=55)).isoformat())

    def test_rejects_duration_override(self):
        with self.assertRaises(p.Rejected): self.check(max_numeric_seconds=11)

    def test_rejects_disabled_stage(self):
        with self.assertRaises(p.Rejected): self.check(stage="F6")

    def test_rejects_missing_prerequisite(self):
        with self.assertRaises(p.Rejected):
            self.check(stage="F0-control", max_numeric_seconds=60, max_wall_seconds=140)

    def test_accepts_reviewed_prerequisite(self):
        self.assertEqual(self.check(stage="F0-control", max_numeric_seconds=60,
            max_wall_seconds=140, prerequisite_evidence={"F0-smoke":{"decision":"PASS",
            "evidence_ref":"synthetic fixture"}})["backend"], "torch")

    def test_rejects_path_escape_id(self):
        with self.assertRaises(p.Rejected): self.check(grant_id="../outside")

    def test_prior_receipt_unfinished_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path / "previous.json").write_text(json.dumps({"state":"consumed"}))
            with self.assertRaises(p.Rejected): p.check_prior_receipts(self.g, path)

    def test_prior_receipt_reservation_carried(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path / "previous.json").write_text(json.dumps({"state":"finished",
                "grant_id":"previous","reservation_upper_pp":0.3}))
            with self.assertRaises(p.Rejected): p.check_prior_receipts(self.g, path)
            self.g["prior_receipt_reviews"]["previous"] = {"cleanup_verified":True,
                "evidence_ref":"test fixture","usage_reconciled":False}
            with self.assertRaises(p.Rejected): p.check_prior_receipts(self.g, path)
            self.g["pilot_spent_upper_pp"] = 0.3
            p.check_prior_receipts(self.g, path)

    def test_prior_review_measured(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path / "previous.json").write_text(json.dumps({"state":"finished",
                "grant_id":"previous","reservation_upper_pp":0.3}))
            self.g["prior_receipt_reviews"]["previous"] = {"cleanup_verified":True,
                "evidence_ref":"test fixture","usage_reconciled":True,"conservative_upper_pp":0.1}
            self.g["pilot_spent_upper_pp"] = 0.1
            p.check_prior_receipts(self.g, path)

    def test_rejects_unsafe_policy(self):
        policy = copy.deepcopy(self.policy)
        policy["subagents"] = True
        with self.assertRaises(p.Rejected): p.validate(self.g, policy, self.digest, self.t)


class Supervisor(unittest.TestCase):
    def test_normal_exit(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "child.log"
            result = p.supervise([sys.executable, "-c", "print('ok')"], log, 3, 1)
            self.assertEqual(result["child_exit_code"], 0)
            self.assertEqual(result["reason"], "child_exit")
            self.assertIn("ok", log.read_text())

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "child.log"
            result = p.supervise([sys.executable, "-c", "import time; time.sleep(30)"], log, 2, 1)
            self.assertEqual(result["reason"], "wall_timeout")
            self.assertNotEqual(result["child_exit_code"], 0)
            self.assertLess(result["supervised_wall_seconds"], 4)


if __name__ == "__main__":
    unittest.main()
