/* A sandbox for one open page. No checkout credentials or network.
   See settlement/ for a separate, transactional reference implementation. */
(function(root){
  'use strict';
  const gifts = Object.freeze([1000,2000,3500,5000]);
  const causes = Object.freeze(['kopi','bunga']);
  const ringgit = sen => (sen<0?'−':'') + 'RM' + (Math.abs(sen)/100).toFixed(2);
  function quote(cause,amount) {
    if (!causes.includes(cause) || !gifts.includes(amount)) throw new Error('choice');
    // Budget for Billplz Basic domestic consumer FPX plus 8% SST on the fee.
    const fee = 125+10;
    return Object.freeze({cause,amount,fee,payout:amount-fee});
  }
  function budget(amount,donors,refunded=0,minutes=30,reserve=2500) {
    if(!Number.isInteger(donors)||donors<0||donors>1000||
       !Number.isInteger(refunded)||refunded<0||refunded>donors)throw new Error('count');
    if(![30,120,240].includes(minutes)||![0,2500].includes(reserve))throw new Error('allowance');
    const q=quote('kopi',amount);
    const gross=amount*donors,refunds=amount*refunded,fees=q.fee*donors;
    const net=gross-fees-refunds,support=4000*minutes/60;
    return Object.freeze({gross,refunds,fees,net,support,reserve,remainder:net-support-reserve,
      minimum:Math.ceil((support+reserve)/q.payout)});
  }
  // A separate no-refund scenario. Exactly 1,000 independent visitors at
  // the specified common probability, each making at most one gift.
  function lossRisk(expected,minimum){
    if(![0,2,10,30].includes(expected)||!Number.isInteger(minimum)||minimum<1||minimum>22)throw new Error('scenario');
    const p=expected/1000;
    let term=(1-p)**1000,probability=term;
    for(let i=1;i<minimum;i++){
      term*=(1001-i)*p/(i*(1-p));
      probability+=term;
    }
    return Math.min(1,probability);
  }
  // Compare with the same audience seeing a direct gift request. Give the
  // existing appeal the benefit of no new overhead and no refunds.
  function compareAppeal(amount,donors,refunds,directDonors,minutes=30,reserve=2500) {
    const withCard=budget(amount,donors,refunds,minutes,reserve);
    const direct=budget(amount,directDonors,0);
    const retained=quote('kopi',amount).payout;
    const threshold=Math.floor((direct.net+withCard.support+withCard.reserve+refunds*amount)/retained)+1;
    return Object.freeze({direct:direct.net,card:withCard.remainder,
      difference:withCard.remainder-direct.net,threshold});
  }
  // Only for the fictional close-of-period exercise. Each shelter has its
  // own bank statement and processor wallet. Amounts are integer sen.
  function reconcile(cause,booked,statement){
    if(!causes.includes(cause)||!booked||!statement)throw new Error('recipient');
    const {gross,fees,refunds}=booked;
    const {opening,reload,closing,bank}=statement;
    const entries=[gross,fees,refunds,opening,reload,closing,bank];
    if(!entries.every(x=>Number.isSafeInteger(x)&&Math.abs(x)<=1000000000)||
       entries.slice(0,-1).some(x=>x<0)||refunds>gross||fees>gross)throw new Error('statement');
    const bankGap=bank-(gross-refunds-reload),creditGap=closing-(opening+reload-fees);
    return Object.freeze({cause,gross,fees,refunds,opening,reload,closing,bank,bankGap,creditGap,
      delta:closing-opening,net:gross-fees-refunds,ok:bankGap===0&&creditGap===0});
  }
  function settlement(kind,reversed=false){
    if(!['clean','shift','credit'].includes(kind)||typeof reversed!=='boolean')throw new Error('case');
    // Two fictional statements, independent of the current visitor's gift log.
    const shift=kind==='shift'?100:0;
    const entries=[
      reconcile('kopi',budget(2000,6),{opening:1000,reload:10000,closing:10190,bank:2000-shift}),
      reconcile('bunga',budget(2000,4,+reversed),{opening:12000,reload:0,
        closing:11460-(kind==='credit'?100:0),bank:(reversed?6000:8000)+shift})
    ];
    const sum=k=>entries.reduce((acc,r)=>acc+r[k],0);
    return Object.freeze({entries:Object.freeze(entries),bank:sum('bank'),delta:sum('delta'),
      net:sum('net'),ok:entries.every(r=>r.ok)});
  }
  function causeFromFragment(hash) {
    return causes.find(k=>hash==='#for-'+k) || null;
  }
  // Only an explicitly configured, public HTTPS address is safe to share.
  // Never reuse a private preview URL, sender address, token, or local file path.
  function invitation(base,cause) {
    if(!causes.includes(cause)||!base)return null;
    try {
      const url=new URL(base);
      if(url.protocol!=='https:'||url.port||url.username||url.password||url.search||url.hash||
         !/^(?:[a-z0-9-]+\.)+[a-z]{2,}$/.test(url.hostname)||
         /\.(?:local|internal|localhost|test|invalid)$/.test(url.hostname)||
         !/^\/(?:[A-Za-z0-9_-]+\/)*$/.test(url.pathname))return null;
      url.hash='for-'+cause;
      return url.href;
    }catch{return null}
  }
  function book(now=()=>Date.now()){
    // The local limit is friction for double taps. Only a trusted service
    // could enforce limits across devices or reloads.
    const all=new Map(), byKey=new Map(), seen=new Map();
    const counts=[];
    function get(id){
      if (!all.has(id)) throw new Error('missing');
      return all.get(id);
    }
    function open(cause,amount,key){
      const q=quote(cause,amount);
      if (typeof key!=='string' || !key || key.length>80) throw new Error('key');
      if (byKey.has(key)) {
        const original=get(byKey.get(key));
        if (original.amount!==amount || original.cause!==cause) throw new Error('conflict');
        return original;
      }
      const t=now();
      while(counts.length && t-counts[0]>=60000) counts.shift();
      if(counts.length>=8) throw new Error('limit');
      counts.push(t);
      const id='DEMO-'+String(all.size+1).padStart(3,'0');
      const record=Object.freeze({...q,id,state:'pending'});
      all.set(id,record);
      byKey.set(key,id);
      return record;
    }
    function event(id,action,token) {
      const row=get(id);
      if (typeof token!=='string' || !token || token.length>120) throw new Error('token');
      if (seen.has(token)) {
        const prior=seen.get(token);
        if (prior.action!==action || prior.id!==id) throw new Error('conflict');
        return row;
      }
      const allowed=row.state==='pending'?['paid','declined','cancelled']:row.state==='paid'?['refunded']:[];
      if (!allowed.includes(action) && row.state!==action) throw new Error('transition');
      seen.set(token,{id,action});
      const next=Object.freeze({...row,state:action});
      all.set(id,next);
      return next;
    }
    const rows=()=>Array.from(all.values()).reverse();
    function totals(){
      let gross=0, fees=0, refunds=0, paid=0;
      for(const row of all.values()) {
        if (row.state==='paid'||row.state==='refunded'){
          gross+=row.amount; fees+=row.fee;
          if(row.state==='refunded') refunds+=row.amount;
          else paid++;
        }
      }
      return Object.freeze({gross,fees,refunds,net:gross-fees-refunds,paid});
    }
    return Object.freeze({open,event,get,rows,totals});
  }
  const api=Object.freeze({gifts,causes,ringgit,quote,book,budget,lossRisk,compareAppeal,reconcile,settlement,causeFromFragment,invitation});
  if(typeof module!=='undefined' && module.exports) module.exports=api;
  else root.PawGifts=api;
})(globalThis);
