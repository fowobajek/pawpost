"""Copy only the labeled Pawpularity input from an official Kaggle ZIP.

Run from the project root with an explicit input path. No image is
copied into the app. Existing files are checked and never replaced.
"""
import csv
import hashlib
import io
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

def extract(source):
    root=Path('data/petfinder-pawpularity-score')
    (root/'train').mkdir(exist_ok=True,parents=True,mode=0o700)
    assert source.is_file() and zipfile.is_zipfile(source)
    with zipfile.ZipFile(source) as z:
        labels=[k for k in z.namelist() if k.endswith('train.csv') and ('pawpularity' in k or k=='train.csv')]
        assert len(labels)==1,labels
        base=labels[0][:-len('train.csv')]
        table=z.read(labels[0])
        ids=[r['Id'] for r in csv.DictReader(io.StringIO(table.decode('utf-8-sig')))]
        assert len(set(ids))==len(ids)==9912 and all(re.fullmatch('[a-f0-9]{32}',s) for s in ids)
        items=['train.csv']+['train/'+s+'.jpg' for s in sorted(ids)]
        assert sorted(k for k in z.namelist() if k.startswith(base+'train/') and k.endswith('.jpg'))==[base+s for s in items[1:]]
        manifest=[]
        for item in items:
            info=z.getinfo(base+item)
            assert info.file_size < 20000000 and not info.is_dir()
            content=z.read(info)
            fp=root/item
            if fp.exists():
                assert fp.read_bytes()==content, 'Existing data differ'
            else:
                with fp.open('xb') as f: f.write(content)
            manifest.append([item,len(content),hashlib.sha256(content).hexdigest()])
        with (root.parent/'manifest.csv').open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['file','bytes','sha256'])
            w.writerows(manifest)
        print('Checked ZIP CRC for',len(items),'selected files totaling',sum(a[1] for a in manifest),'bytes')
        print('Training CSV SHA-256',manifest[0][2])
if __name__=='__main__': extract(Path(sys.argv[1]).expanduser())

