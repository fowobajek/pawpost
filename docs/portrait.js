/* PawPost | ranking, duplicate checks and generated test patterns */
(function (root) {
  'use strict';
  const assert = (ok, reason) => { if (!ok) throw new Error(reason); };
  function same(a,b) {
    if (!a || !b || a.length !== b.length) return false;
    for (let i=0; i<a.length; i++) if (a[i] !== b[i]) return false;
    return true;
  }
  function rank(scores,minimum=.5,margin=.15) {
    if (!scores.length) return {kind:'empty',pick:null};
    if (scores.length===1) return {kind:'single',pick:null};
    if (!scores.every(s=>Number.isFinite(s) && s>=0 && s<=1)) return {kind:'unavailable',pick:null};
    const sorted=scores.map((value,i)=>({i,value})).sort((a,b)=>b.value-a.value);
    const best=sorted[0].value;
    const gap=best-sorted[1].value;
    const kind=best<minimum?'unclear':gap+Number.EPSILON<margin?'close':'suggest';
    return {kind,pick:kind==='suggest'?sorted[0].i:null,best,gap};
  }
  // Synthetic inputs from the published notebook. No user photos enter a device check.
  function pattern({width:w,height:h,seed:s}){
    assert([w,h,s].every(Number.isInteger)&&w>0&&h>0&&w*h<=1000000&&s>=0&&s<8,'Invalid test pattern');
    const rgba=new Uint8ClampedArray(w*h*4);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const base=4*(y*w+x);
      for(let j=0;j<3;j++)rgba[base+j]=(x*(3+j)+y*(j+s+1)+(x*y+s*79)%(103+17*j)+s*53+43*j)%256;
      rgba[base+3]=255;
    }
    return rgba;
  }
  function checkScores(reference,actual){
    assert(reference.length===9&&actual.length===9&&[...reference,...actual].every(v=>Number.isFinite(v)&&v>=0&&v<=1),
           'Invalid test scores');
    const error=Math.max(...actual.map((v,i)=>Math.abs(v-reference[i])));
    return {error,pass:error<0.00005};
  }
  const api=Object.freeze({same,rank,pattern,checkScores});
  if (typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Portrait=api;
})(globalThis);
