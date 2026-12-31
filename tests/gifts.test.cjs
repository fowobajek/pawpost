'use strict';
const assert=require('node:assert/strict');
const {book,quote,ringgit,gifts,causes,budget,causeFromFragment,invitation}=require('../docs/gifts.js');
const fixtures=[135,135,135,135];
for (const cause of causes) gifts.forEach((g,i)=>{
  const q=quote(cause,g);
  assert.equal(q.fee,fixtures[i]); assert.equal(q.payout,g-fixtures[i]);
});
assert.equal(ringgit(1865),'RM18.65');
for (const x of [undefined,0,-2000,0.2,NaN,'2000',1500,100000000])assert.throws(()=>quote('kopi',x));
assert.throws(()=>quote('unlisted',2000));
let time=0;
const b=book(()=>time);
const {id}=b.open('kopi',2000,'first');
assert.equal(b.open('kopi',2000,'first').id,id);
assert.throws(()=>b.open('bunga',2000,'first'));
assert.throws(()=>b.event(id,'refunded','r'));
b.event(id,'paid','p');
for(let i=0;i<100;i++) b.event(id,'paid','p');
assert.equal(b.totals().net,1865);
assert.throws(()=>b.event(id,'cancelled','p'));
assert.throws(()=>b.event(id,'declined','second'));
assert.throws(()=>{b.get(id).amount=1});
assert.throws(()=>b.get('unknown'));
b.event(id,'refunded','r');
b.event(id,'refunded','r');
b.event(id,'paid','p');
assert.throws(()=>b.event(id,'paid','pz'));
assert.deepEqual(b.totals(),{gross:2000,fees:135,refunds:2000,net:-135,paid:0});
for(let i=1;i<8;i++){
  const order=b.open('bunga',1000,'req'+i);
  b.event(order.id,i%2?'declined':'cancelled','e'+i);
  assert.throws(()=>b.event(order.id,'paid','revival'+i));
}
assert.equal(b.totals().net,-135);
assert.throws(()=>b.open('kopi',3500,'rush'),/limit/);
time=60000;
const next=b.open('kopi',3500,'rush');
assert.throws(()=>b.event(next.id,'paid','p'));
b.event(next.id,'paid','new');
assert.equal(b.totals().net,3230);
assert.equal(b.rows().length,9);
assert.equal(book().totals().net,0);
for(const [i,g] of gifts.entries())assert.equal(budget(g,10).minimum,[6,3,2,1][i]);
for(const [n,r,net] of [[0,0,-4500],[2,0,-770],[10,0,14150],[10,1,12150],[30,0,51450]]){
  assert.equal(budget(2000,n,r).remainder,net);
}
for(const x of [-1,1.3,1001,NaN,'20'])assert.throws(()=>budget(2000,x));
assert.throws(()=>budget(2000,0,1));
const address='https://example.org/PawPost/';
for(const id of causes){
  const link=invitation(address,id);
  assert.equal(link,address+'#for-'+id);
  assert.equal(causeFromFragment(new URL(link).hash),id);
}
for(const url of ['',null,'file:///home/page','http://localhost/','https://127.0.0.1/',
     address+'?secret=3',address+'#note','https://preview.local/',address+'me.html']){
  assert.equal(invitation(url,'bunga'),null);
}
for(const id of ['','kopi?amount=35','kopi%20','else','__proto__','https://example.org']){
  assert.equal(invitation(address,id),null);assert.equal(causeFromFragment('#for-'+id),null);
}
console.log('PASS | 1,000-user calculator, all break-even points, safe invitations, invalid paths and causes.');
console.log('PASS | 8 quotes, invalid amounts and recipients, 100 replays, retry conflicts, limits, cancellation, decline, reversal, refund, reset.');
const {compareAppeal}=require('../docs/gifts.js');
assert.deepEqual(compareAppeal(2000,10,0,8),{direct:14920,card:14150,difference:-770,threshold:11});
assert.equal(compareAppeal(2000,10,0,7).difference,1095);
assert.equal(compareAppeal(2000,10,1,8).threshold,12);
for(const value of gifts) for(const direct of Array.from({length:31},(_,i)=>i)){
  for(const donors of [0,2,10,30]) for(const returned of (donors?[0,1]:[0])){
    const comparison=compareAppeal(value,donors,returned,direct);
    const net=n=>(value-135)*n;
    const gain=n=>net(n)-4500-returned*value-net(direct);
    assert.equal(comparison.difference,gain(donors));
    assert.ok(gain(comparison.threshold)>0 && gain(comparison.threshold-1)<=0);
  }
}
for(const v of [-1,0.2,1001,NaN,'8'])assert.throws(()=>compareAppeal(2000,10,1,v));
console.log('PASS | 868 comparison scenarios for direct giving, including negative margins and exact gift thresholds.');
// Compare every workload and hosting setting against the independent Python
// calculation. The fixtures are numeric CSVs with plain field names.
const {lossRisk}=require('../docs/gifts.js');
const readRows=name=>{
  const rows=require('node:fs').readFileSync(require('node:path').join(__dirname,'..','evidence',name+'.csv'),'utf8').trim().split(/\r?\n/);
  const fields=rows.shift().split(',');
  return rows.map(line=>{
    const numbers=line.split(',').map(Number);
    assert.ok(numbers.length===fields.length && numbers.every(Number.isFinite));
    return Object.fromEntries(fields.map((k,i)=>[k,numbers[i]]));
  });
};
const scenarios=readRows('direct'),workloads=readRows('viability');
assert.equal(scenarios.length,5208);
assert.equal(workloads.length,72);
const ids=new Set();
for(const r of scenarios){
  const settings=[r.gift_myr*100,r.card_gifts,r.card_refunds,r.direct_gifts,r.support_minutes,r.hosting_myr*100];
  ids.add(settings.join('/'));
  const v=compareAppeal(...settings);
  const net=gifts=>(settings[0]-135)*gifts-4000*settings[4]/60-settings[5]-settings[2]*settings[0];
  assert.equal(v.card,Math.round(r.card_net_myr*100));
  assert.equal(v.direct,Math.round(r.direct_net_myr*100));
  assert.equal(v.difference,Math.round(r.difference_myr*100));
  assert.equal(v.threshold,r.card_gifts_to_beat);
  assert.ok(net(v.threshold)>v.direct && net(v.threshold-1)<=v.direct);
}
assert.equal(ids.size,5208);
for(const r of workloads){
  const n=Math.round(1000*r.probability);
  const v=budget(r.gift_myr*100,n,0,r.support_minutes,r.hosting_myr*100);
  assert.equal(v.remainder,Math.round(100*r.expected_after_cost_myr));
  assert.equal(v.minimum,r.gifts_to_cover);
  assert.ok(Math.abs(lossRisk(n,v.minimum)-r.probability_of_loss)<1e-9);
}
assert.equal(lossRisk(0,3),1);
assert.throws(()=>lossRisk(10,23));
assert.throws(()=>lossRisk(80,4));
assert.throws(()=>budget(2000,10,0,-1,2500));
assert.throws(()=>compareAppeal(2000,10,1,7,30,'2500'));
console.log('PASS | 5,208 combinations of gifts, fees, refunds, staff time, hosting and direct appeals plus 72 binomial loss risks.');

// Compare the browser with a separate SQLite ledger, including duplicate events.
const {settlement,reconcile}=require('../docs/gifts.js');
const samples=require('../evidence/settlement.json');
assert.equal(samples.length,6);
for(const {scenario,refunded,result} of samples){
  const tested=settlement(scenario,refunded);
  assert.deepEqual(tested,result);
  assert.equal(tested.ok,scenario==='clean');
  assert.equal(tested.bank+tested.delta-tested.net,scenario==='credit'?-100:0);
}
assert.throws(()=>settlement('other'));
assert.throws(()=>settlement('shift',1));
const paidKopi=budget(2000,6);
for(const input of [null,{}, {bank:true,closing:10190,reload:10000,opening:1000},
    {bank:2000,opening:1000,closing:10190.01,reload:10000}]){
  assert.throws(()=>reconcile('kopi',paidKopi,input));
}
for(const shift of [1,-1,100,-100]){
  const check=reconcile('kopi',paidKopi,{opening:1000,closing:10190-shift,bank:2000+shift,reload:10000});
  assert.equal(check.net,check.bank+check.delta);
  assert.equal(check.ok,false);
}
console.log('PASS | 6 separate settlement cases match SQLite, including offsetting bank errors and retained fees.');
