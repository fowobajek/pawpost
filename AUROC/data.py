"""Image preparation for PawPost. No raw image data are distributed."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, os, sys, time
import pandas as pd

HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME/"analysis"))
WORK=HOME/"private"/"lift"
ROOT=Path(os.environ.get("PAW_DATA",HOME/"data"/"petfinder-pawpularity-score"))
CACHE=WORK/"cache"
WEIGHTS=WORK/"weights"
MODELS=WORK/"models"
EVID=json.loads((HOME/"evidence"/"evidence.json").read_text())
SEED=int(EVID['seed'])
TAGS=['Eyes','Face','Group','Blur','Near','Subject Focus','Collage','Human']
for d in [CACHE,WEIGHTS,MODELS,WORK/"logs"]: d.mkdir(exist_ok=True,parents=True)

def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def frame():
    t=pd.read_csv(ROOT/"train.csv").sort_values("Id").reset_index(drop=True)
    assert len(t)==9912 and t.Id.is_unique
    return t

def target(t):
    y=(t['Face'].eq(1)&t.Eyes.eq(1)&t.Group.eq(0)&t.Blur.eq(0)).values
    return np.column_stack([y,t[TAGS].to_numpy()]).astype(np.float32)

def split_data():
    s=np.load(CACHE/'split.npz',allow_pickle=False)
    fold=s['fold']; g=s['groups']
    assert np.bincount(fold).tolist()==[6918,1490,1504]
    assert len(set(g))==9885 and all(len(set(g[fold==k]))==[6898,1486,1501][k] for k in range(3))
    assert hashlib.sha256(fold.tobytes()).hexdigest()==EVID['split_digest']
    return fold,g

def dataset(size=224):
    f,g=split_data()
    a=np.load(CACHE/f'dev-{size}.npy',mmap_mode='r')
    tf=frame().loc[f!=2].reset_index(drop=True)
    y=target(tf)
    ids=np.flatnonzero(f!=2)
    tr=np.flatnonzero(f[ids]==0);va=np.flatnonzero(f[ids]==1)
    assert a.shape==(8408,size,size,3) and np.isfinite(y).all()
    assert y[tr,0].sum()==4691 and y[va,0].sum()==1047
    return a,y,tr,va

def sample(rgb,side=224,samples=2):
    k=samples*side
    y,x=(np.arange(1,2*k,2)*dim//(k*2) for dim in rgb.shape[:2])
    if samples==2:
        # Box filter at the middle of four sub-pixels. Full RGB frame, no crop.
        a=rgb[y[::2,None],x[None,::2]].astype(np.uint16)
        a+=rgb[y[1::2,None],x[None,::2]]
        a+=rgb[y[::2,None],x[None,1::2]]
        a+=rgb[y[1::2,None],x[None,1::2]]
        return ((a+2)>>2).astype('uint8')
    p=rgb[np.ix_(y,x)]
    return ((p.reshape(side,samples,side,samples,3).sum((1,3),dtype=np.uint16)+samples*samples//2)//(samples*samples)).astype('uint8')

def load(path,side=224):
    with Image.open(path) as src:
        return sample(np.asarray(ImageOps.exif_transpose(src).convert('RGB')),side)

def cache_images(path,paths,side,threads=4):
    if path.exists():
        a=np.load(path,mmap_mode='r')
        assert a.shape==(len(paths),side,side,3)
        return a
    tmp=path.with_suffix(".partial.npy")
    a=np.lib.format.open_memmap(tmp,mode='w+',dtype='uint8',shape=(len(paths),side,side,3))
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for i in range(0,len(paths),384):
            for j,image in enumerate(pool.map(lambda p:load(p,side),paths[i:i+384]),i):
                a[j]=image
            if i%1920==0:
                a.flush()
                print(path.name,j+1,"/",len(a),round(time.monotonic()-start,1),'sec',flush=True)
    a.flush();del a
    tmp.replace(path)
    return np.load(path,mmap_mode="r")

def build():
    from verify_client import split,decode_path
    t=frame()
    small=CACHE/"small.npy"
    if small.exists():
        tiles=np.load(small,mmap_mode='r')
        for k in range(0,len(t),491):
            assert np.array_equal(tiles[k],decode_path(ROOT/'train'/(t.Id[k]+'.jpg')))
    else:
        tiles=np.lib.format.open_memmap(CACHE/'small.npy',mode='w+',dtype='uint8',shape=(len(t),96,96,3))
        with ThreadPoolExecutor(max_workers=4) as pool:
            paths=[ROOT/"train"/(key+".jpg") for key in t.Id]
            for i,v in enumerate(pool.map(decode_path,paths)): tiles[i]=v
        tiles.flush()
    g,f,n=split(t.Id.tolist(),tiles)
    np.savez(CACHE/'split.npz',groups=g,fold=f)
    f,g=split_data()
    print("Original groups reconstructed",n,"links",np.bincount(f),EVID["split_digest"],flush=True)
    paths=[ROOT/"train"/(s+".jpg") for s in t.Id[f!=2]]
    cache_images(CACHE/'dev-224.npy',paths,224)
    x,y,tr,va=dataset()
    print('Training and validation only',x.shape,y.shape,len(tr),len(va),flush=True)

if __name__=="__main__":build()
