/* PawPost  |  portrait scoring
   Standalone MobileNetV3 inference with a pure JavaScript path and an optional SIMD module.
   No network, file I/O, dependencies or persistence. Only bundled configurations are supported. */
(function(root){
  'use strict';
  function check(v){if(!v)throw new Error('Invalid PawPost model or input');}
  const sigmoid=x=>1/(1+Math.exp(-Math.max(-30,Math.min(30,x))));
  const numbers=(a,n)=>a && a.length===n && a.every(Number.isFinite);
  function bytes(s){
    if(typeof Uint8Array.fromBase64==='function')return Uint8Array.fromBase64(s);
    const raw=atob(s),x=new Uint8Array(raw.length);
    for(let i=0;i<raw.length;i++)x[i]=raw.charCodeAt(i);
    return x;
  }
  function thaw(d){
    const n=d.co*d.ci*d.k*d.k;
    const scale=new Float32Array(bytes(d.s).buffer);
    const bias=new Float32Array(bytes(d.b).buffer);
    const q=d.bits===8?new Int8Array(bytes(d.w).buffer):new Int16Array(bytes(d.w).buffer);
    check((d.bits===8||d.bits===16)&&q.length===n && numbers(bias,d.co) && numbers(scale,d.co));
    const weights=new Float32Array(n);
    for(let i=0;i<n;i++)weights[i]=q[i]*scale[i%d.co];
    return {ci:d.ci,co:d.co,k:d.k,w:weights,b:bias};
  }
  function tile(bytes,w,h,stride,side){
    check((stride===4||stride===3)&&bytes.length===w*h*stride&&w>=1&&h>=1);
    const out=new Uint8Array(3*side*side),xs=new Int32Array(2*side);
    for(let i=0;i<xs.length;i++)xs[i]=Math.floor((i*2+1)*w/(4*side))*stride;
    let pos=0;
    for(let y=0;y<side;y++){
      const lo=Math.floor((y*4+1)*h/(side*4))*w*stride;
      const hi=Math.floor((y*4+3)*h/(side*4))*w*stride;
      for(let x=0;x<2*side;x+=2){
        const a=xs[x],b=xs[x+1];
        for(let c=0;c<3;c++)
          out[pos++]=(bytes[lo+a+c]+bytes[hi+a+c]+bytes[lo+b+c]+bytes[hi+b+c]+2)>>2;
      }
    }
    return out;
  }
  function scalar(a,d,relu=false){
    const r=Float32Array.from(d.b);
    for(let j=0;j<d.co;j++){
      let total=r[j];
      for(let i=0;i<d.ci;i++)total+=a[i]*d.w[i*d.co+j];
      r[j]=relu?Math.max(0,total):total;
    }
    return r;
  }
  function pool(x,offset,n,c){
    const temp=new Float64Array(c);
    for(let i=0;i<n;i++,offset+=c)for(let k=0;k<c;k++)temp[k]+=x[offset+k];
    const out=new Float32Array(c);
    for(let i=0;i<c;i++)out[i]=temp[i]/n;
    return out;
  }
  function affine(x,a,o,d){ // JavaScript fallback, interleaved pixels
    const {w,b,num,ci,co}=d;
    for(let p=0;p<num;p++,a+=ci,o+=co){
      x.set(x.subarray(b,b+co),o);
      let addr=w;
      for(let i=a;i<a+ci;i++,addr+=co){
        const v=x[i]; if(v===0)continue;
        for(let j=0;j<co;j+=4){
          x[o+j]+=v*x[addr+j]; x[o+j+1]+=v*x[addr+j+1];
          x[o+j+2]+=v*x[addr+j+2]; x[o+j+3]+=v*x[addr+j+3];
        }
      }
    }
  }
  function depthwise(x,ix,a,o,d){
    const {w,b,num,co,k,offset}=d;
    let index=offset;
    for(let p=0;p<num;p++,o+=co){
      x.set(x.subarray(b,b+co),o);
      for(let h=0,addr=w;h<k*k;h++,addr+=co){
        const u=(ix[index++]>>2)+a;
        for(let j=0;j<co;j+=4){
          x[o+j]+=x[u+j]*x[addr+j];x[o+j+1]+=x[u+j+1]*x[addr+j+1];
          x[o+j+2]+=x[u+j+2]*x[addr+j+2];x[o+j+3]+=x[u+j+3]*x[addr+j+3];
        }
      }
    }
  }
  function machine(spec,side,fast){
    check(new Uint8Array(new Uint16Array([1]).buffer)[0]===1);
    let lib=null,limit=0,high=0,skip=0;
    const alloc=n=>{const off=limit;limit+=Math.ceil(n/16)*16;return off;};
    const plan=[];
    let n=side,channels=3;
    const indexMap=new Map();
    for(const block of spec.blocks){
      const size=n*n*channels;
      if(block.skip)skip=Math.max(skip,size);
      const ops=[];
      for(const d of block.layers){
        if(d.kind==='gate'){
          check(d.reduce.ci===channels&&d.expand.co===channels&&d.expand.ci===d.reduce.co);
          ops.push({gate:true,num:n*n,co:channels,reduce:thaw(d.reduce),expand:thaw(d.expand)});
          continue;
        }
        const {co,ci,k,step,kind,act}=d;
        check((step===1||step===2)&&co%8===0&&(k===1||k===3||k===5));
        const first=plan.length===0;
        if(first)check(ci===3 && k===3 && step===2 && kind==='conv');
        else if(kind==='depth')check(ci===1&&co===channels);
        else check(kind==='conv'&&ci===channels&&k===1&&step===1);
        const m=Math.ceil(n/step),num=m*m;
        const width=first?27:ci;
        const op={w:alloc(ci*co*k*k),b:alloc(co),num,ci:width,co,k,act,kind,src:d};
        if(kind==='depth'){
          const key=[n,k,step,co].join('/');
          if(!indexMap.has(key))indexMap.set(key,{offset:alloc(num*k*k),n,m,k,step,co});
          op.offset=indexMap.get(key).offset;
        }
        high=Math.max(high,(num+4)*co,(num+4)*width);
        ops.push(op);n=m;channels=co;
      }
      if(block.skip)check(size===n*n*channels);
      plan.push({skip:block.skip,len:n*n*channels,ops});
    }
    const head=thaw(spec.head),last=n*n;
    check(head.ci===channels&&[9,14,15].includes(head.co));
    // The zero prefix supplies depthwise boundary samples. SIMD rounds up 4 rows.
    const left=alloc(high+1024)+1024,right=alloc(high+1024)+1024,saved=alloc(skip);
    check(limit<24*1024*1024&&left!==right);
    if(fast&&root.PAW_SIMD&&typeof WebAssembly==='object'){
      try{
        const mod=new WebAssembly.Module(bytes(root.PAW_SIMD));
        lib=new WebAssembly.Instance(mod).exports;
        lib.memory.grow(Math.ceil(limit/16384)-1);
      }catch{lib=null;}
    }
    const arena=lib?lib.memory.buffer:new ArrayBuffer(limit*4);
    const x=new Float32Array(arena),ix=new Int32Array(arena);
    for(const {offset,n,m,k,step,co} of indexMap.values()){
      let index=offset;
      for(let r=0;r<m;r++)for(let c=0;c<m;c++){
        for(let y=0;y<k;y++)for(let h=0;h<k;h++){
          const yy=r*step+y-(k>>1),xx=c*step+h-(k>>1);
          ix[index++]=(yy<0||yy>=n||xx<0||xx>=n?-1:yy*n+xx)*co*4;
        }
      }
    }
    for(const block of plan)for(const d of block.ops){
      if(d.gate)continue;
      const data=thaw(d.src);x.set(data.w,d.w);x.set(data.b,d.b);delete d.src;
      if(lib)d.kernel=lib[(d.kind==='depth'?'depth':'mat')+(d.co%16?'8':'16')];
    }
    const lut=new Float32Array(768);
    for(let j=0;j<3;j++)for(let i=0;i<256;i++)
      lut[j*256+i]=Math.fround(Math.fround(i/255)-Math.fround([.485,.456,.406][j]))/Math.fround([.229,.224,.225][j]);
    function firstColumns(rgb,flip){
      let u=left;
      for(let y=0;y<side;y+=2)for(let r=0;r<side;r+=2)
        for(let j=y-1;j<=y+1;j++)for(let k=r-1;k<=r+1;k++){
          if(k<0||j<0||k>=side||j>=side){x[u++]=0;x[u++]=0;x[u++]=0;}
          else{
            const p=(j*side+(flip?side-1-k:k))*3;
            x[u++]=lut[rgb[p]];x[u++]=lut[256+rgb[p+1]];x[u++]=lut[512+rgb[p+2]];
          }
        }
    }
    function forward(rgb,flip){
      check(rgb instanceof Uint8Array && rgb.length===side*side*3);
      firstColumns(rgb,flip);
      let a=left,o=right;
      for(const block of plan){
        if(block.skip)x.copyWithin(saved,a,a+block.len);
        for(const d of block.ops){
          const {num,co}=d;
          if(d.gate){
            const r=scalar(scalar(pool(x,a,num,co),d.reduce,true),d.expand);
            for(let j=0;j<co;j++)r[j]=Math.min(6,Math.max(0,r[j]+3))/6;
            for(let p=a;p<a+num*co;p+=co)for(let j=0;j<co;j++)x[p+j]*=r[j];
            continue;
          }
          if(d.kind==='depth'){
            if(lib)d.kernel(a*4,d.w*4,d.b*4,o*4,num,co*4,d.offset*4,d.k*d.k*4);
            else depthwise(x,ix,a,o,d);
          }else if(lib)d.kernel(a*4,d.w*4,d.b*4,o*4,num,d.ci*4,co*4);
          else affine(x,a,o,d);
          const end=o+num*co;
          if(d.act!=='none'){
            if(lib)lib[d.act](4*o,4*end);
            else if(d.act==='relu')for(let j=o;j<end;j++)x[j]=Math.max(0,x[j]);
            else for(let j=o;j<end;j++)x[j]=x[j]*Math.max(0,Math.min(6,x[j]+3))/6;
          }
          const tmp=o;o=a;a=tmp;
        }
        if(block.skip){
          if(lib)lib.sum(4*a,4*(a+block.len),4*saved);
          else for(let i=0;i<block.len;i++)x[a+i]+=x[saved+i];
        }
      }
      const result=scalar(pool(x,a,last,channels),head);
      if(result.length>=14){
        const hi=Math.max(...result.subarray(10,14));
        let den=0;for(let i=10;i<14;i++)den+=Math.exp(result[i]-hi);
        result[0]=(result[0]+result[9]-hi-Math.log(den))*.5;
        if(result.length===15){
          const g=result[3],c=result[14],m=Math.max(g,-c,g-c);
          const conditional=-m-Math.log(Math.exp(g-m)+Math.exp(-c-m)+Math.exp(g-c-m));
          result[0]=(result[0]+conditional)*.5;
        }
      }
      return result.subarray(0,9);
    }
    return Object.freeze({forward,simd:!!lib,memory:arena.byteLength});
  }
  function create(spec,fast=true){
    const {side,models,calibration}=spec;
    check(spec.schema===2&&Number.isInteger(side)&&side>=96&&side%32===0&&side<=448&&models.length&&models.length<=6);
    check(calibration.length===9&&calibration.every(v=>numbers(v,2)));
    const learners=models.map(d=>{
      check((d.views===1||d.views===2)&&numbers(d.gain,9)&&numbers(d.bias,9));
      return {...d,runner:machine(d.net,side,fast)};
    });
    function infer(bytes){
      check(bytes instanceof Uint8Array && bytes.length===side*side*3);
      const logits=Array(9).fill(0);
      for(const m of learners){
        const a=m.runner.forward(bytes,false),b=m.views===2?m.runner.forward(bytes,true):a;
        for(let j=0;j<9;j++)logits[j]+=((a[j]+b[j])*.5*m.gain[j]+m.bias[j])/learners.length;
      }
      const scores=logits.map((v,j)=>sigmoid(v*calibration[j][0]+calibration[j][1]));
      check(numbers(logits,9)&&numbers(scores,9));
      return {scores,logits};
    }
    const rank=s=>root.Portrait.rank(s,spec.minimum,spec.margin);
    return Object.freeze({infer,rank,side,simd:learners.every(d=>d.runner.simd),
      memory:learners.reduce((a,d)=>a+d.runner.memory,0),tile:(x,w,h,stride=4)=>tile(x,w,h,stride,side)});
  }
  const api=Object.freeze({machine,create,tile});
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PawMobile=api;
})(globalThis);
