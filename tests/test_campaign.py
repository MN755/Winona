"""Synthetic fixtures. Never creates a real authorization or runs hosted training."""
import datetime as dt
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"pilot"))
import campaignctl as c
import pilotctl as p
import quota_snapshot as q


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.policy,self.digest=p.load_policy()
        self.t=dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)
        self.env={"schema_version":1,"campaign_id":"fixture","approved_by_owner":True,
                  "approval_ref":"synthetic test only","delegate_local_pass_verification":True,
                  "policy_sha256":self.digest,"issued_utc":self.t.isoformat(),
                  "expires_utc":(self.t+dt.timedelta(hours=3)).isoformat(),
                  "model":"fixture","effort":"medium","speed":"standard","nonoverlap_verified":True,
                  "paid_spend_allowed_usd":0,"max_agent_sessions":1,"pilot_cap_pp":8,
                  "pilot_spent_upper_pp":5,"global_reserve_pp":30,"global_remaining_pp":99,
                  "usage_observed_utc":(self.t-dt.timedelta(minutes=20)).isoformat(),
                  "usage_reset_utc":(self.t+dt.timedelta(days=1)).isoformat(),
                  "stages":[{"stage":"F5-local","quota_reservation_pp":1,"max_wall_seconds":240},
                            {"stage":"F2","quota_reservation_pp":2,"max_wall_seconds":7500}]}

    def check(self,**updates):
        return c.check_envelope({**self.env,**updates},self.policy,self.digest,self.t)

    def test_finite_sequence(self):
        self.assertEqual(self.check(),(3,7740))

    def test_rejects_unapproved_delegation(self):
        with self.assertRaises(p.Rejected): self.check(delegate_local_pass_verification=False)

    def test_rejects_extra_budget(self):
        with self.assertRaises(p.Rejected): self.check(pilot_cap_pp=7)

    def test_rejects_expired_window(self):
        with self.assertRaises(p.Rejected):
            self.check(usage_observed_utc=(self.t-dt.timedelta(hours=2)).isoformat())

    def test_rejects_expiry_shorter_than_whole_sequence(self):
        with self.assertRaises(p.Rejected): self.check(expires_utc=(self.t+dt.timedelta(hours=1)).isoformat())

    def test_rejects_duplicate_stage(self):
        with self.assertRaises(p.Rejected): self.check(stages=[self.env["stages"][0]]*2)

    def test_rejects_reserve_breach(self):
        with self.assertRaises(p.Rejected): self.check(global_remaining_pp=47)

    def test_rejects_reset_crossing(self):
        with self.assertRaises(p.Rejected): self.check(usage_reset_utc=(self.t+dt.timedelta(hours=1)).isoformat())

    def unmetered(self,**overrides):
        return {**self.env,"accounting_mode":"finite_unmetered",
                "accept_unverified_global_reserve":True,
                "telemetry_status":"UNAVAILABLE","telemetry_evidence_ref":"synthetic unavailable fixture",
                "global_remaining_pp":None,"usage_observed_utc":None,**overrides}

    def test_unmetered_without_snapshot(self):
        self.assertEqual(c.check_envelope(self.unmetered(),self.policy,self.digest,self.t),(3,7740))

    def test_unmetered_requires_explicit_risk_acceptance(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(accept_unverified_global_reserve=False),self.policy,self.digest,self.t)

    def test_unmetered_requires_absence_evidence(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(telemetry_status="UNKNOWN"),self.policy,self.digest,self.t)

    def test_unmetered_does_not_accept_a_fake_current_reading(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(global_remaining_pp=99),self.policy,self.digest,self.t)

    def test_unmetered_rejects_extended_deadline(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(expires_utc=(self.t+dt.timedelta(hours=4)).isoformat()),self.policy,self.digest,self.t)

    def test_unmetered_rejects_reset_crossing(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(usage_reset_utc=(self.t+dt.timedelta(hours=1)).isoformat()),self.policy,self.digest,self.t)

    def test_unmetered_rejects_budget_increase(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(pilot_cap_pp=9),self.policy,self.digest,self.t)

    def test_unmetered_rejects_unapproved_stage(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(stages=[{"stage":"F1","quota_reservation_pp":1,"max_wall_seconds":2100}]),self.policy,self.digest,self.t)

    def test_unmetered_rejects_excess_per_stage(self):
        with self.assertRaises(p.Rejected):
            c.check_envelope(self.unmetered(stages=[{"stage":"F5-local","quota_reservation_pp":2,"max_wall_seconds":240}]),self.policy,self.digest,self.t)

    def test_unmetered_grant_preserves_unknown_and_links_campaign(self):
        env=self.unmetered()
        g=c.derive(env,env["stages"][0],1,self.policy,self.digest,{},
                   {"F1":{"decision":"PASS","evidence_ref":"synthetic receipt"}},5,self.t)
        self.assertEqual(g["accounting_mode"],"finite_unmetered")
        self.assertIsNone(g["global_remaining_pp"])
        self.assertIsNone(g["usage_observed_utc"])
        self.assertEqual(g["campaign_id"],env["campaign_id"])
        del g["campaign_envelope_sha256"]
        with self.assertRaises(p.Rejected): p.validate(g,self.policy,self.digest,self.t)

    def test_derived_requires_pass(self):
        with self.assertRaises(p.Rejected):
            c.derive(self.env,self.env["stages"][0],1,self.policy,self.digest,{}, {},5,self.t)
        grant=c.derive(self.env,self.env["stages"][0],1,self.policy,self.digest,{},
                       {"F1":{"decision":"PASS","evidence_ref":"synthetic receipt"}},5,self.t)
        self.assertEqual(grant["max_numeric_seconds"],60)
        self.assertEqual(grant["pilot_spent_upper_pp"],5)

    def test_entire_sequence_consumed_once(self):
        self.assert_sequence(self.env,"ESTIMATED_FROM_SNAPSHOT")

    def test_unmetered_sequence_consumed_once(self):
        self.assert_sequence(self.unmetered(),"NOT_VERIFIABLE")

    def assert_sequence(self,env,reserve_verification):
        # Exercise real controller and journals with a fake numerical executor.
        # All private directories and values are temporary synthetic fixtures.
        with tempfile.TemporaryDirectory() as d:
            private=Path(d)/".winona-private"
            for name in ("campaigns","receipts","runs"):
                (private/name).mkdir(parents=True)
            path=private/"campaigns"/"approved.json"
            path.write_text(json.dumps(env))
            started=[]
            def proof(gid,sid,pp):
                stage=self.policy["stages"][sid]
                root=private/"runs"/gid
                root.mkdir()
                config={"identity":{"backend":stage["backend"]},"duration_seconds":stage["numeric_seconds"],
                        "threads":stage["threads"]}
                (root/"config.json").write_text(json.dumps({"config":config}))
                digest=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
                (root/"summary.json").write_text(json.dumps({"status":"completed",
                    "elapsed_seconds":stage["numeric_seconds"],"step":10,"units":100,"config_sha256":digest}))
                (root/"checkpoint.pt").write_bytes(b"fixture")
                if stage.get("kind")=="recovery":
                    (root/"recovery_evidence.json").write_text(json.dumps({"status":"PASS",
                        "scope":"same_vm_process_restart"}))
                (private/"receipts"/(gid+".json")).write_text(json.dumps({"grant_id":gid,"stage":sid,
                    "state":"finished","reason":"child_exit","child_exit_code":0,
                    "stage_workload_completed":True,"reservation_upper_pp":pp}))
            proof("old","F1",5)
            def fake_execute(grant_path):
                grant=json.loads(grant_path.read_text())
                p.validate(grant,self.policy,self.digest,self.t)
                started.append(grant["stage"])
                proof(grant["grant_id"],grant["stage"],grant["max_stage_quota_pp"])
                return 0
            with patch.object(p,"PRIVATE",private), patch.object(p,"now",return_value=self.t), \
                 patch.object(p,"execute",side_effect=fake_execute):
                self.assertEqual(c.run(path),0)
                self.assertEqual(started,["F5-local","F2"])
                state=json.loads((private/"campaign-journals"/"fixture.json").read_text())
                self.assertEqual(state["cumulative_reserved_pp"],8)
                self.assertEqual(state["outcome"],"PASS")
                self.assertEqual(state["reserve_verification"],reserve_verification)
                with self.assertRaises(p.Rejected): c.run(path)
                self.assertEqual(started,["F5-local","F2"])

    def test_verified_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            private=Path(d); (private/"receipts").mkdir(); (private/"runs"/"old").mkdir(parents=True)
            (private/"receipts"/"old.json").write_text(json.dumps({
                "grant_id":"old","stage":"F1","state":"finished","reason":"child_exit",
                "child_exit_code":0,"stage_workload_completed":True,"reservation_upper_pp":3}))
            summary=private/"runs"/"old"/"summary.json"
            config={"identity":{"backend":"torch"},"duration_seconds":1800,"threads":2}
            (summary.parent/"config.json").write_text(json.dumps({"config":config}))
            (summary.parent/"checkpoint.pt").write_bytes(b"fixture, not a model")
            checksum=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
            summary.write_text(json.dumps({"status":"completed","elapsed_seconds":1800,"step":1,"units":10,
                                          "config_sha256":checksum}))
            reviews,stages,charged=c.verified_local(private,self.policy)
            self.assertEqual(charged,3)
            self.assertEqual(stages["F1"]["decision"],"PASS")
            self.assertFalse(reviews["old"]["usage_reconciled"])
            summary.write_text(json.dumps({"status":"interrupted"}))
            with self.assertRaises(p.Rejected): c.verified_local(private,self.policy)


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        self.t=dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)
        self.bucket={"limitId":"fixture","primary":{"usedPercent":5,"windowDurationMins":10080,
                    "resetsAt":(self.t+dt.timedelta(days=6)).timestamp()},"secondary":None}
        self.r={"result":{"rateLimits":self.bucket}}
    def test_weekly(self):
        self.assertEqual(q.normalize(self.r,self.t.isoformat(),"fixture")["global_remaining_pp"],95)
    def test_missing_bucket(self):
        with self.assertRaises(ValueError): q.normalize(self.r,self.t.isoformat(),"other")
    def test_non_weekly(self):
        self.bucket["primary"]["windowDurationMins"]=60
        with self.assertRaises(ValueError): q.normalize(self.r,self.t.isoformat(),"fixture")
    def test_reached(self):
        self.bucket["rateLimitReachedType"]="fixture"
        with self.assertRaises(ValueError): q.normalize(self.r,self.t.isoformat(),"fixture")


class RecoveryIntegration(unittest.TestCase):
    def test_stdlib_interruption_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            run=Path(d)/"run"
            result=subprocess.run([sys.executable,str(ROOT/"pilot"/"recovery_trial.py"),
                "--run-dir",str(run),"--backend","stdlib","--duration-seconds","6",
                "--threads","1","--rss-limit-mib","1024","--min-free-mib","128","--interrupt-after","2"],
                capture_output=True,text=True,timeout=40)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout)
            e=json.loads((run/"recovery_evidence.json").read_text())
            self.assertEqual(e["status"],"PASS")
            self.assertEqual(e["interrupted_step"],e["resumed_step"])
            self.assertGreater(e["final_step"],e["resumed_step"])
            self.assertEqual(e["fresh_task_restore"],"NOT_TESTED")


if __name__=="__main__":
    unittest.main()
