"""Build the small SIMD operators. No WASI, filesystem, network or imports.
This generates WebAssembly text to keep simple unrolled loops readable. The
released HTML also includes pure JavaScript fallbacks for engines without SIMD.
"""
from pathlib import Path
import base64,sys
D=Path(__file__).resolve().parents[1]/'docs'
sys.path.insert(0,str(D.parent/'private/lift/packages'))

def local(x):return '(local.get $'+x+')'
def num(n):return '(i32.const '+str(n)+')'
def add(a,b):return '(i32.add '+a+' '+b+')'
def mul(a,b):return '(i32.mul '+a+' '+b+')'
def inc(x,by):return '(local.set $'+x+' '+add(local(x),by)+')'
def assign(x,val):return '(local.set $'+x+' '+val+')'
def loadv(ptr,i=0):return '(v128.load offset='+str(i*16)+' '+ptr+')'
def storev(ptr,i,val):return '(v128.store offset='+str(i*16)+' '+ptr+' '+val+')'
def op(o,*args):return '(f32x4.'+o+' '+' '.join(args)+')'
def branch(name,left,right):return '(br_if $'+name+' (i32.lt_u '+left+' '+right+'))'
def fn(name,params,ivars,vvars,lines):
    decl=lambda a,b,c:' '.join('('+a+' $'+v+' '+c+')' for v in b)
    return '\n'.join(['(func (export "'+name+'")',decl('param',params,'i32'),decl('local',ivars,'i32'),decl('local',vvars,'v128')]+lines+[')'])

def point(strips):
    # Four neighbouring pixels share a tile of 8 or 16 output channels.
    # Row counts are rounded up to four, with reserved scratch space.
    acc=lambda r,c:'z'+str(r)+str(c)
    cols=range(strips);rows=range(4)
    ptr=lambda p,r,stride:add(local(p),mul(num(r),local(stride))) if r else local(p)
    regs=[acc(r,c) for r in rows for c in cols]+['u']+['w'+str(c) for c in cols]
    a=['(loop $pixels',assign('j',num(0)),'(loop $columns',
       assign('wp',add(local('w'),local('j'))),assign('ip',local('a'))]
    for c in cols:
        a.append(assign(acc(0,c),loadv(add(local('b'),local('j')),c)))
        for r in range(1,4):a.append(assign(acc(r,c),local(acc(0,c))))
    a+=['(loop $inner']
    for c in cols:a.append(assign('w'+str(c),loadv(local('wp'),c)))
    for r in rows:
        a.append(assign('u','(v128.load32_splat '+ptr('ip',r,'ci')+')'))
        for c in cols:
            v=acc(r,c)
            a.append(assign(v,op('add',local(v),op('mul',local('u'),local('w'+str(c))))))
    a+=[inc('wp',local('co')),inc('ip',num(4)),branch('inner',local('ip'),add(local('a'),local('ci'))),')']
    for r in rows:
        for c in cols:a.append(storev(add(ptr('o',r,'co'),local('j')),c,local(acc(r,c))))
    a+=[inc('j',num(16*strips)),branch('columns',local('j'),local('co')),')',
        inc('a',mul(num(4),local('ci'))),inc('o',mul(num(4),local('co'))),
        inc('i',num(4)),branch('pixels',local('i'),local('n')),')']
    return fn('mat'+str(4*strips),'a w b o n ci co'.split(),'i j wp ip'.split(),regs,a)

def depth(strips):
    regs=['s'+str(i) for i in range(strips)]
    a=['(loop $pixels',assign('j',num(0)),'(loop $columns',
       assign('wp',add(local('w'),local('j'))),assign('ap',add(local('a'),local('j'))),
       assign('idx',local('index'))]
    for c,r in enumerate(regs):a.append(assign(r,loadv(add(local('b'),local('j')),c)))
    a+=['(loop $tap',assign('ip',add(local('ap'),'(i32.load '+local('idx')+')'))]
    for c,r in enumerate(regs):
        a.append(assign(r,op('add',local(r),op('mul',loadv(local('ip'),c),loadv(local('wp'),c)))))
    a+=[inc('idx',num(4)),inc('wp',local('co')),branch('tap',local('idx'),add(local('index'),local('k'))),')']
    for c,r in enumerate(regs):a.append(storev(add(local('o'),local('j')),c,local(r)))
    a+=[inc('j',num(16*strips)),branch('columns',local('j'),local('co')),')',inc('o',local('co')),
        inc('index',local('k')),inc('i',num(1)),branch('pixels',local('i'),local('n')),')']
    return fn('depth'+str(4*strips),'a w b o n co index k'.split(),'i j wp ip idx ap'.split(),regs,a)

def elementwise(mode):
    # Inputs to these ops have a multiple of eight channels.
    v=lambda x:op('splat','(f32.const '+str(x)+')')
    a=['(loop $go']
    for k in range(2):
        a.append(assign('x',loadv(local('a'),k)))
        if mode=='hs':
            t=op('pmin',op('pmax',op('add',local('x'),v(3)),v(0)),v(6))
            y=op('mul',op('mul',local('x'),t),v(1/6))
        elif mode=='relu':y=op('pmax',local('x'),v(0))
        else:y=op('add',local('x'),loadv(local('b'),k))
        a.append(storev(local('a'),k,y))
    if mode=='sum':a.append(inc('b',num(32)))
    a+=[inc('a',num(32)),branch('go',local('a'),local('end')),')']
    return fn(mode,('a end b' if mode=='sum' else 'a end').split(),[],['x'],a)

def compile_module():
    import wasmtime
    source='(module\n(memory (export "memory") 1 1536)\n'+'\n'.join([point(2),point(4),depth(2),depth(4),elementwise('hs'),elementwise('relu'),elementwise('sum')])+'\n)'
    raw=wasmtime.wat2wasm(source)
    (D/'simd.js').write_text('globalThis.PAW_SIMD="'+base64.b64encode(raw).decode()+'";\n')
    print(len(raw),'byte compute module')
if __name__=="__main__":compile_module()
