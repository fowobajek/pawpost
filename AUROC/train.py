"""Fine-tune a classifier on dev images only. Write recoverable private checkpoints."""
from runtime import *
from concurrent.futures import ThreadPoolExecutor
import time,copy,json,math,sys,argparse

def aug(x,seed,amt):
    n=len(x)
    g=torch.Generator().manual_seed(seed)
    def uniform(*shape):return torch.rand((n,)+shape,generator=g)*2-1
    # Keep paws, ears, other animals, etc. visible. Small changes in pose and light.
    angle=uniform()*.14*amt
    scale=1+uniform()*.065*amt
    xs=scale*(1+uniform()*.06*amt)*torch.sign(uniform())
    ys=scale*(1+uniform()*.06*amt)
    cs,sn=angle.cos(),angle.sin()
    aff=torch.stack([xs*cs,-ys*sn,uniform()*.062*amt,xs*sn,ys*cs,uniform()*.062*amt],1).view(-1,2,3)
    grid=F.affine_grid(aff,x.shape,align_corners=False)
    x=F.grid_sample(x,grid,padding_mode='reflection',align_corners=False)
    contrast=1+uniform(1,1,1)*.15*amt
    gain=1+uniform(3,1,1)*.065*amt
    bias=uniform(1,1,1)*.095*amt
    return (x*contrast*gain+(.5-.5*contrast)+bias).clamp_(0,1)

def epoch_batches(a,y,idx,bs,seed,amt):
    def prep(k):
        rows=idx[k:k+bs]
        t=aug(inputs(a,rows),seed+k,amt)
        return t,torch.from_numpy(y[rows])
    with ThreadPoolExecutor(max_workers=1) as p:
        fut=p.submit(prep,0)
        for k in range(bs,len(idx)+bs,bs):
            t,v=fut.result()
            if k<len(idx):fut=p.submit(prep,k)
            yield norm(t),v.to(DEVICE)

def train(name,size=224,epochs=12,bs=48,seed=1009,lr=.0005,head=.003,aux=.65,drop=.20,
          amount=1.,freeze_bn=False,early=.35,ema=0.,soft=None,distill=.4,temperature=1.5,
          arch='small',specific=0.,conditional=0.):
    config=locals().copy()
    a,y,tr,va=dataset(size)
    seed_all(seed)
    if conditional:assert specific>0
    model=Mobile(drop=drop,arch=arch,out=15 if conditional else 14 if specific else 9).to(DEVICE)
    if DEVICE.type=='cpu':model.to(memory_format=torch.channels_last)
    moving=copy.deepcopy(model).eval().requires_grad_(False) if ema else None
    if soft is not None:
        teacher=np.load(CACHE/soft)
        assert teacher.shape==(len(tr),9) and np.isfinite(teacher).all()
        add=np.zeros_like(y);add[tr]=teacher
        y=np.column_stack((y,add))
    if specific:
        # Five mutually exclusive outcomes. Prioritize group, blur, missing
        # face, missing eyes. Their union is exactly the original negative label.
        bad=np.select([y[:,3]==1,y[:,4]==1,y[:,2]==0,y[:,1]==0],[1,2,3,4],0)
        assert np.array_equal(bad==0,y[:,0]==1)
        y=np.column_stack((y,bad.astype('float32')))
    path=MODELS/name
    path.mkdir(exist_ok=True)
    (path/'config.json').write_text(json.dumps(config,indent=2))
    print(torch.__version__,DEVICE,config,flush=True)
    opt=torch.optim.AdamW([{'params':part.parameters(),'lr':rate} for part,rate in
                          [(model.features[:5],lr*early),(model.features[5:],lr),(model.head,head)]],
                          weight_decay=.02,foreach=False)
    n=len(tr)//bs
    sched=torch.optim.lr_scheduler.OneCycleLR(opt,[lr*early,lr,head],total_steps=n*epochs,
                                               pct_start=.115,cycle_momentum=False,div_factor=8.,final_div_factor=10.)
    hist=[];start=time.monotonic();best=0
    def loss_fn(z,v):
        b=F.binary_cross_entropy_with_logits(z,v,reduction='none').mean(0)
        return b[0]+aux*b[1:].mean()
    for ep in range(1,epochs+1):
        tic=time.monotonic()
        model.train()
        if freeze_bn:
            for layer in model.modules():
                if isinstance(layer,nn.BatchNorm2d):layer.eval()
        zloss=torch.zeros((),device=DEVICE)
        per=np.random.default_rng(seed+ep).permutation(tr)[:n*bs]
        for j,(t,v) in enumerate(epoch_batches(a,y,per,bs,seed+ep*10000,amount)):
            opt.zero_grad(set_to_none=True)
            z=model(t)
            loss=loss_fn(z[:,:9],v[:,:9])
            if soft is not None:
                kd=loss_fn(z[:,:9]/temperature,(v[:,9:18]/temperature).sigmoid())*temperature**2
                loss=(1-distill)*loss+distill*kd
            if specific:
                loss=loss+specific*F.cross_entropy(z[:,9:14],v[:,-1].long())
            if conditional:
                # Directly supervise group vs. individual, then judge only
                # individual images in the conditional portrait branch.
                singleton=1.-v[:,3]
                bce=F.binary_cross_entropy_with_logits(z[:,14],v[:,0],reduction='none')
                group=F.binary_cross_entropy_with_logits(z[:,3],v[:,3])
                loss=loss+conditional*(group+(singleton*bce).sum()/singleton.sum().clamp(min=1.))
            loss.backward()
            opt.step();sched.step()
            zloss+=loss.detach()/n
            if moving is not None and (j+1)%4==0:
                with torch.no_grad():
                    beta=min(ema**4,1-1/(1+(ep-1)*n/4+j//4))
                    for target,source in zip(moving.parameters(),model.parameters()):
                        target.lerp_(source,1-beta)
                    for target,source in zip(moving.buffers(),model.buffers()):
                        if target.is_floating_point():target.lerp_(source,1-beta)
                        else:target.copy_(source)
            if ep==1 and j in [7,49]:
                sync();print('batch',j+1,'of',n,'in',round(time.monotonic()-tic,1),'sec',float(zloss)*n/(j+1),flush=True)
        for kind,m in [('base',model),('avg',moving)]:
            if m is None:continue
            raw=predict(m,a,va,bs)
            val=primary(raw)
            yl=y[va,0]
            key=f'{kind}{ep:02d}'
            row={'ep':ep,'key':key,'loss':round(float(zloss),6),'single':quality(yl,val[:,0,0])['auc'],
                 **quality(yl,val[:,:,0].mean(1)),'s':round(time.monotonic()-tic,1)}
            assert np.isfinite(row['loss'])
            hist.append(row)
            torch.save({k:v.detach().cpu() for k,v in m.state_dict().items()},path/f'{key}.pt')
            np.save(path/f'{key}.npy',raw)
            (path/'history.json').write_text(json.dumps(hist,indent=2))
            if row['auc']>best:best=row['auc']
            print(name,row,'best',best,'elapsed',round(time.monotonic()-start,1),flush=True)
    print('Complete',name,max(hist,key=lambda r:r['auc']),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument('name')
    for key,default in zip(train.__code__.co_varnames[1:train.__code__.co_argcount],train.__defaults__):
        if type(default)==bool:p.add_argument('--'+key,action='store_true')
        else:p.add_argument('--'+key,type=type(default) if default is not None else str,default=default)
    train(**vars(p.parse_args()))
