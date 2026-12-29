"""Read-only scientific-core readiness report; no research training."""
import importlib.util
import json
from research.core.data import make_bundle, tokenizer_hash, verify


def main():
    b=make_bundle()
    print(json.dumps({"scope":"synthetic_core_readiness_not_scientific_evidence",
                      "split_integrity":verify(b),"torch_importable":importlib.util.find_spec("torch") is not None,
                      "tokenizer_sha256":tokenizer_hash(),"n_pairs":b.n_pairs,
                      "splits":{s.name:{"count":len(s.examples),"sha256":s.sha256}
                                for s in (b.train,b.development,b.final_test)},
                      "candidate_training_authorized":False},indent=2))

if __name__=="__main__": main()
