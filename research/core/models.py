"""Known reference models only. No novel architecture or efficiency claims."""
import torch
from torch import nn
from research.core.data import VOCAB


class AttentionReference(nn.Module):
    """Small causal transformer reference, not yet tuned."""
    def __init__(self,width=64,layers=2,max_length=35):
        super().__init__()
        if width%4: raise ValueError("width must be divisible by four")
        self.embedding=nn.Embedding(VOCAB,width)
        self.position=nn.Embedding(max_length,width)
        block=nn.TransformerEncoderLayer(width,4,4*width,dropout=0.0,batch_first=True,norm_first=True)
        self.blocks=nn.TransformerEncoder(block,layers,enable_nested_tensor=False)
        self.norm=nn.LayerNorm(width)
        self.head=nn.Linear(width,VOCAB)

    def forward(self,tokens):
        length=tokens.shape[1]
        x=self.embedding(tokens)+self.position(torch.arange(length,device=tokens.device))
        mask=torch.ones(length,length,device=tokens.device,dtype=torch.bool).triu(1)
        x=self.blocks(x,mask=mask)
        return self.head(self.norm(x))


class RecurrentReference(nn.Module):
    """Known GRU control, not a newly discovered algorithm."""
    def __init__(self,width=64,layers=2,max_length=35):
        super().__init__()
        self.embedding=nn.Embedding(VOCAB,width)
        self.position=nn.Embedding(max_length,width)
        self.recurrent=nn.GRU(width,width,layers,batch_first=True)
        self.norm=nn.LayerNorm(width)
        self.head=nn.Linear(width,VOCAB)

    def forward(self,tokens):
        length=tokens.shape[1]
        x=self.embedding(tokens)+self.position(torch.arange(length,device=tokens.device))
        x,_=self.recurrent(x)
        return self.head(self.norm(x))


def make_model(name,width=64,layers=2):
    models={"attention_reference":AttentionReference,"recurrent_reference":RecurrentReference}
    if name not in models:
        raise ValueError("Unknown protected model reference")
    return models[name](width=width,layers=layers)
