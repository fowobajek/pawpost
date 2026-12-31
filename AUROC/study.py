"""Development stages. Use before freeze.py only. Each stage is also runnable separately."""
from runtime import *
from data import HOME
from pathlib import Path
from freeze import history,RECORD,research
from train import train
from export import unit
from probe import experiments,soft_targets
from reference import experiment
from features import dev
import json,time,sys,gc

def teachers():
    _,y,tr,va=dataset()
    selected,allrows=research(['dino-224','dino-336'],y[va])
    for entry in allrows:
        print('Reference',[(r['source'],r['mode']) for r in entry['parts']],entry['auc'],flush=True)
    total=np.mean([np.load(CACHE/(r['source']+'-guided.npy')) for r in selected['parts']],axis=0)
    assert total.shape==(len(tr),9)
    np.save(CACHE/'guidance.npy',total.astype('float32'))
    (MODELS/'teacher.json').write_text(json.dumps(selected,indent=2))
    print('Teacher decision',selected['auc'],flush=True)

def compact(name):
    if name=='first':
        train(name,epochs=12)
    elif name=='guided':
        train(name,size=320,epochs=11,bs=32,seed=2027,lr=.00029,head=.0026,aux=.9,drop=.22,amount=1.15,
              early=.27,ema=.989,soft='dino-224-oof.npy',distill=.56,temperature=1.5,specific=.35)
    elif name in ['factor','large']:
        big=name=='large'
        train(name,size=320,epochs=8,bs=32,seed=3361 if big else 2603,lr=.000205 if big else .00031,
              head=.0026,aux=1.,drop=.22,amount=1.12,early=.28,ema=.989,soft='guidance.npy',
              distill=.72,temperature=1.6,specific=.17,arch='large' if big else 'small',conditional=.28)
    else:raise ValueError(name)

def write_exports(name):
    row=history(name)
    for bits in (8,9,16):
        if bits==16 and row['config'].get('arch')=='large':continue
        unit(name+'/'+row['best']['key'],bits)

def run(step):
    if step=='teachers':teachers()
    elif step.startswith('features:'):dev(*[int(s) if s.isdigit() else s for s in step.split(':')[1].split('-')])
    elif step.startswith('head:'):
        tag=step.split(':')[1]
        experiments(tag)
        if tag=='dino-224':soft_targets(tag)
        if tag.startswith('dino'):experiment(tag)
    elif step.startswith('export:'):write_exports(step.split(':')[1])
    else:compact(step)
    gc.collect()
    if DEVICE.type=='mps':torch.mps.empty_cache()
    elif DEVICE.type=='cuda':torch.cuda.empty_cache()

if __name__=="__main__":
    assert not RECORD.exists(),"Use a clean reproduction folder to repeat development."
    for action in sys.argv[1:]:
        print('Stage',action,flush=True)
        run(action)
