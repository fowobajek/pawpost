"""Independent deterministic checks of the metric and sampling code. No test cases."""
from assessment import rank,prep_auc,fill,cluster_weights,triples
from runtime import *
from data import sample
from calibrate import fit,apply
from export import package,reconstruct,packed
from sklearn.metrics import roc_auc_score
from scipy.special import expit
from pathlib import Path
import subprocess
import json

def metrics_check():
    rng=np.random.default_rng(4307)
    groups=np.r_[np.arange(100),np.arange(20)]
    y=rng.binomial(1,.70,len(groups))
    p=rng.integers(0,8,len(y))/7
    f=prep_auc(y,p)
    for w in cluster_weights(groups,399,40):
        assert np.array_equal(w[:,100:],w[:,:20])
        actual=f(w)
        ref=np.array([roc_auc_score(y,p,sample_weight=v) for v in w])
        assert abs(actual-ref).max()<1.e-12
    first=[.5,.4,.35];second=[.5,.3,.2]
    ps=np.array([first,second,[.7,.3,.3],[.49,.1,.02],[.91,.90,.2]])
    action=rank(ps,np.ones_like(ps))['offer']
    assert action.tolist()==[False,True,True,False,False]
    truth=rng.random((120,3))<.68
    scores={k:rng.random((120,3)) for k in ('old','new','linear')}
    a=rank(scores['old'],truth);b=rank(scores['new'],truth)
    for w in cluster_weights(groups,31,20):
        quota=np.minimum((w*a['offer']).sum(1),(w*b['offer']).sum(1))
        for d in (a,b):
            extra=d['hit']-truth.mean(1)
            total=fill(w,quota,d['order'],extra)
            for i,(r,n) in enumerate(zip(w,quota)):
                repeated=np.repeat(d['order'],r[d['order']])[:n]
                assert d['offer'][repeated].all()
                assert np.isclose(extra[repeated].sum(),total[i])
    results=triples(truth,groups,scores,191,True,B=63)
    for entry in results['policy']:
        assert np.isclose(entry['wins_per_100']-entry['losses_per_100'],entry['gain_per_100'])
    print('Cluster draws, tie handling, weighted AUROC, matching, decisions and first previews passed.')

def roundtrip():
    rng=np.random.default_rng(711)
    raw=rng.integers(0,256,(503,399,3),dtype='uint8')
    for n in (224,320):
        idx=[np.floor((np.arange(n*2)+.5)*d/(2*n)).astype(int) for d in raw.shape[:2]]
        expected=((raw[np.ix_(*idx)].astype('int32').reshape(n,2,n,2,3).sum((1,3))+2)//4).astype('uint8')
        assert np.array_equal(expected,sample(raw,n))
    for arch in ['small','large']:
        model=Mobile(False,out=15,arch=arch).eval()
        z=torch.randn(2,3,128,128)
        for bits in (8,9,16):
            net,m=package(model,128,bits)
            r=reconstruct(json.loads(packed(net)),128)
            with torch.no_grad():assert torch.equal(r(z),m(z))
    t=rng.standard_normal((130,9));y=rng.binomial(1,.55,t.shape)
    cal=fit(t,y);p=apply(t,cal)
    assert np.allclose(p.mean(0),y.mean(0),atol=.00001)
    assert np.array_equal(t.argsort(0),p.argsort(0))
    print("Both image grids, six quantized model round trips and monotone calibration passed.")
    z=rng.standard_normal((35,15))
    joint=np.exp(z[:,9])/np.exp(z[:,9:14]).sum(1)
    condition=expit(-z[:,3])*expit(z[:,14])
    logodds=lambda p:np.log(p/(1-p))
    assert np.allclose(primary(z)[:,0],.25*z[:,0]+.25*logodds(joint)+.5*logodds(condition))
    print('Conditional scores equal the exact probability factorization.')

def cross_language():
    import base64
    rgb=np.random.default_rng(763).integers(0,256,(3,320,320,3),dtype='uint8')
    code="""const fs=require('node:fs');require('./simd.js');
    const api=require('./mobile.js');
    const obj=JSON.parse(fs.readFileSync(0,'utf8')),a=Buffer.from(obj.a,'base64');
    const result=[];
    for(const fast of [true,false]){
      const m=api.machine(obj.net,320,fast),tmp=[];
      for(let i=0;i<3;i++){const x=a.subarray(i*307200,(i+1)*307200);
        tmp.push([[...m.forward(x,false)],[...m.forward(x,true)]]);}
      result.push(tmp);
    }
    console.log(JSON.stringify(result))"""
    for arch in ['small','large']:
        seed_all(184)
        m=Mobile(False,out=15,arch=arch).eval()
        net,q=package(m,320,9)
        ref=primary(predict(q,rgb,device=torch.device('cpu')))
        r=subprocess.run(['node','-e',code],input=packed({'net':net,'a':base64.b64encode(rgb.tobytes()).decode()}),
                         check=True,stdout=subprocess.PIPE,cwd=Path(__file__).resolve().parents[1]/"docs")
        assert np.max(np.abs(np.asarray(json.loads(r.stdout))-ref))<1.e-5
    print('JavaScript and SIMD paths match Torch on synthetic inputs for both network sizes.')

if __name__=="__main__":
    metrics_check()
    roundtrip()
    cross_language()
