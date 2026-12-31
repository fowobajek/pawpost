"""Lock a private, compact candidate and a research benchmark using validation only."""
from runtime import *
from data import TAGS,HOME,EVID,split_data
from export import packed,EXPORT,summarize
from calibrate import fit,apply,one
from datetime import datetime,timezone
from pathlib import Path
import sys,json,hashlib,gzip,itertools

DIR=Path(__file__).resolve().parent
LOCK=WORK/'locked'
CARD=LOCK/'candidate.json'
RECORD=WORK/'Selection.json'

def dump(path,d):
    path.write_text(json.dumps(d,allow_nan=False,indent=2)+'\n')

def history(name):
    config,rows=summarize(name)
    assert len(rows)==config['epochs']*(2 if config.get('ema') else 1)
    return dict(name=name,config=config,best=max(rows,key=lambda a:max(a['single'],a['auc'])),rows=rows)

def digest(raw):return hashlib.sha256(raw).hexdigest()

def compact_options(folders,y):
    # Trials include at most two models at the same resolution from distinct runs.
    options=[]
    ids={};z={};nets={}
    for folder in folders:
        path=EXPORT/folder
        m=json.loads((path/'record.json').read_text())
        assert m['weights']==sha(path/'net.json')
        ids[folder]=m
        nets[folder]=json.loads((path/'net.json').read_text())
        z[folder]=np.load(path/'valid.npy')
    def form(fset,n):
        if len({ids[k]['side'] for k in fset})!=1:return
        if len({ids[k]['name'].split('/')[0] for k in fset})!=len(fset):return
        if len(fset)>1 and any(ids[k]['views']['one' if n==1 else 'two']['mean_delta']>=.01 for k in fset):return
        models=[];preds=[];tot=0;mac=0;delta=[]
        for k in fset:
            ref=ids[k]
            v=z[k][:,:n].mean(1).astype('float64')
            if len(fset)>1:
                gain=1/np.maximum(v.std(0),.0001)
                bias=-v.mean(0)*gain
            else:
                gain=np.ones(9);bias=np.zeros(9)
            preds.append(v*gain+bias)
            models.append(dict(views=n,gain=gain.tolist(),bias=bias.tolist(),net=nets[k]))
            tot+=ref['params'];mac+=ref['mac']*n
            delta.append(ref['views']['one' if n==1 else 'two']['mean_delta'])
        output=np.mean(preds,0)
        cal=fit(output,y)
        scores=apply(output,cal)
        model=dict(schema=2,side=ref['side'],labels=['Portrait']+TAGS,minimum=.5,margin=.15,models=models,calibration=cal)
        raw=packed(model);gz=len(gzip.compress(raw,compresslevel=9,mtime=0))
        opts=dict(ids=list(fset),side=ref['side'],views=n,params=tot,mac=mac,bytes=len(raw),gzip=gz,mean_delta_bound=max(delta),
                  eligible=gz<=5000000 and max(delta)<.01,sha256=digest(raw),**quality(y[:,0],scores[:,0]))
        # Compare single vs. two views at an identical weight budget. Calibration
        # numbers can change the gzip payload by a few bytes, unrelated to model size.
        opts['footprint']=sum(ids[k]['compressed'] for k in fset)
        options.append(opts)
        if opts['eligible']:
            (LOCK/(opts['sha256']+'.json')).write_bytes(raw)
            np.save(LOCK/(opts['sha256']+'.npy'),scores)
    for count in (1,2):
        for names in itertools.combinations(folders,count):
            for n in (1,2):form(names,n)
    eligible=[r for r in options if r['eligible']]
    best=max(eligible,key=lambda a:a['auc'])
    close=[r for r in eligible if r['auc']>=best['auc']-.003]
    selected=min(close,key=lambda r:(r['footprint'],r['mac'],-r['auc']))
    return selected,best,options,ids

def research(names,y):
    dest=[]
    for name in names:
        folder=MODELS/name
        record=json.loads((folder/'decision.json').read_text())
        record['dev_sha256']=sha(CACHE/f'{name}-dev.npy')
        record['head_sha256']=sha(folder/'decision.json')
        z=np.load(folder/'branches.npz')[record['mode']]
        dest.append((record,z))
    options=[]
    for k in (1,2):
        for group in itertools.combinations(dest,k):
            # Each branch is on a held-out training log-odds scale.
            z=np.mean([v for d,v in group],0)
            cal=one(z,y[:,0])
            options.append(dict(parts=[d for d,v in group],calibration=cal,**quality(y[:,0],z)))
    return max(options,key=lambda d:d['auc']),options

def freeze(runs,refs):
    assert not RECORD.exists(),"A freeze exists. Preserve it and use a separate working copy for a new experiment."
    LOCK.mkdir(exist_ok=True,parents=True)
    _,y,tr,va=dataset();y=y[va];f,g=split_data()
    rows=[history(name) for name in runs]
    folders=[]
    for row in rows:
        term=row['name']+'-'+row['best']['key']
        for q in (8,9,16):
            path=EXPORT/(term+'-q'+str(q))
            if q==16 and row['config'].get('arch')=='large' and not path.exists():continue
            assert (path/'record.json').exists(),path
            folders.append(path.name)
    selected,best,allrows,records=compact_options(folders,y)
    CARD.write_bytes((LOCK/(selected['sha256']+'.json')).read_bytes())
    reference,other=research(refs,y)
    def source(name):return json.loads((MODELS/name/'best.json').read_text())
    obj=dict(frozen_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
             training=6918,validation=1490,test=1504,validation_positives=int(y[:,0].sum()),split=EVID['split_digest'],
             cutoffs=[.5,.15],protocol=sha(DIR/'Plan.md'),
             selected=selected,peak=best,benchmark=reference,reference_candidates=other,trials=allrows,
             runs=rows,frozen_features={k:source(k) for k in ['mobile-224']+list(refs)},exports=records,
             source_weights={'small':WEIGHT_MNV3,'large':WEIGHT_LARGE,'dino':WEIGHT_DINO},
             runtime_hashes={k:sha(DIR/k) for k in ['data.py','runtime.py','features.py','probe.py','reference.py',
                             'train.py','calibrate.py','export.py','../docs/mobile.js','../docs/simd.js','freeze.py']})
    dump(RECORD,obj)
    print('Locked',selected,'reference',[(d['source'],d['mode']) for d in reference['parts']],reference['auc'],sha(RECORD))

def locked():
    info=json.loads(RECORD.read_text())
    assert info['split']==EVID['split_digest']
    assert info['selected']['sha256']==sha(CARD)
    assert info['protocol']==sha(DIR/'Plan.md')
    for key,value in info['runtime_hashes'].items():assert sha(DIR/key)==value,key
    return info,json.loads(CARD.read_text())

if __name__=="__main__":
    freeze(sys.argv[1:],('dino-224','dino-336'))
