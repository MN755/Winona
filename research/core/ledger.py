"""Host-local immutable experiment registration and artifact receipts.

This is a deterministic foundation, not an execution authorization or remote lease.
Only the future protected worker/evaluator may write valid evidence in production.
"""
import hashlib
import json
from pathlib import Path
import sqlite3
from research import quality_gate as q


class Rejected(ValueError):
    pass


def encoded(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)


def require(condition,message):
    if not condition:
        raise Rejected(message)


class Ledger:
    def __init__(self, private_root):
        self.root=Path(private_root).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.root/"science.sqlite3",timeout=5)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS plans(
          digest TEXT PRIMARY KEY, manifest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(
          id TEXT PRIMARY KEY, plan TEXT NOT NULL REFERENCES plans(digest),
          seed INTEGER NOT NULL, role TEXT NOT NULL,
          UNIQUE(plan,seed,role));
        CREATE TABLE IF NOT EXISTS outcomes(
          attempt TEXT PRIMARY KEY REFERENCES attempts(id),
          artifact TEXT NOT NULL, digest TEXT NOT NULL, record TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS no_plan_update BEFORE UPDATE ON plans BEGIN SELECT RAISE(ABORT,'immutable plan'); END;
        CREATE TRIGGER IF NOT EXISTS no_plan_delete BEFORE DELETE ON plans BEGIN SELECT RAISE(ABORT,'immutable plan'); END;
        CREATE TRIGGER IF NOT EXISTS no_attempt_update BEFORE UPDATE ON attempts BEGIN SELECT RAISE(ABORT,'immutable attempt'); END;
        CREATE TRIGGER IF NOT EXISTS no_attempt_delete BEFORE DELETE ON attempts BEGIN SELECT RAISE(ABORT,'immutable attempt'); END;
        CREATE TRIGGER IF NOT EXISTS no_outcome_update BEFORE UPDATE ON outcomes BEGIN SELECT RAISE(ABORT,'immutable outcome'); END;
        CREATE TRIGGER IF NOT EXISTS no_outcome_delete BEFORE DELETE ON outcomes BEGIN SELECT RAISE(ABORT,'immutable outcome'); END;
        """)
        self.db.commit()

    def close(self):
        self.db.close()

    def register(self,manifest):
        digest=q.validate_manifest(manifest)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO plans(digest,manifest) VALUES(?,?)",(digest,encoded(manifest)))
        return digest

    def manifest(self,digest):
        row=self.db.execute("SELECT manifest FROM plans WHERE digest=?",(digest,)).fetchone()
        require(row is not None,"Unknown registered plan")
        result=json.loads(row[0])
        require(q.manifest_digest(result)==digest,"Stored manifest hash mismatch")
        return result

    def reserve(self,digest,seed,role,attempt):
        """Consume a planned pair once. No retries that erase failed evidence."""
        m=self.manifest(digest)
        require(type(seed) is int and seed in m["seeds"] and role in ("baseline","candidate"),
                "Attempt outside preregistered plan")
        require(isinstance(attempt,str) and 0<len(attempt)<=128 and "/" not in attempt and ".." not in attempt,
                "Invalid attempt ID")
        try:
            with self.db:
                self.db.execute("INSERT INTO attempts(id,plan,seed,role) VALUES(?,?,?,?)",(attempt,digest,seed,role))
        except sqlite3.IntegrityError as exc:
            raise Rejected("Attempt or seed/role already reserved") from exc

    def artifact(self,relative):
        p=(self.root/relative).resolve()
        require(p.is_relative_to(self.root) and p.is_file(),"Artifact must be a real private file")
        require(p.stat().st_size<=2*1024*1024,"Unexpected evidence JSON size")
        raw=p.read_bytes()
        return json.loads(raw),hashlib.sha256(raw).hexdigest()

    def finish(self,attempt,relative):
        row=self.db.execute("SELECT plan,seed,role FROM attempts WHERE id=?",(attempt,)).fetchone()
        require(row is not None,"Attempt not reserved")
        plan,seed,role=row
        m=self.manifest(plan)
        record,digest=self.artifact(relative)
        require(isinstance(record,dict),"Invalid evidence record")
        require(record.get("run_id")==attempt and record.get("seed")==seed and record.get("role")==role
                and record.get("preregistration_sha256")==plan,"Evidence does not match reservation")
        require(record.get("architecture_id")==m[role+"_id"] and record.get("code_sha256")==m[role+"_code_sha256"],
                "Evidence architecture identity mismatch")
        require(record.get("status") in ("completed","failed","interrupted"),"Missing terminal status")
        # Bind to bytes actually present, not a hash supplied by the record producer.
        record={**record,"evidence_sha256":digest}
        try:
            with self.db:
                self.db.execute("INSERT INTO outcomes(attempt,artifact,digest,record) VALUES(?,?,?,?)",
                                (attempt,str(relative),digest,encoded(record)))
        except sqlite3.IntegrityError as exc:
            raise Rejected("Outcome already committed") from exc

    def assess(self,plan):
        m=self.manifest(plan)
        rows=[]
        for relative,digest,record in self.db.execute(
            "SELECT o.artifact,o.digest,o.record FROM outcomes o JOIN attempts a ON a.id=o.attempt WHERE a.plan=?",
            (plan,)):
            try:
                raw,actual=self.artifact(relative)
                persisted=json.loads(record)
            except (OSError, ValueError, TypeError):
                return {"classification":"INVALID","reason":"Evidence artifact missing or unreadable",
                        "promotion_allowed":False,"publication_allowed":False}
            if actual!=digest or {**raw,"evidence_sha256":actual}!=persisted:
                return {"classification":"INVALID","reason":"Evidence artifact changed","promotion_allowed":False,
                        "publication_allowed":False}
            rows.append(persisted)
        return q.classify(m, rows)
