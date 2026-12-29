"""Deterministic synthetic associative-recall benchmark (not language modeling)."""
from dataclasses import dataclass
import hashlib
import json
import random

BOS, QUERY = 0, 1
KEY_START, VALUE_START, CARDINALITY = 8, 48, 32
VOCAB = 80


@dataclass(frozen=True)
class Example:
    tokens: tuple[int, ...]
    target: int


@dataclass(frozen=True)
class Split:
    name: str
    examples: tuple[Example, ...]
    sha256: str


@dataclass(frozen=True)
class Bundle:
    train: Split
    development: Split
    final_test: Split
    n_pairs: int
    generation_seed: int


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def split_digest(name, examples):
    return hashlib.sha256(canonical({"split":name,
        "examples":[[list(e.tokens),e.target] for e in examples]})).hexdigest()


def example(rng, n_pairs):
    keys = rng.sample(range(KEY_START, KEY_START+CARDINALITY), n_pairs)
    values = rng.sample(range(VALUE_START, VALUE_START+CARDINALITY), n_pairs)
    query = rng.choice(keys)
    tokens=(BOS,)+tuple(x for pair in zip(keys,values) for x in pair)+(QUERY,query)
    return Example(tokens, dict(zip(keys,values))[query])


def verify(bundle):
    """Verify semantics, split hashes and exact-example disjointness.
    Does not claim distributional independence or adversarial isolation.
    """
    seen=set()
    for group in (bundle.train,bundle.development,bundle.final_test):
        if not group.examples or split_digest(group.name,group.examples)!=group.sha256:
            raise ValueError("Empty or modified split")
        for e in group.examples:
            if e.tokens in seen:
                raise ValueError("Duplicate input across or within splits")
            seen.add(e.tokens)
            if len(e.tokens)!=2*bundle.n_pairs+3 or e.tokens[0]!=BOS or e.tokens[-2]!=QUERY:
                raise ValueError("Invalid input layout")
            pairs=e.tokens[1:-2]
            keys,values=pairs[0::2],pairs[1::2]
            if len(set(keys))!=bundle.n_pairs or len(set(values))!=bundle.n_pairs:
                raise ValueError("Duplicate key/value")
            if not all(KEY_START<=k<KEY_START+CARDINALITY for k in keys) or not all(VALUE_START<=v<VOCAB for v in values):
                raise ValueError("Invalid token identity")
            if dict(zip(keys,values)).get(e.tokens[-1])!=e.target:
                raise ValueError("Incorrect target")
    return True


def make_bundle(seed=5107,n_pairs=4,train_n=512,dev_n=128,test_n=128):
    if type(seed) is not int or type(n_pairs) is not int or not 2<=n_pairs<=16:
        raise ValueError("Invalid generator seed/pair count")
    if any(type(n) is not int or not 1<=n<=50000 for n in (train_n,dev_n,test_n)):
        raise ValueError("Invalid split sizes")
    used=set()
    groups=[]
    # Separate pseudorandom streams; exact matches are rejected globally.
    for name,count in (("train",train_n),("development",dev_n),("final_test",test_n)):
        salt=int.from_bytes(hashlib.sha256(f"{seed}:{name}".encode()).digest()[:8],"big")
        rng=random.Random(salt); rows=[]
        while len(rows)<count:
            e=example(rng,n_pairs)
            if e.tokens in used:
                continue
            used.add(e.tokens); rows.append(e)
        examples=tuple(rows)
        groups.append(Split(name,examples,split_digest(name,examples)))
    bundle=Bundle(*groups,n_pairs,seed)
    verify(bundle)
    return bundle


def tokenizer_hash():
    return hashlib.sha256(canonical({"BOS":BOS,"QUERY":QUERY,"KEY_START":KEY_START,
                                    "VALUE_START":VALUE_START,"CARDINALITY":CARDINALITY,"VOCAB":VOCAB})).hexdigest()
