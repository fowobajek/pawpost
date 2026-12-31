"""A research benchmark with the option of explicit conditioning on a single subject.

P(portrait) = P(no group) × P(portrait | no group), since every portrait excludes
a group. Conditional and marginal fit subsets are kept separate. Repeated
training and validation views are pooled before the kernel is constructed.
"""
from runtime import *
from data import split_data
from probe import load_views,design,kernels,solve
from calibrate import fit,apply,one
from sklearn.model_selection import GroupKFold
from scipy.special import logit
import json,time,sys

def evaluate_raw(train,held,ids,pred,spec,y):
    # Train two estimators. First predict all outcomes directly. Then estimate
    # portrait criteria among images of individual pets, excluding the group failure.
    scores=[]
    for source in (ids,ids[y[ids,3]==0]):
        d=design(train,held,(source,pred),spec['mode'])
        k=kernels(d,len(source),spec['power'])
        out=solve(k,y[source],spec['ridge'])
        scores.append(out);del k,d
    return np.column_stack((scores[0],scores[1][:,0]))

def combine(z,cal):
    all_z=apply(z[:,:9],cal['direct'],prob=False)
    direct=all_z[:,0]
    groupfree=1-apply(z[:,3:4],cal['group'])[:,0]
    conditioned=apply(z[:,9:],cal['portrait'])[:,0]
    both=logit(np.clip(groupfree*conditioned,1e-6,1-1.e-6))
    return {'direct':direct,'conditional':both,'mean':.5*(direct+both)},all_z

def experiment(name):
    _,y,tr,va=dataset();f,g=split_data(); groups=g[f==0]
    path=MODELS/name
    spec=json.loads((path/'best.json').read_text())
    source=load_views(name)
    z=np.empty((len(tr),10),'float32')
    for idx,(a,b) in enumerate(GroupKFold(5).split(tr,groups=groups)):
        assert not set(groups[a])&set(groups[b])
        z[b]=evaluate_raw(source,source,tr[a],tr[b],spec,y)
    assert np.isfinite(z).all()
    ng=y[tr,3]==0
    cal={'direct':fit(z[:,:9],y[tr]),'group':[one(z[:,3],y[tr,3])],
         'portrait':[one(z[ng,9],y[tr[ng],0])]}
    scores,soft=combine(z,cal)
    v=evaluate_raw(source,source,tr,va,spec,y)
    assert abs(np.load(path/'valid.npy')-v[:,:9]).max()<.0001
    val,outputs=combine(v,cal)
    rows=[]
    for key in val:
        rows.append(dict(mode=key,train_oof=quality(y[tr,0],scores[key])['auc'],**quality(y[va,0],val[key])))
    selected=max(rows,key=lambda a:a['auc'])['mode']
    soft[:,0]=scores[selected]
    np.save(CACHE/f'{name}-guided.npy',soft.clip(-8.,8.).astype('float32'))
    np.savez(path/'branches.npz',**val)
    decision={'source':name,'mode':selected,'spec':spec,'scaling':cal,'validation':rows}
    (path/'decision.json').write_text(json.dumps(decision,indent=2))
    print(name,rows,selected,flush=True)

def score_part(decision,part):
    name=decision['source']
    _,y,tr,va=dataset()
    src=load_views(name);held=load_views(name,part)
    z=evaluate_raw(src,held,tr,np.arange(len(next(iter(held.values())))),decision['spec'],y)
    scores,_=combine(z,decision['scaling'])
    return scores[decision['mode']]

if __name__=="__main__":
    for name in sys.argv[1:]:experiment(name)
