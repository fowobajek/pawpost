"""Extract only the table and two-to-five-photo panels from the competition listing archive."""
from pathlib import Path
import csv, io, re, sys, zipfile

def extract(source):
    base=Path('data/petfinder-adoption-prediction')
    for leaf in ['train','train_images']:
        (base/leaf).mkdir(exist_ok=True,parents=True,mode=0o700)
    def save(name,data):
        path=base/name
        if path.exists():assert data==path.read_bytes(), 'Archive differs from existing copy'
        else:
            with path.open('xb') as f:f.write(data)
    with zipfile.ZipFile(source) as z:
        tables=[k for k in z.namelist() if k.endswith('train/train.csv') and ('adoption' in k or k=='train/train.csv')]
        assert len(tables)==1,tables
        root=tables[0][:-len('train/train.csv')]
        data=z.read(tables[0])
        rows=list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        assert len(rows)==len(set(r['PetID'] for r in rows))==14993
        save('train/train.csv',data)
        kept={r['PetID']:min(5,int(float(r['PhotoAmt']))) for r in rows if int(r['Quantity'])==1 and float(r['PhotoAmt'])>=2}
        assert all(re.fullmatch('[a-zA-Z0-9]{6,20}',k) for k in kept)
        count=total=missed=0
        for key in sorted(kept):
            for i in range(1,kept[key]+1):
                item=f'train_images/{key}-{i}.jpg'
                try:record=z.getinfo(root+item)
                except KeyError:
                    missed+=1
                    continue
                assert not record.is_dir() and record.file_size<20000000
                content=z.read(record)
                save(item,content)
                count+=1
                total+=len(content)
        print('Eligible',len(kept),'| extracted',count,'images',total,'bytes, absent',missed)
if __name__=='__main__':extract(Path(sys.argv[1]).expanduser())
