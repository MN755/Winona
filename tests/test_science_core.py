"""Deterministic foundation and optional CPU Torch fixtures; not scientific evidence."""
import dataclasses
import importlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.core import data
from research.core.ledger import Ledger, Rejected
import test_quality_gate as fixtures


class DataTests(unittest.TestCase):
    def test_deterministic_and_disjoint(self):
        a=data.make_bundle(train_n=48,dev_n=16,test_n=16)
        b=data.make_bundle(train_n=48,dev_n=16,test_n=16)
        self.assertEqual(a,b);self.assertTrue(data.verify(a))
        self.assertNotEqual(a.train.sha256,a.final_test.sha256)
        self.assertEqual(len({e.tokens for s in (a.train,a.development,a.final_test) for e in s.examples}),80)

    def test_different_seed(self):
        a=data.make_bundle(seed=1,train_n=5,dev_n=5,test_n=5)
        b=data.make_bundle(seed=2,train_n=5,dev_n=5,test_n=5)
        self.assertNotEqual(a.train.sha256,b.train.sha256)

    def test_tamper_rejected(self):
        b=data.make_bundle(train_n=5,dev_n=5,test_n=5)
        rows=list(b.train.examples)
        rows[0]=dataclasses.replace(rows[0],target=data.VOCAB+1)
        tampered=dataclasses.replace(b.train,examples=tuple(rows))
        with self.assertRaises(ValueError):data.verify(dataclasses.replace(b,train=tampered))

    def test_duplicate_rejected_even_when_rehashed(self):
        b=data.make_bundle(train_n=5,dev_n=5,test_n=5)
        rows=(b.train.examples[0],)+b.development.examples[1:]
        bad=data.Split("development",rows,data.split_digest("development",rows))
        with self.assertRaises(ValueError):data.verify(dataclasses.replace(b,development=bad))

    def test_invalid_scope(self):
        with self.assertRaises(ValueError):data.make_bundle(n_pairs=0)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.ledger=Ledger(self.root)
        f=fixtures.Quality()
        f.setUp()
        self.m=f.m; self.rows=f.rows
        self.digest=self.ledger.register(self.m)

    def tearDown(self):
        self.ledger.close();self.temp.cleanup()

    def record(self,row):
        self.ledger.reserve(self.digest,row["seed"],row["role"],row["run_id"])
        path=self.root/(row["run_id"]+".json")
        path.write_text(json.dumps(row))
        self.ledger.finish(row["run_id"],path.name)
        return path

    def test_classification_bound_to_artifacts(self):
        paths=[self.record(r) for r in self.rows]
        self.assertEqual(self.ledger.assess(self.digest)["classification"],"REPLICATED_DIRECTIONAL")
        paths[0].write_text("{}")
        self.assertEqual(self.ledger.assess(self.digest)["classification"],"INVALID")

    def test_reserved_but_unfinished_not_promoted(self):
        self.ledger.reserve(self.digest,1,"baseline","unfinished")
        self.assertEqual(self.ledger.assess(self.digest)["classification"],"INCOMPLETE")

    def test_duplicate_and_out_of_scope(self):
        self.ledger.reserve(self.digest,1,"baseline","fixture")
        with self.assertRaises(Rejected):self.ledger.reserve(self.digest,1,"baseline","duplicate")
        with self.assertRaises(Rejected):self.ledger.reserve(self.digest,900,"candidate","outside")

    def test_immutable_plan(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.ledger.db.execute("UPDATE plans SET manifest='{}' WHERE digest=?",(self.digest,))
        self.ledger.db.rollback()

    def test_cannot_overwrite_outcome(self):
        r=self.rows[0];path=self.record(r)
        with self.assertRaises(Rejected):self.ledger.finish(r["run_id"],path.name)

    def test_missing_artifact(self):
        path=self.record(self.rows[0]);path.unlink()
        self.assertEqual(self.ledger.assess(self.digest)["classification"],"INVALID")

    def test_failed_record_retained(self):
        r={**self.rows[0],"status":"failed"}
        self.record(r)
        result=self.ledger.assess(self.digest)
        self.assertEqual(result["classification"],"INCOMPLETE")
        self.assertEqual(result["failed_runs"],[r["run_id"]])


@unittest.skipUnless(importlib.util.find_spec("torch") is not None,"CPU PyTorch missing in local workspace")
class TorchFixtures(unittest.TestCase):
    def setUp(self):
        import torch
        torch.manual_seed(42)
        self.torch=torch
        self.previous_threads=torch.get_num_threads()
        torch.set_num_threads(1)
        self.bundle=data.make_bundle(train_n=16,dev_n=8,test_n=8,n_pairs=2)

    def tearDown(self):
        self.torch.set_num_threads(self.previous_threads)

    def test_reference_shapes_and_causality(self):
        from research.core.models import make_model
        from research.core.evaluator import check_causality
        for name in ("attention_reference","recurrent_reference"):
            with self.subTest(name=name):
                self.assertTrue(check_causality(make_model(name,width=16,layers=1),self.bundle.train.examples[:3]))

    def test_tiny_fixed_budget_and_independent_eval(self):
        from research.core.models import make_model
        from research.core.trainer import train_reference
        from research.core.evaluator import evaluate
        for name in ("attention_reference","recurrent_reference"):
            with self.subTest(name=name):
                self.torch.manual_seed(42)
                m=make_model(name,width=16,layers=1)
                stats=train_reference(m,self.bundle.train,seed=42,steps=3,batch_size=4,learning_rate=0.001)
                self.assertEqual(stats["training_tokens"],3*4*len(self.bundle.train.examples[0].tokens))
                self.assertEqual(stats["supervised_targets"],12)
                self.assertTrue(stats["finite_gradients"])
                old={k:v.clone() for k,v in m.state_dict().items()}
                result=evaluate(m,self.bundle.development,batch_size=4)
                self.assertEqual(result["examples"],8)
                self.assertTrue(all(self.torch.equal(v,m.state_dict()[k]) for k,v in old.items()))
                with self.assertRaises(ValueError):evaluate(m,self.bundle.train)
                with self.assertRaises(ValueError):
                    train_reference(m,self.bundle.final_test,seed=42,steps=1,batch_size=2,learning_rate=.001)

if __name__=="__main__":unittest.main()
