"""Fold BN, quantize per output channel and verify serialization on validation data."""
from runtime import *
from data import TAGS,HOME
from calibrate import fit,apply
from torch.nn.utils.fusion import fuse_conv_bn_eval
from torchvision.models.mobilenetv3 import InvertedResidual
from torchvision.ops.misc import SqueezeExcitation
from scipy.special import expit
import base64,zlib,gzip,json,sys,hashlib,time,copy
EXPORT=WORK/'exports'
EXPORT.mkdir(exist_ok=True)

def encode(x):
    return base64.b64encode(x.tobytes(order='C')).decode('ascii')

def packed(x):
    return json.dumps(x,separators=(',',':'),allow_nan=False).encode()

@torch.no_grad()
def quant(layer,bits):
    assert bits in (8,16)
    w=layer.weight.detach().cpu().numpy()
    b=layer.bias.detach().cpu().numpy()
    co,ci=w.shape[:2]; kernel=w.shape[-1] if w.ndim==4 else 1
    flat=w.reshape(co,-1)
    peak=2**(bits-1)-1
    scale=(abs(flat).max(1).clip(1.e-10)/peak).astype('<f4')
    dtype='i1' if bits==8 else '<i2'
    q=np.round(flat/scale[:,None]).clip(-peak,peak).astype(dtype).reshape(w.shape)
    # Write H,W,I,O layout. The depthwise input count per group is one.
    blob=q.transpose(2,3,1,0) if w.ndim==4 else q.T
    result=dict(k=int(kernel),ci=int(ci),co=int(co),bits=bits,b=encode(b.astype('<f4')),s=encode(scale),w=encode(blob))
    # Rebuild from bytes so the validation run includes encoding and axis order.
    return result

def unpack(layer,d,bits):
    w=np.frombuffer(base64.b64decode(d['w']),dtype='i1' if bits==8 else '<i2')
    s=np.frombuffer(base64.b64decode(d['s']),'<f4')
    b=np.frombuffer(base64.b64decode(d['b']),'<f4')
    shape=layer.weight.shape
    w=(w.reshape(-1,len(s))*s[None,:]).reshape(d['k'],d['k'],d['ci'],d['co'])
    with torch.no_grad():
        layer.weight.copy_(torch.from_numpy(w.transpose(3,2,0,1).reshape(tuple(shape))))
        layer.bias.copy_(torch.tensor(b.copy()))
    assert np.isfinite(w).all() and np.isfinite(b).all()

def package(model,size,bits=8,spec=None):
    """Return a serialized network graph and the corresponding PyTorch model."""
    blocks=[]
    m=copy.deepcopy(model).cpu().eval()
    mac=0;count=0;n=size
    def layer(part,existing,area):
        nonlocal mac,count
        # Mode 9 means mixed precision. Protect early edge filters, depthwise
        # convolutions and the output head while keeping most pointwise layers at 8 bits.
        use=(16 if i<=4 or isinstance(part,nn.Linear) or part.groups>1 else 8) if bits==9 else bits
        d=quant(part,use) if existing is None else existing
        assert use==d['bits']
        unpack(part,d,use)
        mac+=int(part.weight.numel()*area)
        count+=int(part.weight.numel()+part.bias.numel())
        return d
    for i,stage in enumerate(m.features):
        residual=isinstance(stage,InvertedResidual)
        modules=stage.block if residual else [stage]
        block={'skip':bool(residual and stage.use_res_connect),'layers':[]}
        for j,module in enumerate(modules):
            record=spec['blocks'][i]['layers'][j] if spec is not None else None
            if isinstance(module,SqueezeExcitation):
                assert isinstance(module.activation,nn.ReLU) and isinstance(module.scale_activation,nn.Hardsigmoid)
                d={'kind':'gate','reduce':layer(module.fc1,record and record['reduce'],1),
                   'expand':layer(module.fc2,record and record['expand'],1)}
            else:
                conv=fuse_conv_bn_eval(module[0],module[1]);module[0]=conv;module[1]=nn.Identity()
                k=conv.kernel_size[0];stride=conv.stride[0]
                assert conv.dilation==(1,1) and conv.padding==(k//2,k//2) and conv.groups in (1,conv.in_channels)
                n=(n+stride-1)//stride
                act='none' if len(module)==2 else {nn.Hardswish:'hs',nn.ReLU:'relu'}[type(module[2])]
                d=dict(layer(conv,record,n*n))
                d.update(kind='depth' if conv.groups>1 else 'conv',step=stride,act=act)
            block['layers'].append(d)
        blocks.append(block)
    head=layer(m.head,spec and spec['head'],1)
    net=dict(blocks=blocks,head=head,bits=int(bits),params=count,mac=mac)
    if spec is not None:assert net==spec
    return net,m

def reconstruct(net,size):
    arch={576:'small',960:'large'}[net['head']['ci']]
    return package(Mobile(pre=False,out=net['head']['co'],arch=arch),size,net['bits'],net)[1]

def net_scores(net,size,images,ids=None,bs=32,device=DEVICE):
    m=reconstruct(net,size)
    z=predict(m,images,ids,bs,device)
    return primary(z)

def summarize(name):
    config=json.loads((MODELS/name/'config.json').read_text())
    hist=json.loads((MODELS/name/'history.json').read_text())
    return config,hist

def unit(term,bits=8):
    name,key=term.split('/')
    path=MODELS/name
    config,hist=summarize(name)
    size=config['size']
    m=weights(path/(key+'.pt'))
    net,_=package(m,size,bits)
    a,y,tr,va=dataset(size)
    original=primary(np.load(path/(key+'.npy')))
    z=net_scores(net,size,a,va,bs=min(config['bs'],48))
    label=term.replace('/','-')+'-q'+str(bits)
    keydir=EXPORT/label;keydir.mkdir(exist_ok=True)
    (keydir/'net.json').write_bytes(packed(net))
    np.save(keydir/'valid.npy',z)
    values={}
    for mode in ('one','two'):
        orig=original[:,0] if mode=='one' else original.mean(1)
        val=z[:,0] if mode=='one' else z.mean(1)
        cal=fit(val,y[va])
        delta=abs(apply(val,cal)-apply(orig,cal))
        values[mode]=dict(full=quality(y[va,0],orig[:,0])['auc'],**quality(y[va,0],val[:,0]),
                          mean_delta=float(delta[:,0].mean()),max_delta=float(delta[:,0].max()),cal=cal)
    obj=dict(name=term,bits=bits,side=size,raw=sha(path/(key+'.pt')),weights=sha(keydir/'net.json'),
             bytes=(keydir/'net.json').stat().st_size,compressed=len(gzip.compress(packed(net),compresslevel=9,mtime=0)),
             params=net['params'],mac=net['mac'],views=values)
    (keydir/'record.json').write_text(json.dumps(obj,indent=2))
    print(label,obj['compressed'],'bytes',net['mac'],'MAC',[(k,v['full'],v['auc'],round(v['mean_delta'],6)) for k,v in values.items()],flush=True)
    return obj

if __name__=="__main__":
    for term in sys.argv[1:]:
        unit(term.split(':')[0],int(term.split(':')[1]) if ':' in term else 8)
