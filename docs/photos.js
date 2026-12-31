/* Header checks happen before the browser decodes pixels. Decode only still JPEG, PNG and WebP files.
   Pixel data stays in memory. All exports are independent canvas re-encodings. */
(function(root){
  'use strict';
  function guard(w,h) {
    if(w<48 || h<48)throw new Error('tooSmall');
    if(w>8192 || h>8192 || w*h>24000000)throw new Error('tooBig');
    return [w,h];
  }
  function inspect(bytes) {
    const n=bytes.length, view=new DataView(bytes.buffer,bytes.byteOffset,n);
    const word=(i,little=false)=>view.getUint16(i,little);
    const tag=i=>String.fromCharCode(...bytes.slice(i,i+4));
    if(n>12000000)throw new Error('tooBig');
    if(n<24)throw new Error('filefail');
    if(view.getUint32(0)===0x89504e47 && view.getUint32(4)===0x0d0a1a0a && tag(12)==='IHDR'){
      let i=8;
      while(i+8<=n) {
        if(tag(i+4)==='acTL')throw new Error('format');
        if(tag(i+4)==='IDAT')break;
        i+=view.getUint32(i)+12;
      }
      return guard(view.getUint32(16),view.getUint32(20));
    }
    if(tag(0)==='RIFF' && tag(8)==='WEBP' && n>=30){
      const size=i=>1+word(i,true)+bytes[i+2]*65536;
      if(tag(12)==='VP8X'){
        if(bytes[20]&2)throw new Error('format');
        return guard(size(24),size(27));
      }
      if(tag(12)==='VP8 ')return guard(word(26,true)&16383,word(28,true)&16383);
      if(tag(12)==='VP8L')return guard((word(21,true)&16383)+1,((view.getUint32(21,true)>>>14)&16383)+1);
    }
    if(word(0)===0xffd8) {
      let i=2;
      while(i+8<n){
        if(bytes[i++]!==255)break;
        while(i<n && bytes[i]===255)i++;
        const marker=bytes[i++];
        if(marker===0xda || marker===0xd9 || i+7>n)break;
        const len=word(i);
        if(len<2 || i+len>n)break;
        if([0xc0,0xc1,0xc2].includes(marker))return guard(word(i+5),word(i+3));
        i+=len;
      }
      throw new Error('filefail');
    }
    throw new Error('format');
  }
  function canvas(w,h){
    const c=document.createElement('canvas');
    c.width=w;c.height=h;return c;
  }
  function sample(bitmap) {
    const w=bitmap.width,h=bitmap.height;
    guard(w,h);
    // Keep at most about 1/24 of a full photo in a temporary canvas.
    const rows=16, size=root.PAW_MODEL.side*2;
    const c=canvas(w,Math.ceil(h*rows/size)+2);
    const ctx=c.getContext('2d',{alpha:false,willReadFrequently:true});
    ctx.fillStyle='#fff';
    const center=(i,d)=>Math.floor((i*2+1)*d/(size*2));
    const grid=new Uint8Array(size*size*3);
    const cols=Array.from({length:size},(_,x)=>4*center(x,w));
    let idx=0;
    for(let cy=0;cy<size;cy+=rows) {
      const first=center(cy,h),count=center(cy+rows-1,h)-first+1;
      ctx.fillRect(0,0,w,count);
      ctx.drawImage(bitmap,0,first,w,count,0,0,w,count);
      const rgba=ctx.getImageData(0,0,w,count).data;
      for(let y=cy;y<cy+rows;y++){
        const start=(center(y,h)-first)*w*4;
        for(let x=0;x<size;x++) {
          const pos=start+cols[x];
          grid[idx++]=rgba[pos];grid[idx++]=rgba[pos+1];grid[idx++]=rgba[pos+2];
        }
      }
    }
    c.width=c.height=1;
    return root.PawMobile.tile(grid,size,size,3,root.PAW_MODEL.side);
  }
  function shrink(bitmap){
    const factor=Math.min(1,1820/Math.max(bitmap.width,bitmap.height));
    const c=canvas(Math.round(bitmap.width*factor),Math.round(bitmap.height*factor));
    const ctx=c.getContext('2d',{alpha:false});
    ctx.fillStyle='#fff';ctx.fillRect(0,0,c.width,c.height);
    ctx.imageSmoothingQuality='high';
    ctx.drawImage(bitmap,0,0,c.width,c.height);
    return c;
  }
  async function decode(file){
    if(file.size>12000000)throw new Error('tooBig');
    const data=new Uint8Array(await file.arrayBuffer());
    const [w,h]=inspect(data);
    let bitmap,url;
    try{
      if(typeof createImageBitmap==='function'){
        try{bitmap=await createImageBitmap(file,{imageOrientation:'from-image'})}catch{}
      }
      if(!bitmap){
        bitmap=new Image();
        url=URL.createObjectURL(file);
        bitmap.src=url;
        await bitmap.decode();
      }
      if((bitmap.width!==w || bitmap.height!==h) && (bitmap.width!==h || bitmap.height!==w))throw new Error('filefail');
      const pixels=sample(bitmap);
      if(!pixels.some((v,i)=>Math.abs(v-pixels[i%3])>1))throw new Error('blank');
      return {pixels,source:shrink(bitmap)};
    }finally{
      if(bitmap && bitmap.close)bitmap.close();
      if(url)URL.revokeObjectURL(url);
    }
  }
  const api=Object.freeze({inspect,canvas,sample,decode});
  if(typeof module!=='undefined' && module.exports)module.exports=api;
  else root.PawPhotos=api;
})(globalThis);
