"""Numerical calibration primitive; not connected to active execution authority.

No CLI/agent dispatch. Integrate with a verified protected supervisor and explicit
phase authorization before real training. Local tests use tiny synthetic fixtures.
"""
import math
import random
import time
import torch
from torch.nn import functional as F
from research.core.data import VOCAB
from research.core.evaluator import batch_tensor


def train_reference(model,split,*,seed,steps,batch_size,learning_rate):
    if split.name!="train": raise ValueError("Only train split can enter optimizer")
    if not(type(seed) is int and type(steps) is int and 1<=steps<=10000
           and type(batch_size) is int and 1<=batch_size<=min(256,len(split.examples))
           and 0<learning_rate<=0.01):
        raise ValueError("Invalid fixed calibration protocol")
    # The model is initialized by caller with the same approved seed before creation.
    rng=random.Random(seed)
    optimizer=torch.optim.AdamW(model.parameters(),lr=learning_rate)
    model.train()
    first=last=None; tokens=targets=0
    start=time.monotonic()
    for _ in range(steps):
        x,y=batch_tensor(rng.sample(split.examples,batch_size))
        optimizer.zero_grad(set_to_none=True)
        logits=model(x)[:,-1]
        if logits.shape!=(batch_size,VOCAB): raise ValueError("Malformed logits")
        loss=F.cross_entropy(logits,y)
        if not torch.isfinite(loss): raise ValueError("Non-finite loss")
        loss.backward()
        if not all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters()):
            raise ValueError("Non-finite gradients")
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.0,error_if_nonfinite=True)
        optimizer.step()
        first=float(loss.detach()) if first is None else first
        last=float(loss.detach())
        tokens+=x.numel();targets+=y.numel()
    elapsed=time.monotonic()-start
    return {"training_tokens":tokens,"supervised_targets":targets,"training_steps":steps,
            "training_wall_seconds":elapsed,"first_train_loss":first,"last_train_loss":last,
            "parameters":sum(p.numel() for p in model.parameters()),
            "finite_gradients":True,"training_sha256":split.sha256,
            "input_tokens_per_second":tokens/max(elapsed,1e-9)}
