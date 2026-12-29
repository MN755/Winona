"""Controlled independent evaluator for the synthetic task."""
import torch
from torch.nn import functional as F
from research.core.data import VOCAB


def batch_tensor(examples):
    if not examples: raise ValueError("Empty batch")
    return (torch.tensor([e.tokens for e in examples],dtype=torch.long),
            torch.tensor([e.target for e in examples],dtype=torch.long))


def check_causality(model, examples):
    """Compare all prefix logits with a perturbed suffix and prefix-only pass.
    Prefix recomputation is NOT an efficient incremental decoding implementation.
    """
    model.eval()
    x,_=batch_tensor(examples)
    with torch.no_grad():
        y=model(x)
        if y.shape!=(*x.shape,VOCAB) or not torch.isfinite(y).all():
            return False
        k=x.shape[1]//2
        altered=x.clone()
        altered[:,k:]=(altered[:,k:]+1)%VOCAB
        return (torch.allclose(y[:,:k],model(altered)[:,:k],atol=1e-5,rtol=1e-5) and
                torch.allclose(y[:,:k],model(x[:,:k]),atol=1e-5,rtol=1e-5))


def evaluate(model, split, batch_size=32):
    if split.name not in ("development","final_test"):
        raise ValueError("Evaluator may not score training split")
    if not 1<=batch_size<=256: raise ValueError("Invalid evaluation batch size")
    model.eval()
    loss_sum=0.0; correct=0; n=0
    with torch.no_grad():
        for i in range(0,len(split.examples),batch_size):
            x,y=batch_tensor(split.examples[i:i+batch_size])
            logits=model(x)[:,-1]
            if logits.shape!=(len(y),VOCAB) or not torch.isfinite(logits).all():
                raise ValueError("Malformed or non-finite logits")
            loss_sum+=float(F.cross_entropy(logits,y,reduction="sum"))
            correct+=int((logits.argmax(dim=-1)==y).sum())
            n+=len(y)
    return {"heldout_loss":loss_sum/n,"recall_accuracy":correct/n,"examples":n,
            "split":split.name,"evaluation_data_sha256":split.sha256,
            "uniform_vocab_loss":float(torch.log(torch.tensor(float(VOCAB))))}
