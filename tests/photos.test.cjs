'use strict';
const fs=require('node:fs');
const assert=require('node:assert/strict');
const {inspect}=require('../docs/photos.js');
const rejected=(file,why)=>assert.throws(()=>inspect(file),e=>e.message===why);
for(const file of ['Kaya-1.jpg','Kaya-2.jpg','Kaya-3.jpg']){
  const bytes=fs.readFileSync('media/try/'+file);
  const [w,h]=inspect(bytes);
  assert.ok(w>=300 && h>=300);
}
for(const file of ['milo','pepper']){
  const [w,h]=inspect(fs.readFileSync('docs/assets/'+file+'.webp'));
  assert.ok(w===h && w>=512);
}
function pngHeader(w,h,animated=false){
  const b=Buffer.alloc(64);
  b.write('89504e470d0a1a0a0000000d49484452',0,'hex');
  b.writeUInt32BE(w,16); b.writeUInt32BE(h,20);
  b.write(animated?'acTL':'IDAT',37);
  return b;
}
const img=pngHeader(1200,900);
assert.deepEqual(inspect(img),[1200,900]);
assert.deepEqual(inspect(pngHeader(6000,4000)),[6000,4000]);
assert.deepEqual(inspect(pngHeader(8192,48)),[8192,48]);
rejected(pngHeader(8193,48),'tooBig');rejected(pngHeader(47,4096),'tooSmall');
rejected(pngHeader(6001,4000),'tooBig');rejected(pngHeader(640,480,true),'format');
const webp=Buffer.alloc(48);
webp.write('RIFF',0);webp.write('WEBPVP8X',8);webp[20]=2;
rejected(webp,'format');webp[20]=0;webp.writeUIntLE(799,24,3);webp.writeUIntLE(599,27,3);
assert.deepEqual(inspect(webp),[800,600]);
const truncated=Buffer.alloc(32);truncated.write('ffd8ffe1ffff',0,'hex');
rejected(truncated,'filefail');rejected(new Uint8Array(0),'filefail');
rejected(Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"></svg>'),'format');
rejected(new Uint8Array(12000001),'tooBig');
console.log('PASS | 3 fresh JPEGs, both WebP rolls, dimension and byte limits, animated and malformed formats.');
