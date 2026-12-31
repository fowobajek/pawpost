"""Frozen representations from ImageNet MobileNet and DINOv2. No model-hub code is executed.

Checkpoint format: https://huggingface.co/facebook/dinov2-small
Layer definitions: https://github.com/huggingface/transformers/blob/v4.46.3/src/transformers/models/dinov2/modeling_dinov2.py
"""
from runtime import *
from data import cache_images,ROOT,frame,split_data
import json,time,sys
from safetensors.torch import load_file

def prepare_dev(size):
    f,_=split_data()
    return cache_images(CACHE/f'dev-{size}.npy',[ROOT/'train'/f'{s}.jpg' for s in frame().Id[f!=2]],size)

class DinoBlock(nn.Module):
    def __init__(self,source,layer):
        super().__init__()
        get=lambda s:source.pop(f'encoder.layer.{layer}.'+s)
        def pair(name,obj):
            obj.weight.data.copy_(get(name+'.weight'));obj.bias.data.copy_(get(name+'.bias'))
            return obj
        self.norm1=pair('norm1',nn.LayerNorm(384,eps=1.e-6))
        self.qkv=nn.Linear(384,1152)
        for key in ['weight','bias']:
            values=[get('attention.attention.'+k+'.'+key) for k in ('query','key','value')]
            getattr(self.qkv,key).data.copy_(torch.cat(values))
        self.fc=pair('attention.output.dense',nn.Linear(384,384))
        self.sa=nn.Parameter(get('layer_scale1.lambda1'))
        self.norm2=pair('norm2',nn.LayerNorm(384,eps=1.e-6))
        self.expand=pair('mlp.fc1',nn.Linear(384,1536))
        self.reduce=pair('mlp.fc2',nn.Linear(1536,384))
        self.sb=nn.Parameter(get('layer_scale2.lambda1'))

    def forward(self,x):
        b,n,c=x.shape
        q,k,v=self.qkv(self.norm1(x)).reshape(b,n,3,6,64).permute(2,0,3,1,4).unbind(0)
        out=F.scaled_dot_product_attention(q,k,v,dropout_p=0.)
        x=x+self.fc(out.transpose(1,2).reshape(b,n,c))*self.sa
        return x+self.reduce(F.gelu(self.expand(self.norm2(x))))*self.sb

class Dino(nn.Module):
    def __init__(self,size,levels=(4,8,10,12)):
        super().__init__()
        path=WEIGHTS/"dinov2-small.safetensors"
        assert sha(path)==WEIGHT_DINO and size%14==0
        data=load_file(str(path))
        grid=size//14
        pos=data.pop('embeddings.position_embeddings')
        patch=pos[:,1:].transpose(1,2).reshape(1,384,37,37)
        resized=F.interpolate(patch,(grid,grid),mode='bicubic',align_corners=False)
        self.register_buffer('pos',resized.flatten(2).transpose(1,2))
        self.register_buffer('cls',pos[:,:1]+data.pop('embeddings.cls_token'))
        data.pop('embeddings.mask_token')
        self.embed=nn.Conv2d(3,384,14,14)
        self.embed.load_state_dict({k:data.pop('embeddings.patch_embeddings.projection.'+k) for k in ('weight','bias')})
        self.blocks=nn.ModuleList(DinoBlock(data,i) for i in range(12))
        self.norm=nn.LayerNorm(384,eps=1e-6)
        self.norm.load_state_dict({k:data.pop('layernorm.'+k) for k in ('weight','bias')})
        assert len(data)==0
        self.levels=levels

    def forward(self,x):
        tokens=self.embed(x).flatten(2).transpose(1,2)+self.pos
        tokens=torch.cat((self.cls.expand(len(x),1,-1),tokens),1)
        features={}
        for i,layer in enumerate(self.blocks,1):
            tokens=layer(tokens)
            if i in self.levels:
                v=self.norm(tokens).float()
                patch=v[:,1:]
                features[f'cls{i}']=v[:,0]
                features[f'pool{i}']=patch.mean(1)
                features[f'max{i}']=patch.amax(1)
                if i in (8,12):
                    # Normalized dispersion and adjacent-patch similarity are useful for groups.
                    features[f'std{i}']=patch.std(1,unbiased=False)
        return features

class MobileFeatures(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers=Mobile().features
    def forward(self,x):
        out={}
        for i,m in enumerate(self.layers):
            x=m(x)
            if i in (4,6,8,11,12):
                z=x.float().flatten(2)
                out[f'pool{i}']=z.mean(2)
                out[f'std{i}']=z.std(2,unbiased=False)
                out[f'max{i}']=z.amax(2)
        return out

@torch.inference_mode()
def extract_images(model,a,path,bs=32,device=DEVICE,half=False):
    model=model.to(device).eval()
    if half:model=model.half()
    start=time.monotonic();spec=None
    for i in range(0,len(a),bs):
        t=norm(inputs(a,np.arange(i,min(len(a),i+bs))),device)
        if half:t=t.half()
        feats=model(torch.cat([t,t.flip(-1)],0))
        if i==0:
            spec={k:int(v.shape[1]) for k,v in feats.items()}
            out=np.lib.format.open_memmap(path.with_suffix('.partial.npy'),mode='w+',dtype='float32',
                                          shape=(len(a),2,sum(spec.values())))
        z=torch.cat(list(feats.values()),dim=1).float().cpu().numpy()
        assert np.isfinite(z).all()
        out[i:i+len(t)]=np.stack(np.split(z,2),1)
        if i in (0,bs*7) or (i//bs)%40==0:
            print(path.name,i+len(t),'of',len(a),round(time.monotonic()-start,1),'sec',flush=True)
    out.flush();del out
    path.with_suffix('.json').write_text(json.dumps(spec))
    path.with_suffix('.partial.npy').replace(path)
    print('done',path.name,round(time.monotonic()-start,1),'sec',flush=True)

def dev(kind,size):
    a=prepare_dev(size)
    path=CACHE/f'{kind}-{size}-dev.npy'
    if path.exists():return
    seed_all(199)
    if kind=='mobile':m=MobileFeatures()
    elif kind=='dino':m=Dino(size)
    else:raise ValueError(kind)
    bs=48 if kind=='mobile' else max(4,16*224**2//size**2)
    extract_images(m,a,path,bs=bs)

if __name__=="__main__":
    for term in sys.argv[1:]:
        kind,size=term.split('-')
        if kind=='images':prepare_dev(int(size))
        else:dev(kind,int(size))
