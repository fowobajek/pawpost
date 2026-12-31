"""Cluster sampling and evaluation helpers for the synthetic unit tests."""
import numpy as np
REPS=5000
def interval(v):
    assert np.isfinite(v).all()
    return np.quantile(v,[.025,.975]).tolist()

def cluster_weights(groups,seed,B=REPS,block=64):
    uniq,inverse=np.unique(groups,return_inverse=True)
    m=len(uniq)
    rng=np.random.default_rng(seed)
    for i in range(0,B,block):
        k=min(block,B-i)
        draws=rng.integers(0,m,size=(k,m),dtype='int64')
        draws+=np.arange(k)[:,None]*m
        cnt=np.bincount(draws.ravel(),minlength=k*m).reshape(k,m)
        yield cnt[:,inverse]

def prep_auc(y,p):
    # Compute AUC using sorted tie blocks. A tied pair earns one half.
    k=np.argsort(p,kind='stable')
    first=np.r_[0,np.flatnonzero(np.diff(p[k]))+1]
    obs=y[k].astype('float64')[None,:]
    def resample(w):
        s=w[:,k]
        pos=np.add.reduceat(s*obs,first,axis=1)
        neg=np.add.reduceat(s*(1-obs),first,axis=1)
        wins=(pos*(neg.cumsum(1)-.5*neg)).sum(1)
        return wins/(pos.sum(1)*neg.sum(1))
    return resample

def rank(score,truth):
    ix=score.argmax(1);a=np.arange(len(score))
    top=score[a,ix];gap=top-np.sort(score,axis=1)[:,-2]
    action=(top>=.50)&(gap+np.spacing(1.)>=.15)
    hit=truth[a,ix].astype('float64')
    neutral=truth.mean(1)
    first=np.where(action,hit,neutral)
    priority=np.argsort(np.where(action,-gap,np.inf),kind='stable')
    return dict(pick=ix,offer=action,hit=hit,preview=first,gap=gap,order=priority)

def fill(w,num,order,extra):
    # On a bootstrap draw, a listing or triple can have several copies. If it
    # crosses the budget boundary, count only the copies within the quota.
    x=w[:,order]
    chosen=np.clip(num[:,None]-np.cumsum(x,axis=1)+x,0,x)
    assert np.array_equal(chosen.sum(1),num)
    return (chosen*extra[order]).sum(1)

def triples(truth,groups,scores,seed,policy=False,B=REPS):
    keys=['old','new']
    n=len(truth);ideal=truth.max(1);neutral=truth.mean(1)
    methods={k:rank(p,truth) for k,p in scores.items()}
    a,b=[methods[k] for k in keys]
    quota=min(a['offer'].sum(),b['offer'].sum())
    assert quota>0
    output=dict(sets=n,clusters=len(np.unique(groups)),random=float(neutral.mean()),ceiling=float(ideal.mean()),
                matched_quota=int(quota),common=int((a['offer']&b['offer']).sum()),methods={})
    for k,d in methods.items():
        f=d['offer'];hit=d['hit'];alt=d['order'][:quota]
        matched=float(neutral.mean()+(hit[alt]-neutral[alt]).sum()/n) if k in keys else None
        output['methods'][k]=dict(suggested=int(f.sum()),hits=int(hit[f].sum()),coverage=float(f.mean()),
            precision=float(hit[f].mean()),random_offered=float(neutral[f].mean()),preview=float(d['preview'].mean()),
            forced=float(hit.mean()),matches_forced=int(hit.sum()),matched_preview=matched,
            misses=int((1-hit[f]).sum()),could_recover=int((ideal[f]-hit[f]).sum()),
            wins_per_100=100*float(np.mean(f*hit*(1-neutral))),losses_per_100=100*float(np.mean(f*(1-hit)*neutral)))
    output['linear_on_new']=float(methods['linear']['hit'][b['offer']].mean())
    # Compare one policy vs. another on the same resampled sets or rescuers.
    draws={}
    def add(name,v):draws.setdefault(name,[]).append(v)
    for w in cluster_weights(groups,seed,B):
        units=w.sum(1)
        def mean(v):return (w*v[None,:]).sum(1)/units
        for k in keys:
            d=methods[k];actions=d['offer']
            offered=(w*actions).sum(1)
            assert (offered>0).all()
            add(k+'_conditional',(w*(d['hit']*actions)).sum(1)/offered)
            add(k+'_coverage',offered/units)
            add(k+'_preview',mean(d['preview']))
            add(k+'_lift',mean(d['preview']-neutral))
        add('paired',mean(b['preview']-a['preview']))
        add('forced',mean(b['hit']-a['hit']))
        num=np.minimum((w*a['offer']).sum(1),(w*b['offer']).sum(1))
        m1,m2=[fill(w,num,d['order'],d['hit']-neutral) for d in (a,b)]
        add('matched',(m2-m1)/units)
        if policy:
            for j in range(5):
                baseline=neutral+(ideal-neutral)*j/4
                add('share'+str(j),100*mean(b['offer']*(b['hit']-baseline)))
    for k in keys:
        for i in ['conditional','coverage','preview','lift']:
            output['methods'][k][i+'_ci']=interval(np.concatenate(draws[k+'_'+i]))
    for key,metric in [('paired','preview'),('matched','matched_preview'),('forced','forced')]:
        output[key]=output['methods']['new'][metric]-output['methods']['old'][metric]
        output[key+'_ci']=interval(np.concatenate(draws[key]))
    if policy:
        out=[]
        for j in range(5):
            first=neutral+(ideal-neutral)*j/4
            ours=np.where(b['offer'],b['hit'],first)
            lo,hi=interval(np.concatenate(draws['share'+str(j)]))
            out.append(dict(ideal_first_share=j/4,first=float(first.mean()),preview=float(ours.mean()),
                gain_per_100=100*float((ours-first).mean()),lower=lo,upper=hi,
                wins_per_100=100*float((b['offer']*b['hit']*(1-first)).mean()),
                losses_per_100=100*float((b['offer']*(1-b['hit'])*first).mean())))
        output['policy']=out
        headroom=float(np.mean(b['offer']*(ideal-neutral)))
        output['break_even']=(output['methods']['new']['preview']-output['random'])/headroom if headroom else None
    return output


