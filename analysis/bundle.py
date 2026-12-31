"""Produce a double-clickable application from the same files used for static hosting."""
import base64, hashlib, json, mimetypes, re, sys, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'docs'
ASSET=re.compile(r'((?:src|href)=")([\w-]+\.(?:js|css))(?:\?v=[a-f0-9]+)?(")')
def stamp(page,web=WEB):
    """Keep cached scripts and styles in sync after a static update."""
    def version(m):
        digest=hashlib.sha256((web/m[2]).read_bytes()).hexdigest()[:16]
        return m[1]+m[2]+'?v='+digest+m[3]
    return ASSET.sub(version,page)
def restamp(web=WEB):
    path=web/'index.html'
    page=path.read_text(encoding='utf8')
    version=stamp(page,web)
    if page!=version:path.write_text(version,encoding='utf8')
def data_uri(file):
    path=WEB/file
    mime={'.woff2':'font/woff2','.svg':'image/svg+xml','.webp':'image/webp'}[path.suffix]
    return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()
def read(file):
    return (WEB/file).read_text(encoding='utf8')
def bundle():
    page=ASSET.sub(lambda m:m[1]+m[2]+m[3],read('index.html'))
    css=re.sub(r'url\((assets/[^)]+)\)',lambda m:'url('+data_uri(m[1])+')',read('style.css'))
    page=page.replace('<link rel="stylesheet" href="style.css">','<style>\n'+css+'\n</style>')
    page=page.replace('assets/mark.svg',data_uri('assets/mark.svg'))
    files=re.findall(r'<script defer src="([\w\-]+\.js)"></script>',page)
    assert files and files[-1]=='app.js'
    page=re.sub(r'  <script defer src="[\w\-]+\.js"></script>\n','',page)
    notices='PawPost\n'+read('LICENSE.txt')+'\n\n'+'\n\n'.join(f.name+'\n'+f.read_text() for f in sorted((WEB/'assets/fonts').glob('*LICENSE.txt')))
    sources=['globalThis.PAW_LICENSES='+json.dumps(notices,ensure_ascii=True)+';']
    for name in files:
        value=read(name)
        if name=='app.js':
            for key in ['milo','pepper']:
                path='assets/'+key+'.webp'
                assert value.count(path)==1
                value=value.replace(path,data_uri(path))
        sources.append(value)
    scripts=[]
    hashes=[]
    for source in sources:
        assert '</script' not in source.lower()
        src=source.replace('\r\n','\n')
        hashes.append("'sha256-"+base64.b64encode(hashlib.sha256(src.encode()).digest()).decode()+"'")
        scripts.append('<script>'+src+'</script>')
    page=page.replace("script-src 'self'","script-src "+' '.join(hashes))
    page=page.replace("style-src 'self' 'unsafe-inline'","style-src 'unsafe-inline'")
    page=page.replace("img-src 'self' data: blob:","img-src data: blob:").replace("font-src 'self' data:","font-src data:")
    page=page.replace('</body>','\n'.join(scripts)+'\n</body>')
    assert not re.search(r'<script[^>]+src=|(?:src|href)="assets/',page)
    assert page.count('data:image/webp;base64,')==2 and page.count('data:font/woff2;base64,')==3
    return page
def attach_model():
    weights=(ROOT/'AUROC/models/PawPost.json').read_bytes()
    report=json.loads((ROOT/'evidence/findings.json').read_text())
    assert hashlib.sha256(weights).hexdigest()==report['id']
    assert len(json.loads(weights)['models'])==1 and report['bytes']==len(weights)
    js='globalThis.PAW_MODEL='+weights.decode()+';\nglobalThis.PAW_FINDINGS='+json.dumps(report,allow_nan=False)+';\n'
    (WEB/'model.js').write_text(js,encoding='utf8')
if __name__=='__main__':
    attach_model()
    restamp()
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'PawPost.html'
    dest.write_text(bundle(),encoding='utf8')
    print(dest.name, dest.stat().st_size, 'bytes',hashlib.sha256(dest.read_bytes()).hexdigest())
