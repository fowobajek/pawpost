'use strict';
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');
const hash = input => createHash('sha256').update(input).digest('hex');
const bytes = fs.readFileSync('AUROC/models/PawPost.json');
const {id,checks} = require('../evidence/findings.json');
assert.equal(hash(bytes),id);
assert.equal(id,'24a1ae0ecf17d375345bf6baeb05a3591579f6aa3bb1ce4234567e8db7f30dc3');
globalThis.Portrait = require('../docs/portrait.js');
require('../docs/model.js');
require('../docs/simd.js');
const mobile = require('../docs/mobile.js');
assert.deepEqual(PAW_FINDINGS,require('../evidence/findings.json'));
assert.equal(PAW_MODEL.models.length,1);
assert.deepEqual(PAW_MODEL,JSON.parse(bytes));
assert.equal(PAW_MODEL.models[0].views,1);
assert.equal(PAW_MODEL.side,320);
assert.equal(PAW_MODEL.minimum,.5);
assert.equal(PAW_MODEL.margin,.15);
assert.equal(checks.length,8);
for (const fast of [true,false]){
  const engine=mobile.create(PAW_MODEL,fast);
  let largest=0;
  for(const sample of checks){
    const inputs=Portrait.pattern(sample);
    const pixels=engine.tile(inputs,sample.width,sample.height);
    assert.equal(hash(pixels),sample.sha256);
    const result=Portrait.checkScores(sample.scores,engine.infer(pixels).scores);
    assert.ok(result.pass);
    largest=Math.max(largest,result.error);
  }
  assert.equal(engine.rank([.1,.5]).pick,1);
  assert.equal(engine.rank([.49,.1]).pick,null);
  assert.equal(engine.rank([.7,.72]).pick,null);
  assert.equal(engine.rank([.65,.50]).pick,0);
  assert.equal(engine.rank([.99]).pick,null);
  assert.equal(engine.rank([NaN,.72]).pick,null);
  console.log(engine.simd?'SIMD':'JavaScript',checks.length*9,'scores agree. Maximum error', largest);
}
