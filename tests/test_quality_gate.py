"""Test the quality gate on synthetic records, not evidence of real findings."""
import copy
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"research"))
import quality_gate as q


class Quality(unittest.TestCase):
    def setUp(self):
        m={"schema_version":1,"hypothesis_id":"fixture","mechanistic_rationale":"fixture hypothesis",
           "falsifiable_prediction":"fixture prediction","claim_scope":"tiny synthetic fixture",
           "nearest_prior_work":"fixture only","baseline_id":"b","candidate_id":"c",
           "baseline_code_sha256":"a"*64,"candidate_code_sha256":"b"*64,
           "phase":"replication","seeds":[1,2,3],"track":"matched_tokens",
           "match":{"metric":"training_tokens","target":10000,"absolute_tolerance":0},
           "primary":{"metric":"val_loss","direction":"lower","minimum_gain":0.1},
           "guards":[{"metric":"recall","direction":"higher","max_degradation":0.02}],"decoder_test":"required"}
        m.update({k:hex(i+1)[2:]*64 for i,k in enumerate(q.FROZEN)})
        self.m=m
        self.rows=self.records()

    def records(self):
        h=q.manifest_digest(self.m)
        rows=[]
        for seed in self.m["seeds"]:
            for role in ["baseline","candidate"]:
                row={"run_id":f"{seed}-{role}","role":role,"seed":seed,"status":"completed",
                    "preregistration_sha256":h,"architecture_id":self.m[role+"_id"],
                    "code_sha256":self.m[role+"_code_sha256"],"evidence_sha256":"f"*64,
                    "checks":{**{k:True for k in q.CHECKS},"decode_equivalence":True},
                    "metrics":{"training_tokens":10000,"val_loss":2 if role=="baseline" else 1.8,
                               "recall":0.9}}
                row.update({k:self.m[k] for k in q.FROZEN})
                rows.append(row)
        return rows

    def result(self): return q.classify(self.m,self.rows)
    def test_replicated(self):
        r=self.result();self.assertEqual(r["classification"],"REPLICATED_DIRECTIONAL")
        self.assertTrue(r["promotion_allowed"]); self.assertFalse(r["publication_allowed"])
    def test_screen_never_promoted(self):
        self.m["phase"]="screen";self.m["seeds"]=[1];self.rows=self.records()
        r=self.result();self.assertEqual(r["classification"],"SCREEN_PROMISING");self.assertFalse(r["promotion_allowed"])
    def test_missing(self):
        self.rows.pop();self.assertEqual(self.result()["classification"],"INCOMPLETE")
    def test_failed(self):
        self.rows[-1]["status"]="failed";self.assertEqual(self.result()["classification"],"INCOMPLETE")
    def test_extra_duplicate(self):
        self.rows.append(copy.deepcopy(self.rows[0]));self.assertEqual(self.result()["classification"],"INVALID")
    def test_baseline_identity(self):
        self.rows[0]["code_sha256"]="c"*64;self.assertEqual(self.result()["classification"],"INVALID")
    def test_changed_protocol(self):
        self.rows[-1]["evaluator_sha256"]="f"*64;self.assertEqual(self.result()["classification"],"INVALID")
    def test_unequal_training(self):
        self.rows[-1]["metrics"]["training_tokens"]=9999;self.assertEqual(self.result()["classification"],"INVALID")
    def test_nan(self):
        self.rows[-1]["metrics"]["val_loss"]=float("nan");self.assertEqual(self.result()["classification"],"INVALID")
    def test_missing_causality(self):
        del self.rows[-1]["checks"]["causality"];self.assertEqual(self.result()["classification"],"INVALID")
    def test_recall_regression(self):
        self.rows[-1]["metrics"]["recall"]=0.5;self.assertEqual(self.result()["classification"],"MIXED_OR_NEGATIVE")
    def test_mixed_seed(self):
        self.rows[-1]["metrics"]["val_loss"]=2.1;self.assertFalse(self.result()["promotion_allowed"])
    def test_insufficient_replication(self):
        self.m["seeds"]=[1,2];self.rows=self.records();self.assertEqual(self.result()["classification"],"INVALID")
    def test_manifest_changed(self):
        self.m["primary"]["minimum_gain"]=0.01;self.assertEqual(self.result()["classification"],"INVALID")

if __name__=="__main__":unittest.main()
