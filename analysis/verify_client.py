"""Build the similarity components and fixed evaluation split from the original photos."""
import os,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from scipy.fft import dctn
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def decode_path(path):
    with Image.open(path) as f:
        rgb = np.asarray(ImageOps.exif_transpose(f).convert("RGB"))
    y,x = (np.arange(1,768,2)*dim//768 for dim in rgb.shape[:2])
    values = rgb[np.ix_(y,x)]
    return ((values.reshape(96,4,96,4,3).sum((1,3))+8)//16).astype("uint8")


def similarity_groups(imgs):
    # Rebuild the similarity graph with sparse connected components.
    def code(mat):
        v = dctn(mat,norm="ortho")[:8,:8].ravel()[1:]
        return np.packbits(v>np.median(v),bitorder="little").view("<u8")[0]
    h = []
    matches = set()
    seen = {}
    for i,arr in enumerate(imgs):
        v = arr.astype("float32").reshape(32,3,32,3,3).mean((1,3,4))
        h.append([code(v), code(v[:,::-1])])
        j = seen.setdefault(hashlib.sha256(arr.tobytes()).digest(), i)
        if i!=j:
            matches.add((j,i))
    h = np.asarray(h, dtype=np.uint64)
    for i in range(len(h)):
        close = (np.bitwise_count(h[:i,0,None]^h[i]).min(1) <= 6)
        matches.update((int(j),i) for j in np.flatnonzero(close))
    row,col=zip(*sorted(matches)) if matches else ([],[])
    adj=coo_matrix((np.ones(len(row)),(row,col)),shape=(len(h),len(h)))
    n,comp=connected_components(adj,directed=False)
    first=np.full(n,len(h),int)
    np.minimum.at(first,comp,np.arange(len(h)))
    return first[comp],len(matches)


def split(ids, imgs):
    group,links=similarity_groups(imgs)
    bucket=np.asarray([int.from_bytes(hashlib.sha256(("PawPost-v1/"+ids[g]).encode()).digest()[:8],"big")%10000 for g in group])
    folds=np.searchsorted([7000,8500],bucket,side="right").astype(np.uint8)
    return group,folds,links


