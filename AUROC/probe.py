"""Frozen-feature probes, train-only cross-fitted soft labels and inference.
A normalized sum of feature kernels can model nonlinear relationships, using one
small linear solve for all nine outputs per regularization strength. Centering,
scaling and fitting use only the fit partition. Test images never enter the kernel.
"""
from runtime import *
from data import split_data
from calibrate import fit,apply
from pathlib import Path
import json,time,sys,gc

def load_views(term,part='dev'):
    path=CACHE/f'{term}-{part}.npy'
    spec=json.loads(path.with_suffix('.json').read_text())
    a=np.load(path,mmap_mode='r')
    assert a.shape[2]==sum(spec.values())
    start=0;views={}
    for key,n in spec.items():
        views[key]=a[:,:,start:start+n].mean(1)
        start+=n
    return views

def normalize(dic,fit_ids,partition,held,keys,method):
    res=[]
    for k in keys:
        v=torch.from_numpy(dic[k])
        a=v[fit_ids]
        m=a.mean(0)
        if method=='z':
            sd=a.std(0)
            scale=sd.clamp_min(.1*float(sd.mean())+1.e-7)
        else:scale=1.
        t=torch.from_numpy(held[k])[partition]
        # Independently normalize each centered family. Similarity is a mean cosine.
        res.append(F.normalize((torch.cat((a,t))-m)/scale,dim=1,eps=1.e-5))
    return torch.cat(res,1)/(len(keys)**.5)

def design(train,v,split,mode):
    keys=list(train)
    raw,method=mode.split('/')
    groups={'top':['cls12','pool12'] if 'cls12' in train else ['pool12'],
            'semantic':[k for k in keys if k.startswith(('pool','cls'))],
            'texture':[k for k in keys if k.startswith(('std','max','pool'))],
            'full':keys}
    return normalize(train,split[0],split[1],v,groups[raw],method)

def kernels(d,n,power):
    k=d@d[:n].T
    if power==2:k.mul_(.58+.42*k)
    elif power==3:k.mul_(.30+.35*k+.35*k.square())
    elif power!=1:raise ValueError(power)
    # Center kernel and responses on train, leaving the intercept unpenalized.
    m=k[:n].mean(0)
    k.sub_(m)
    k.sub_(k.mean(1,keepdim=True))
    return k

def solve(k,y,ridge):
    n=len(y);y=torch.from_numpy(y)
    m=y.mean(0)
    try:
        k[:n].diagonal().add_(ridge)
        w=torch.cholesky_solve(y-m,torch.linalg.cholesky(k[:n]))
    finally:k[:n].diagonal().sub_(ridge)
    z=(k[n:]@w+m).numpy()
    assert np.isfinite(z).all()
    return z

def experiments(name):
    _,y,tr,va=dataset(); source=load_views(name)
    rows=[];path=MODELS/name;path.mkdir(exist_ok=True)
    t=time.monotonic()
    for mode in ('top/z','semantic/z','full/z','full/raw'):
        d=design(source,source,(tr,va),mode)
        for power in (1,2):
            kernel=kernels(d,len(tr),power)
            for reg in (.1,.5,2.,8.):
                z=solve(kernel,y[tr],reg)
                result=dict(mode=mode,power=power,ridge=reg,**quality(y[va,0],z[:,0]))
                if not rows or result['auc']>max(r['auc'] for r in rows):
                    np.save(path/'valid.npy',z)
                rows.append(result)
            del kernel
        print(name,mode,'best',max(rows[-8:],key=lambda r:r['auc']),round(time.monotonic()-t,1),'sec',flush=True)
        del d
    top=max(rows,key=lambda r:r['auc'])
    (path/'history.json').write_text(json.dumps(rows,indent=2))
    (path/'best.json').write_text(json.dumps(top,indent=2))
    print('chosen',name,top,flush=True)

def soft_targets(name):
    # The reference recipe is chosen by validation. Every training soft label
    # excludes every image from its similarity component during feature fitting.
    from sklearn.model_selection import GroupKFold
    _,y,tr,va=dataset();source=load_views(name);f,g=split_data()
    spec=json.loads((MODELS/name/'best.json').read_text())
    kfold=GroupKFold(5)
    split_g=g[f==0]
    z=np.empty_like(y[tr]);seen=np.zeros(len(tr),int)
    for a,b in kfold.split(tr,groups=split_g):
        assert not set(split_g[a])&set(split_g[b])
        emb=design(source,source,(tr[a],tr[b]),spec['mode'])
        k=kernels(emb,len(a),spec['power'])
        z[b]=solve(k,y[tr[a]],spec['ridge'])
        del k,emb
        seen[b]+=1
    assert (seen==1).all()
    # Estimate one common temperature per output on pooled cross-fitted training scores.
    cal=fit(z,y[tr])
    soft=apply(z,cal,False).clip(-8,8).astype('float32')
    np.save(CACHE/f'{name}-oof.npy',soft)
    print(name,'cross-fit',quality(y[tr,0],soft[:,0]),flush=True)

def probe_predict(name,spec,part='test'):
    _,y,tr,va=dataset()
    a=load_views(name);v=load_views(name,part)
    n=len(next(iter(v.values())))
    d=design(a,v,(tr,np.arange(n)),spec['mode'])
    return solve(kernels(d,len(tr),spec['power']),y[tr],spec['ridge'])

if __name__=="__main__":
    for term in sys.argv[1:]:
        if term.startswith('soft:'):soft_targets(term[5:])
        else:experiments(term)
