"""Local setup. The only optional path is an isolated directory for vision and safetensors."""
import sys,os
from pathlib import Path
_DIR=Path(__file__).resolve().parents[1]/'private/lift'
sys.path.insert(0,str(_DIR/'packages'))
for key,val in {'VECLIB_MAXIMUM_THREADS':4,'OMP_NUM_THREADS':4,'OPENBLAS_NUM_THREADS':1,'HF_HUB_DISABLE_TELEMETRY':1,'TORCH_HOME':_DIR/'torch','XDG_CACHE_HOME':_DIR/'cache','MPLCONFIGDIR':_DIR/'mpl','MPLBACKEND':'Agg'}.items():os.environ.setdefault(key,str(val))
import torch
import numpy as np
from torch import nn
import torch.nn.functional as F
from data import SEED,WORK,WEIGHTS,MODELS,CACHE,sha,dataset
from sklearn.metrics import roc_auc_score,average_precision_score
from torchvision.models import mobilenet_v3_small,mobilenet_v3_large
torch.set_num_threads(4)
DEVICE=torch.device('cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu')
MEAN=torch.tensor([.485,.456,.406]).reshape(1,3,1,1)
STD=torch.tensor([.229,.224,.225]).reshape(1,3,1,1)
WEIGHT_MNV3='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
WEIGHT_DINO='ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1'
WEIGHT_LARGE='5c1a416349c4cf298f2a6a5e2600ed0ee55e604713578f5e74e6bc8bcaef7997'

def sync():
    if DEVICE.type=='mps':torch.mps.synchronize()
    if DEVICE.type=='cuda':torch.cuda.synchronize()

def seed_all(seed):
    torch.manual_seed(seed)
    np.random.seed(seed%(2**32-1))

def inputs(a,idx):
    # np advanced indexing makes writable, contiguous NHWC.
    return torch.from_numpy(a[idx]).permute(0,3,1,2).float().div_(255.)

def norm(x,device=DEVICE):
    z=x.sub(MEAN).div_(STD)
    return z.to(device,memory_format=torch.channels_last if device.type=='cpu' else torch.contiguous_format)

class Mobile(nn.Module):
    def __init__(self,pre=True,drop=.20,out=9,arch='small'):
        super().__init__()
        assert arch in ('small','large')
        original=mobilenet_v3_small() if arch=='small' else mobilenet_v3_large()
        if pre:
            checksum=WEIGHT_MNV3 if arch=='small' else WEIGHT_LARGE
            file=WEIGHTS/f"mobilenet_v3_{arch}-{checksum[:8]}.pth"
            assert sha(file)==checksum
            original.load_state_dict(torch.load(file,map_location='cpu',weights_only=True))
        self.features=original.features
        self.drop=nn.Dropout(drop)
        self.head=nn.Linear(576 if arch=='small' else 960,out)
        nn.init.normal_(self.head.weight,std=.01)
        nn.init.zeros_(self.head.bias)
    def forward(self,x):
        return self.head(self.drop(self.features(x).mean((2,3))))

def weights(path):
    state=torch.load(path,weights_only=True,map_location='cpu')
    dim,inch=state['head.weight'].shape
    model=Mobile(False,out=dim,arch='small' if inch==576 else 'large')
    model.load_state_dict(state)
    return model.eval()

def primary(z):
    """Blend the portrait logit with the log-odds of success vs. any specific exclusion."""
    if z.shape[-1]==9:return z
    assert z.shape[-1] in (14,15)
    direct=z[...,:9].copy()
    direct[...,0]=.5*(direct[...,0]+z[...,9]-np.logaddexp.reduce(z[...,10:14],axis=-1))
    if z.shape[-1]==15:
        # A group cannot be a portrait. Combine the two direct estimates
        # with P(non-group) P(portrait | non-group), expressed as log odds.
        g=z[...,3];c=z[...,14]
        conditional=-np.logaddexp(np.logaddexp(g,-c),g-c)
        direct[...,0]=.5*(direct[...,0]+conditional)
    return direct

@torch.inference_mode()
def predict(m,a,rows=None,bs=64,device=DEVICE):
    rows=np.arange(len(a)) if rows is None else rows
    m.eval().to(device)
    if device.type=='cpu':m.to(memory_format=torch.channels_last)
    pairs=[]
    for i in range(0,len(rows),bs):
        t=norm(inputs(a,rows[i:i+bs]),device)
        r=m(torch.cat((t,t.flip(-1)),0)).float()
        pairs.append(torch.stack(r.chunk(2),dim=1).cpu().numpy())
    z=np.concatenate(pairs)
    assert np.isfinite(z).all() and len(z)==len(rows)
    return z # [N, 2, outputs], raw logits for unflipped and flipped images

def quality(y,z):
    return {'auc':round(roc_auc_score(y,z),9),'ap':round(average_precision_score(y,z),9)}

