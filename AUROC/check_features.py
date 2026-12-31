"""Independent CPU control for the frozen reference. Use validation images only."""
from runtime import *
from data import HOME
from features import Dino
from safetensors.torch import load_file
import json

@torch.inference_mode()
def separate_projection(x,raw):
    w=lambda prefix:[raw[prefix+'.'+end] for end in ('weight','bias')]
    x=F.conv2d(x,*w('embeddings.patch_embeddings.projection'),stride=14)
    b,d,h,u=x.shape
    p=raw['embeddings.position_embeddings']
    grid=p[:,1:].reshape(1,37,37,d).permute(0,3,1,2).contiguous()
    pos=F.interpolate(grid,size=(h,u),mode='bicubic',align_corners=False)
    image=x.flatten(2).transpose(1,2)
    full=torch.cat((raw['embeddings.cls_token'].expand(b,-1,-1),image),1)
    x=full+torch.cat([p[:,:1],pos.flatten(2).transpose(1,2)],1)
    feat={}
    def normed(y,name):return F.layer_norm(y,(384,),*w(name),eps=1.e-6)
    for i in range(12):
        src=f'encoder.layer.{i}.'
        x0=normed(x,src+'norm1')
        def proj(k):
            v=F.linear(x0,*w(src+'attention.attention.'+k))
            return v.reshape(b,h*u+1,6,64).transpose(1,2)
        q,k,v=[proj(j) for j in ('query','key','value')]
        attn=(torch.matmul(q,k.transpose(-2,-1))/8).softmax(-1)
        context=torch.matmul(attn,v).transpose(1,2).reshape(b,h*u+1,d)
        x=x+F.linear(context,*w(src+'attention.output.dense'))*raw[src+'layer_scale1.lambda1']
        z=F.gelu(F.linear(normed(x,src+'norm2'),*w(src+'mlp.fc1')))
        x=x+F.linear(z,*w(src+'mlp.fc2'))*raw[src+'layer_scale2.lambda1']
        if i+1 in [4,8,10,12]:
            out=normed(x,'layernorm')
            feat['cls'+str(i+1)]=out[:,0]
            feat['pool'+str(i+1)]=out[:,1:].mean(1)
    return feat

@torch.inference_mode()
def check(size):
    a,y,tr,va=dataset(size)
    idx=va[[0,103,333,1171]]
    data=norm(inputs(a,idx),torch.device('cpu')).contiguous()
    model=Dino(size).eval()
    first=model(data)
    other=separate_projection(data,load_file(str(WEIGHTS/'dinov2-small.safetensors')))
    f=max(float((first[k]-v).abs().max()) for k,v in other.items())
    path=CACHE/f'dino-{size}-dev.npy'
    selected=np.load(path,mmap_mode='r')[idx,0,:]
    layout=json.loads(path.with_suffix('.json').read_text())
    block=torch.cat([first[k] for k in layout],dim=1).numpy()
    assert block.shape==selected.shape
    diff=np.abs(block-selected)
    cosine=F.cosine_similarity(torch.from_numpy(block),torch.from_numpy(selected)).numpy()
    assert f<.01 and np.isfinite(diff).all() and cosine.min()>.99999
    result=dict(side=size,views=4,independent_max=f,accelerator_mean=float(diff.mean()),
                accelerator_max=float(diff.max()),minimum_cosine=float(cosine.min()))
    print(result,flush=True)
    return result

if __name__=="__main__":
    result=[check(n) for n in (224,336)]
    (WORK/'FeatureCheck.json').write_text(json.dumps(result,indent=2)+'\n')
