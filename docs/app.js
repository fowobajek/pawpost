/* PawPost. This static page uses no analytics, accounts, remote font requests,
   server-side inference, cookies or persistence. Only this tab holds the roll. */
(function(){
  'use strict';
  const $=id=>document.getElementById(id);
  const all=selector=>Array.from(document.querySelectorAll(selector));
  const A=globalThis.PawArt, P=globalThis.Portrait, F=globalThis.PawPhotos, G=globalThis.PawGifts;
  const E=globalThis.PAW_FINDINGS, words=globalThis.PawWords;
  const PUBLIC_SITE='https://fowobajek.github.io/pawpost/'; // Optional. Set only to a verified public HTTPS directory after deployment.
  const icons={
    globe:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M3 12h18 M12 3C6.5 8 6.5 16 12 21C17.5 16 17.5 8 12 3Z',
    cat:'M4 10Q3 6 4 3L9 6Q12 5 15 6L20 3Q21 6 20 10C25 24-1 24 4 10M8 11v1m8-1v1m-5 3h2',
    dog:'M6 6Q4 4 2 9Q0 16 5 15L7 9M18 6Q20 4 22 9Q24 16 19 15L17 9M6 6Q12 2 18 6M5 15C6 23 18 23 19 15M9 11v1m6-1v1m-4 3h2l-1 1z',
    receipt:'M5 3H19V21L16 19L13 21L10 19L7 21L5 20ZM9 8H15M9 12H14',
    add:'M12 16V3M7 8l5-5 5 5M4 14v4q0 3 3 3h10q3 0 3-3v-4',
    check:'M5 12l5 5L20 6',
    spark:'M10 3Q11 10 18 12Q11 13 10 21Q9 13 2 12Q9 10 10 3ZM19 2q0 4 3 4-3 0-3 4 0-4-3-4 3 0 3-4Z',
    lock:'M7 10V7a5 5 0 0 1 10 0v3M5 10h14v11H5ZM12 14v3',
    pen:'M4 16L16 4q2-2 4 0t0 4L8 20L3 21ZM14 6l4 4M13 21h8',
    expand:'M9 4H4v5 M15 4h5v5M9 20H4v-5M15 20h5v-5',
    paw:'M6 15Q12 6 18 15Q23 23 12 20Q1 23 6 15M4 8a1.8 2.4 0 1 1 0 4.8A1.8 2.4 0 1 1 4 8M9 3a1.8 2.4 0 1 1 0 4.8A1.8 2.4 0 1 1 9 3M15 3a1.8 2.4 0 1 1 0 4.8A1.8 2.4 0 1 1 15 3M20 8a1.8 2.4 0 1 1 0 4.8A1.8 2.4 0 1 1 20 8',
    sliders:'M3 7h3m5 0h10M3 17h10m5 0h3M11 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
    download:'M12 3v12M7 10l5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
    heart:'M12 21C9 18 2 13 2 8a5.5 5.5 0 0 1 10-3 5.5 5.5 0 0 1 10 3c0 5-7 10-10 13z',
    stamp:'M4 3h3q2 3 4 0h3q2 3 4 0h2v4q-3 2 0 4v3q-3 2 0 4v3h-4q-2-3-4 0H9q-2-3-4 0H4v-4q3-2 0-4v-3q3-2 0-4ZM9 9h6v6H9Z',
    phone:'M6 4Q6 2 8 2H16Q18 2 18 4V20Q18 22 16 22H8Q6 22 6 20ZM11 18h2',
    x:'M6 6l12 12M6 18L18 6',
    bowl:'M2 12h20Q20 21 12 21Q4 21 2 12ZM6 9Q5 6 8 5T12 7Q15 4 18 7L19 9',
    cross:'M9 3h6v6h6v6h-6v6H9v-6H3V9h6Z',
    copy:'M9 8h11v13H9ZM5 16H3V3h11v2',
    arrow:'M4 12h15m-5-5 5 5-5 5'
  };
  function icon(key){
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('class','i');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
    const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',icons[key]);svg.append(path);
    return svg;
  }
  function el(tag,cls='',...kids){
    const item=document.createElement(tag);if(cls)item.className=cls;
    item.append(...kids.filter(k=>k!==undefined && k!==null));return item;
  }
  const span=s=>el('span','',s), para=(s,cls='')=>el('p',cls,s);
  function button(label,fn,cls='plain',symbol=''){
    const b=el('button',cls,symbol?icon(symbol):null,label?span(label):null);
    b.type='button';b.addEventListener('click',fn);return b;
  }
  const row=(s,value,cls='')=>el('div','row '+cls,span(s),el('strong','',value));
  const press=(b,active)=>b.setAttribute('aria-pressed',String(active));
  const label=(b,s)=>b.setAttribute('aria-label',s);
  const tenths=new Intl.NumberFormat('en-MY',{minimumFractionDigits:1,maximumFractionDigits:1});
  const percent=v=>tenths.format(Math.round(v*1e10)/1e8)+'%';
  const count=n=>n.toLocaleString('en-MY');
  const frame=()=>({fit:'fill',zoom:1,x:.5,y:.5});
  const pause=()=>new Promise(resolve=>requestAnimationFrame(()=>resolve()));
  const book=G.book(), sampleRolls=new Map();
  let active='milo', lang='en', t=words.en, theme='fern', messageIndex=0, special=false;
  let compare, busy=false, drawing=false, lastError=[], notice, ticket=0, closeHandler=null, quickPick=false;
  let current={cause:'kopi',amount:2000}, model=null;
  let mine={photos:[],selected:0}, roll={photos:[],selected:0};
  // Only an explicit fragment or the in-page control changes this tab.
  // There is no assignment, tracking or collection of individual decisions.
  let suggestions=location.hash!=='#manual';
  try{model=globalThis.PawMobile.create(globalThis.PAW_MODEL)}catch{}
  const pickFor=items=>suggestions&&model?model.rank(items.map(q=>q.score)).pick:null;
  const decision=()=>busy?{kind:'loading',pick:null}:!suggestions&&roll.photos.length>1?
    {kind:'manual',pick:null}:model?model.rank(roll.photos.map(q=>q.score)):P.rank(roll.photos.map(()=>null));
  const currentPhoto=()=>roll.photos[roll.selected] || null;
  const edit=$('message'), modal=$('modal');
  let feedback;
  function showNotice(message){
    const item=modal.open?(feedback||$('toast')):$('toast');
    item.textContent=message;item.hidden=false;
    clearTimeout(notice);
    notice=setTimeout(()=>{item.hidden=true},3800);
  }
  function setErrors(keys){
    lastError=Array.from(new Set(keys));
    $('fileStatus').textContent=lastError.map(k=>t[k]||t.filefail).join(' ');
    $('fileStatus').hidden=!lastError.length;
  }
  function opts(){
    const photo=currentPhoto();
    return {theme,lang,source:photo?.source,frame:photo?.frame||frame(),special,
      petName:$('petName').value,toName:$('toName').value,message:edit.value};
  }
  function greeting(){
    const o=opts();
    const to=A.clean(o.toName),from=A.clean(o.petName);
    return [(lang==='ms'?'Buat ':'Dear ')+(to||(lang==='ms'?'sahabat':'friend'))+',',A.clean(o.message),
      (lang==='ms'?'Salam, ':'Love, ')+(from||(lang==='ms'?'si comel':'a friend'))].filter(Boolean).join('\n');
  }
  function draw(){
    const o=opts();A.draw($('card'),o);
    $('used').textContent=edit.value.length+' / 96';
    label($('card'),[t.postcard,t.photo+' '+(roll.selected+1),greeting(),special?t.stampOn:''].filter(Boolean).join(' · '));
  }
  function scheduleDraw(){
    if(!drawing){drawing=true;requestAnimationFrame(()=>{drawing=false;draw()})}
  }
  function updateButtons(){
    const has=currentPhoto()!==null, isMine=active==='mine';
    $('upload').hidden=isMine && mine.photos.length>=5;
    $('quickAdd').disabled=busy;
    $('quickText').textContent=lang==='ms'?(mine.photos.length?'Pilih foto':'Guna foto saya'):(mine.photos.length?'Edit photos':'Use my photos');
    $('remove').hidden=!isMine||!has;
    $('clear').hidden=mine.photos.length===0;
    $('drop').dataset.count=active!=='mine' && !roll.photos.length?'loading':String(roll.photos.length);
    $('rollInfo').textContent=isMine?t.selection(roll.photos.length):t.sample;
    for(const id of ['download','give','expand','crop','wallpaper'])$(id).disabled=busy||!has;
    $('why').disabled=busy;
    for(const id of ['clear','remove','upload'])$(id).disabled=busy;
    for(const choice of all('[data-roll]')){
      choice.hidden=choice.dataset.roll==='mine' && !mine.photos.length && !isMine;
      choice.disabled=busy;press(choice,choice.dataset.roll===active);
    }
    for(const choice of all('[data-theme]'))press(choice,choice.dataset.theme===theme);
    $('giftCount').textContent=String(book.rows().length);
    $('giftCount').hidden=!book.rows().length;
    $('reward').hidden=book.totals().paid===0;
    $('stampToggle').textContent=special?t.stampOn:t.stampOff;
    press($('stampToggle'),special);
  }
  function advice(){
    compare=decision();
    const picked=roll.selected===compare.pick;
    const entries={
      loading:[t.loading,t.local],empty:[t.intro,t.add],single:[t.one,t.single],
      close:[t.closeCall,t.choose],unclear:[t.unclear,t.unclearHelp],unavailable:[t.manual,t.unavailable],
      manual:[t.off,t.choose],
      suggest:[t.stands(compare.pick+1),picked?t.recommended:t.alternative]
    };
    const [title,note]=entries[compare.kind];
    $('pickTitle').textContent=title;$('pickNote').textContent=note;
    $('advice').classList.toggle('tie',['close','unclear','unavailable'].includes(compare.kind));
  }
  function thumbnail(source,size=200) {
    const c=F.canvas(size,size);const ctx=c.getContext('2d',{alpha:false});
    const edge=Math.min(source.width,source.height);
    ctx.drawImage(source,(source.width-edge)/2,(source.height-edge)/2,edge,edge,0,0,size,size);
    c.setAttribute('aria-hidden','true');return c;
  }
  function render(focus=false){
    updateButtons();advice();draw();
    const thumbs=$('thumbs');thumbs.replaceChildren();
    roll.photos.forEach((photo,i)=>{
      const b=button('',()=>{roll.selected=i;roll.manual=true;render(true)},'thumb');
      label(b,t.select+' '+(i+1)+(compare.pick===i?' · '+t.pick:''));
      b.disabled=busy;press(b,roll.selected===i);
      b.append(thumbnail(photo.source));
      if(compare.pick===i)b.append(el('span','badge',icon('spark')));
      if(roll.selected===i)b.append(el('span','check',icon('check')));
      thumbs.append(b);
      if(focus && i===roll.selected)b.focus({preventScroll:true});
    });
  }
  function scoreIfNeeded(photo){
    if(photo.score!=null || !suggestions || !model)return;
    try{photo.score=model.infer(photo.pixels).scores[0]}catch{}
  }
  function toggleSuggestions(on){
    if(busy||!model)return;
    suggestions=on;
    for(const entry of [mine,...sampleRolls.values()]){
      if(entry.photos.length>1&&on)entry.photos.forEach(scoreIfNeeded);
      if(!entry.manual)entry.selected=pickFor(entry.photos)??0;
    }
    render();
  }
  function preference(){
    const check=el('input');check.type='checkbox';check.checked=suggestions&&!!model;
    check.disabled=busy||!model;
    check.onchange=()=>toggleSuggestions(check.checked);
    return el('div','preference',el('label','refund-option',check,t.auto),para(t.offHelp,'subtle'));
  }
  async function example(key){
    if(sampleRolls.has(key))return sampleRolls.get(key);
    const img=new Image();
    img.src=key==='milo'?'assets/milo.webp':'assets/pepper.webp';
    await img.decode();
    const side=img.naturalWidth/2,d=side-6;
    const photos=[];
    for(let i=0;i<4;i++){
      const c=F.canvas(d,d);
      c.getContext('2d',{alpha:false}).drawImage(img,(i%2)*side+3,(i>>1)*side+3,d,d,0,0,d,d);
      const photo={source:c,pixels:F.sample(c),frame:frame(),score:null};
      scoreIfNeeded(photo);photos.push(photo);
      if(i===1)await pause();
    }
    const selected=pickFor(photos)??0;
    const result={photos,selected};
    sampleRolls.set(key,result);
    return result;
  }
  function rename(key){
    const field=$('petName');
    if(!field.value.trim() || ['Milo','Pepper'].includes(field.value)){
      field.value=key==='mine'?'':key==='milo'?'Milo':'Pepper';
    }
  }
  async function switchRoll(key){
    if(busy)return;
    busy=true;updateButtons();advice();setErrors([]);
    try{
      const data=key==='mine'?mine:await example(key);
      active=key;roll=data;rename(key);
    }catch{active='mine';roll=mine;rename('mine');setErrors(['filefail'])}
    finally{busy=false;render()}
  }
  async function include(list){
    if(busy || !list.length)return;
    const files=Array.from(list);
    const errors=[];
    if(files.length>5)errors.push('tooMany');
    busy=true;updateButtons();advice();setErrors([]);
    let added=0;
    for(const file of files.slice(0,5)){
      if(mine.photos.length>=5){errors.push('full');break}
      try{
        const v=await F.decode(file);
        if(mine.photos.some(q=>P.same(q.pixels,v.pixels))){errors.push('repeated');continue}
        mine.photos.push({...v,frame:frame(),score:null});added++;
      }catch(e){errors.push(['tooBig','tooSmall','format','blank'].includes(e.message)?e.message:'filefail')}
      await pause();
    }
    if(added){
      roll=mine;active='mine';rename(active);
      if(mine.photos.length>1)mine.photos.forEach(scoreIfNeeded);
      // Appending never changes an explicit choice. Without one, use the
      // same rule whether the files arrived together or one at a time.
      if(!mine.manual)roll.selected=pickFor(roll.photos)??0;
    }
    busy=false;setErrors(errors);render();
    if(quickPick){quickPick=false;$('picker').scrollIntoView({block:'center'})}
  }
  function clearMine(){
    if(busy)return;
    mine.photos.forEach(item=>{item.source.width=item.source.height=1;item.pixels.fill(0)});
    mine={photos:[],selected:0};setErrors([]);
    if(active==='mine'){roll=mine;$('petName').value='';render();$('upload').focus()}
    else render();
  }
  function removePhoto(){
    if(busy || active!=='mine')return;
    if(mine.photos.length===1){clearMine();return}
    const removed=mine.photos.splice(mine.selected,1)[0];
    removed.source.width=removed.source.height=1;removed.pixels.fill(0);
    mine.selected=pickFor(mine.photos)??Math.min(mine.selected,mine.photos.length-1);
    mine.manual=false;setErrors([]);render(true);
  }
  function translate(){
    t=words[lang];document.documentElement.lang=lang;document.title=t.name;
    all('[data-t]').forEach(n=>{n.textContent=t[n.dataset.t]});
    $('headline').textContent=t.headline;$('accent').textContent=t.accent;
    $('petName').placeholder=t.placeholderPet;$('toName').placeholder=t.placeholderTo;edit.placeholder=t.placeholderMsg;
    if(messageIndex!==null)edit.value=t.messages[messageIndex][1];
    $('langLabel').textContent=lang==='en'?'BM':'EN';
    label($('language'),lang==='en'?'Tukar ke Bahasa Melayu':'Switch to English');
    label($('history'),t.log);label($('expand'),t.enlarge);label($('preview'),t.postcard);label($('theme'),t.ink);
    all('[data-theme]').forEach((b,i)=>label(b,t.themes[i]));
    setErrors(lastError);render();
  }
  function popup(title,wide=false,onDismiss=null){
    closeHandler=onDismiss;
    const host=$('modalBody');
    const x=button('',dismiss,'x','x');
    label(x,t.close);
    const heading=el('h2','',title);heading.id='modalHeading';heading.tabIndex=-1;
    const body=el('div','dialog-main');
    feedback=para('','note-block');feedback.hidden=true;feedback.setAttribute('role','status');
    modal.classList.toggle('wide',wide);
    host.replaceChildren(el('div','dialog-head',heading,x),body,feedback);
    if(!modal.open)modal.showModal();
    modal.scrollTop=0;heading.focus({preventScroll:true});
    $('toast').hidden=true;
    return body;
  }
  function finish(){
    closeHandler=null;
    if(modal.open)modal.close();
    $('modalBody').replaceChildren();feedback=null;
  }
  function dismiss(){
    const after=closeHandler;finish();if(after)after();
  }
  modal.addEventListener('cancel',e=>{e.preventDefault();dismiss()});
  modal.addEventListener('click',e=>{
    if(e.target!==modal)return;
    const b=modal.getBoundingClientRect();
    if(e.clientX<b.left || e.clientX>b.right || e.clientY<b.top || e.clientY>b.bottom)dismiss();
  });
  const primary=(s,f,sym='')=>button(s,f,'btn primary full',sym);
  const sandbox=()=>el('div','sandbox',icon('lock'),span(t.sandbox));
  function compareCards(){
    if(busy||roll.photos.length<2)return;
    // Shuffle the display only. Preserve the actual file order, edits and model decision.
    const order=roll.photos.map((_,i)=>i);
    for(let i=order.length-1;i>0;i--){
      const j=Math.floor(Math.random()*(i+1));[order[i],order[j]]=[order[j],order[i]];
    }
    const name=pos=>t.cardLetter+' '+String.fromCharCode(65+pos);
    function version(pos,width){
      const photo=roll.photos[order[pos]];
      return rendered(width,Math.round(width*1192/1680),{source:photo.source,frame:photo.frame});
    }
    function grid(focus=-1){
      const b=popup(t.compareCards,true),items=el('div','proofs');
      order.forEach((v,pos)=>{
        const c=version(pos,756);
        c.setAttribute('aria-hidden','true');
        const item=button('',()=>inspect(pos),'proof');
        item.append(c,el('span','',name(pos),icon('expand')));items.append(item);
      });
      b.append(para(t.noScores),items,el('div','center',button(t.stay,finish)));
      if(focus>=0)items.children[focus].focus();
    }
    function inspect(pos){
      const b=popup(name(pos),true);
      const preview=version(pos,1344);preview.className='dialog-preview proof-preview';
      const check=button(t.focusCheck,()=>magnify(pos),'btn secondary','expand');
      b.append(preview,el('div','actions',check,button(t.useThis,()=>{
        roll.selected=order[pos];roll.manual=true;finish();render(true);
        showNotice(t.usingPhoto(roll.selected+1));
      },'btn primary','check')),el('div','center',button(t.allCards,()=>grid(pos)),button(t.stay,finish)));
    }
    function magnify(pos){
      const b=popup(name(pos)+' · '+t.focusCheck,true);
      const src=roll.photos[order[pos]].source;
      const whole=F.canvas(src.width,src.height),detail=F.canvas(620,620);
      const sliders=el('div','reframe lens-controls'),xy=[];
      const pane=el('div','lens-box',whole);
      whole.setAttribute('role','img');label(whole,t.focusBase);
      detail.setAttribute('role','img');label(detail,t.zoomed);
      const edge=Math.max(1,Math.round(Math.min(src.width,src.height)/3));
      for(const [i,title] of [t.panX,t.panY].entries()){
        const input=el('input');input.type='range';input.min=0;input.max=100;input.value=50;
        input.id='lens-'+i;input.addEventListener('input',drawLens);
        const caption=el('label','',title);caption.htmlFor=input.id;
        sliders.append(caption,input);xy.push(input);
      }
      function drawLens(){
        const [x,y]=xy.map((e,i)=>Math.round(Number(e.value)/100*((i?src.height:src.width)-edge)));
        const g=whole.getContext('2d');
        g.drawImage(src,0,0);g.fillStyle='rgba(8,35,30,.36)';g.fillRect(0,0,src.width,src.height);
        g.drawImage(src,x,y,edge,edge,x,y,edge,edge);
        const w=Math.max(2,Math.round(Math.min(src.width,src.height)/115));
        g.strokeStyle='#153f36';g.lineWidth=w*1.65;g.strokeRect(x,y,edge,edge);
        g.strokeStyle='#fffef6';g.lineWidth=w;g.strokeRect(x,y,edge,edge);
        detail.getContext('2d').drawImage(src,x,y,edge,edge,0,0,620,620);
      }
      whole.addEventListener('click',e=>{
        const r=whole.getBoundingClientRect();
        const fractions=[(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height];
        fractions.forEach((p,i)=>{
          const d=i?src.height:src.width;
          xy[i].value=Math.round(100*(p*d-edge/2)/(d-edge));
        });
        drawLens();
      });
      b.append(para(t.focusHint),el('div','lens',pane,el('div','lens-box',detail)),sliders,
        el('div','center',button(t.allCards,()=>grid(pos)),button(t.backCard,()=>inspect(pos),'btn primary')));
      drawLens();
    }
    grid();
  }
  function compareLink(){
    return button(t.compareCards,compareCards,'btn secondary full','expand');
  }
  function explanation(){
    const b=popup(t.details);
    if(!suggestions){
      b.append(para(t.choose));
      if(roll.photos.length>=2)b.append(compareLink());
      b.append(preference(),primary(t.done,finish));
      return;
    }
    b.append(para(t.advice));
    if(roll.photos.length<2)b.append(para(roll.photos.length?t.single:t.add,'note-block'));
    else if(compare.kind==='unavailable')b.append(para(t.unavailable,'note-block'));
    else for(const [i,item] of roll.photos.entries()){
      const meter=el('div','meter');const bar=el('i');bar.style.width=percent(item.score);meter.append(bar);
      const desc=[t.photo+' '+(i+1),compare.pick===i?t.pick:'',i===roll.selected?t.chosen:''].filter(Boolean).join(' · ');
      const line=row(desc,percent(item.score));
      b.append(el('div','choice-row',thumbnail(item.source,130),el('div','',line,meter)));
    }
    if(roll.photos.length>=2)b.append(compareLink());
    b.append(el('h3','',$('pickTitle').textContent),para(t.threshold),para(t.decision,'subtle'));
    if(compare.pick!==null && compare.pick!==roll.selected)b.append(primary(t.chooseAgain,()=>{
      roll.selected=compare.pick;roll.manual=true;finish();render(true);
    },'spark'));
    b.append(el('div','center',button(t.results,results),button(t.done,finish)));
  }
  function results(){
    const b=popup(t.valid),ms=lang==='ms';
    if(!E){b.append(para(t.unavailable));return}
    const metric=(n,s)=>el('div','stat',el('b','',n),s);
    b.append(para(ms?'Model menilai komposisi potret seekor haiwan. Ia tidak mengukur nilai haiwan atau peluang menerima sumbangan.':
      'One pet, a clear face, a visible eye and no marked blur. The model ranks photos for this narrow brief.'),
      el('div','metrics',
        metric(E.auc.toFixed(3),ms?'AUROC pada '+count(E.test)+' foto ujian':'AUROC across '+count(E.test)+' test photos'),
        metric(percent(E.hit),ms?'Cadangan yang memenuhi kriteria potret':'Suggestions meeting the portrait criteria')),
      para(ms?'Pada set ujian, AUROC regresi logistik ialah '+E.baseline.toFixed(3)+'. Selang 95% untuk rangkaian ialah '+E.low.toFixed(3)+'–'+E.high.toFixed(3)+'.':
        'Logistic regression scored '+E.baseline.toFixed(3)+' AUROC. The network’s 95% interval was '+E.low.toFixed(3)+'–'+E.high.toFixed(3)+'.'),
      el('h3','',ms?'Tiga foto daripada profil berbeza':'Three photos from different profiles'),
      para(ms?'Model memberi cadangan bagi '+E.suggested+' daripada '+E.total+' set. Pilihan rawak memenuhi kriteria dalam '+percent(E.random)+' pada set yang sama.':
        'PawPost suggested a photo in '+E.suggested+' of '+E.total+' triples. On those same sets, random choice would meet the brief '+percent(E.random)+' of the time.'),
      para(ms?'Daripada '+E.misses+' cadangan yang tersasar, '+E.opportunities+' set mempunyai foto lain yang memenuhi kriteria.':
        'Of the '+E.misses+' suggestions that missed the brief, '+E.opportunities+' had a qualifying alternative.'),
      el('h3','',ms?'Tiga foto daripada profil yang sama':'Three photos from the same listing'),
      para(ms?'Daripada '+count(E.profiles)+' profil berasingan, model mencadangkan foto bagi '+count(E.proposed)+'. '+percent(E.matches)+' sepadan dengan foto utama berbanding 33.3% secara rawak. Foto utama mungkin hanya foto pertama yang dimuat naik.':
        'Across '+count(E.profiles)+' separate listings, PawPost made '+count(E.proposed)+' suggestions. It matched the original cover in '+percent(E.matches)+' of those cases, versus '+percent(E.logistic_cover)+' for logistic regression and 33.3% by chance. The first upload may simply have become the cover.'),
      para(ms?'Foto berkumpulan, gelap atau kabur boleh mengelirukan model. Tiada jaminan peningkatan derma atau pengambilan haiwan.':'Group shots, dark scenes and blur can fool the model. We have no evidence that a suggested cover increases donations or adoptions.','note-block'),
      el('div','device-row',para('MobileNetV3 · '+(E.bytes/1e6).toFixed(2)+' MB','subtle'),
        E.checks&&model?button(t.testDevice,testDevice,'light-link'):span(E.id.slice(0,12))),
      E.preview?button(t.firstTest,firstTest,'btn secondary full','sliders'):null,
      E.sizes?button(t.sizes,sizes,'btn secondary full','expand'):null,
      primary(t.done,finish));
  }
  function testDevice(){
    if(!E?.checks||!model)return;
    const b=popup(t.testDevice),out=el('div'),board=el('div','proof-tiles');
    const status=para(t.checkReady,'note-block');status.setAttribute('role','status');
    board.setAttribute('aria-hidden','true');
    const run=primary(t.runTest,async()=>{
      if(run.disabled)return;
      run.disabled=true;
      const active=()=>run.isConnected&&modal.open;
      board.replaceChildren();out.replaceChildren();status.textContent=t.runningTest;
      let total=0,passed=0,hashes=0,worst=0;const times=[];
      let hasDigest=!!globalThis.crypto?.subtle;
      try{
        for(const ref of E.checks){
          await pause();if(!active())return;
          const {width:w,height:h}=ref,px=P.pattern(ref);
          const photo=F.canvas(w,h),g=photo.getContext('2d',{alpha:false});
          const frame=g.createImageData(w,h);frame.data.set(px);g.putImageData(frame,0,0);
          const tile=Math.min(w,h)<48?model.tile(px,w,h):F.sample(photo);
          if(!P.same(tile,model.tile(px,w,h)))throw new Error('Resize mismatch');
          const chip=thumbnail(photo,72);board.append(chip);
          photo.width=photo.height=1;
          if(hasDigest){
            try{
              const digest=new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',tile));
              if(!active())return;
              if(Array.from(digest,v=>v.toString(16).padStart(2,'0')).join('')===ref.sha256)hashes++;
            }catch{hasDigest=false}
          }
          const start=performance.now(),prediction=model.infer(tile);
          times.push(performance.now()-start);
          const check=P.checkScores(ref.scores,prediction.scores);
          worst=Math.max(worst,check.error);
          total+=ref.scores.length;
          if(check.pass)passed++;
          chip.classList.add(check.pass?'match':'miss');
        }
        times.sort((a,b)=>a-b);
        const median=(times[3]+times[4])/2;
        const ok=passed===8&&total===72&&(!hasDigest||hashes===8);
        status.textContent=ok?t.checkGood:t.checkBad;
        out.replaceChildren(el('div','quote',row(t.patternPass,passed+' / 8'),
          row(t.tilesEqual,hasDigest?hashes+' / 8':t.unavailableHash),
          row(t.scoresTested,String(total)),row(t.maxDiff,worst.toExponential(2)),
          row(t.medianTest,tenths.format(median)+' ms','total')),para(t.testLimit,'subtle'));
      }catch{if(active())status.textContent=t.checkBad}
      finally{if(active()){run.disabled=false;run.querySelector('span').textContent=t.repeatTest}}
    });
    b.append(para(t.deviceInfo),status,board,out,
      para(t.modelRun+' · '+E.id.slice(0,12)+' · '+Math.round(E.bytes/1000)+' kB','subtle'),
      run,el('div','center',button(t.back,results),button(t.done,finish)));
  }
  function sizes(){
    const b=popup(t.sizes),choices=el('div','values'),box=el('div','panel-test');
    box.setAttribute('aria-live','polite');box.setAttribute('aria-atomic','true');
    function band(title,amount,kind){
      const bar=el('i');bar.style.width=percent(amount);
      const track=el('div','strip '+kind,bar);
      track.setAttribute('aria-hidden','true');
      return el('div','rate',row(title,percent(amount)),track);
    }
    function show(i){
      const r=E.sizes[i];
      Array.from(choices.children).forEach((item,j)=>press(item,j===i));
      box.replaceChildren(
        el('h3','',t.sizesOffered(count(r.suggested),count(r.profiles))),
        band(t.sizesCoverage,r.coverage,'coverage'),
        el('h3','',t.sizesMatched(count(r.matches),count(r.suggested))),
        band('PawPost',r.network,'star'),band(t.byLogistic,r.logistic,'baseline'),band(t.byChance,r.uniform,'chance'),
        para(t.sizesUncertainty+' '+percent(r.low)+' '+t.upTo+' '+percent(r.high)+'.','subtle'),
        para(t.sizesAll(percent(r.preview),percent(r.uniform)),'note-block'));
    }
    E.sizes.forEach((v,i)=>choices.append(button(v.photos===5?'5+':String(v.photos),()=>show(i),'')));
    b.append(para(t.sizesIntro(count(E.sizes.reduce((a,r)=>a+r.profiles,0)))),
      el('fieldset','',el('legend','',t.sizesLabel),choices),box,
      el('details','',el('summary','',t.sizesExplain),para(t.sizesLimit)),
      el('div','center',button(t.back,results),button(t.done,finish)));
    show(0);
  }
  function firstTest(){
    const b=popup(t.firstTest),choices=el('div','values');
    const box=el('div');
    box.setAttribute('aria-live','polite');
    function show(i){
      const r=E.preview[i],signed=n=>(n>0?'+':'')+tenths.format(n);
      Array.from(choices.children).forEach((item,j)=>press(item,j===i));
      box.replaceChildren(el('div','quote',
        row(t.originalFirst,percent(r.first)),row(t.withStar,percent(r.preview)),
        row(t.better,tenths.format(r.wins_per_100)),row(t.worse,tenths.format(r.losses_per_100)),
        row(t.netChange,signed(r.gain_per_100),'total')),
        para(t.uncertainty+' '+signed(r.lower)+' '+t.upTo+' '+signed(r.upper),'subtle'),
        para(t.firstNote,'note-block'));
    }
    E.preview.forEach((v,i)=>choices.append(button(Math.round(100*v.ideal_first_share)+'%',()=>show(i),'')));
    b.append(para(t.firstIntro(E.total)),el('fieldset','',el('legend','',t.ordered),choices),box,
      preference(),el('div','center',button(t.back,results),button(t.done,finish)));
    show(0);
  }
  function how(){
    const b=popup(t.how);
    t.guide.forEach(([title,note],i)=>b.append(el('div','flow',el('span','num',String(i+1)),el('div','',el('strong','',title),para(note)))));
    b.append(el('details','',el('summary','',t.path),para(t.route)),preference(),button(t.planner,planner,'btn secondary full','receipt'));
    b.append(el('div','center',button(t.closeTitle,settlementCheck,'plain','receipt')),
      el('div','center',button(t.results,results),button(t.policy,privacy)),primary(t.done,finish));
  }
  function settlementCheck(){
    const b=popup(t.closeTitle),rm=G.ringgit;
    const choices=el('div','values close-options'),refund=el('input'),panel=el('div','close-panel');
    let activeCase='clean';
    refund.type='checkbox';
    const cases=['clean','shift','credit'];
    const status=para('','note-block');status.setAttribute('role','status');
    const amount=n=>(n>0?'+':'')+rm(n);
    function check(){
      const state=G.settlement(activeCase,refund.checked);
      Array.from(choices.children).forEach((btn,i)=>press(btn,cases[i]===activeCase));
      status.className=state.ok?'note-block':'warning';
      status.textContent=state.ok?t.balanced:(activeCase==='shift'?t.bankMismatch:t.creditMismatch);
      const summary=el('div','quote',row(t.deposited,rm(state.bank)),row(t.creditChange,amount(state.delta)),
        row(t.expectedNet,rm(state.net),'total'));
      const expanded=Array.from(panel.querySelectorAll('details')).map(d=>d.open);
      panel.replaceChildren(summary);
      state.entries.forEach((v,i)=>{
        const detail=el('details','',el('summary','',t[v.cause]+' · '+(v.ok?t.closeMatch:t.needsReview)),
          el('div','quote',row(t.gross,rm(v.gross)),row(t.refunds,rm(-v.refunds)),
            row(t.reloadCredit,rm(-v.reload)),row(t.deposited,rm(v.bank)),row(t.bankGap,amount(v.bankGap),'total'),
            row(t.openingCredit,rm(v.opening)),row(t.reloadCredit,amount(v.reload)),row(t.fees,rm(-v.fees)),
            row(t.closingCredit,rm(v.closing)),row(t.creditGap,amount(v.creditGap),'total'),
            row(t.expectedNet,rm(v.net),'total')));
        detail.open=!!expanded[i];panel.append(detail);
      });
    }
    cases.forEach((key,i)=>choices.append(button(t.closeCases[i],()=>{activeCase=key;check()},'')));
    refund.onchange=check;
    b.append(para(t.sandbox,'sandbox'),para(t.closeIntro),
      el('fieldset','',el('legend','',t.statement),choices),
      el('label','refund-option',refund,t.oneRefund),status,panel,
      para(t.closeNote,'subtle'),el('div','center',button(t.back,how),button(t.done,finish)));
    check();
  }
  function planner(){
    const b=popup(t.costs),budget={amount:2000,donors:10,minutes:30,reserve:2500};
    b.append(para(t.monthly,'sandbox'));
    const fields=[];
    function options(key,title,choices,format,host=b){
      const buttons=el('div','values');
      choices.forEach(value=>{
        const btn=button(format(value),()=>{budget[key]=value;update()},'');
        buttons.append(btn);fields.push([key,btn,value]);
      });
      host.append(el('fieldset','',el('legend','',title),buttons));
    }
    options('amount',t.perGift,G.gifts,n=>'RM'+n/100);
    options('donors',t.donors,[0,2,10,30],String);
    const refund=el('input');refund.type='checkbox';
    const panel=el('div');panel.setAttribute('aria-live','polite');
    const direct=el('input');direct.type='range';direct.min=0;direct.max=30;direct.step=1;direct.value=8;
    direct.id='direct-givers';
    const directCount=el('label');directCount.htmlFor=direct.id;
    const compared=el('div');compared.setAttribute('aria-live','polite');
    const scenario=el('details','appeal',el('summary','',t.directTitle),para(t.directAssume),
      directCount,direct,compared);
    const spend=el('details','workload',el('summary','',t.workload),para(t.workloadInfo));
    options('minutes',t.timeNeeded,[30,120,240],n=>t.timeOptions[n],spend);
    options('reserve',t.hosting,[0,2500],n=>n?'RM25':'RM0',spend);
    const costs=el('div');costs.setAttribute('aria-live','polite');spend.append(costs);
    direct.oninput=update;
    refund.onchange=update;
    function update(){
      for(const [key,btn,value] of fields)press(btn,budget[key]===value);
      refund.disabled=!budget.donors;
      if(refund.disabled)refund.checked=false;
      const m=G.budget(budget.amount,budget.donors,+refund.checked,budget.minutes,budget.reserve),rm=G.ringgit;
      panel.replaceChildren(el('div','quote',row(t.gross,rm(m.gross)),row(t.fees,rm(-m.fees)),
        row(t.refunds,rm(-m.refunds)),row(t.net,rm(m.net),'total'),
        row(t.overhead,rm(-m.support-m.reserve)),row(t.available,rm(m.remainder),'total')),
        para(t.minimum(m.minimum,(m.support+m.reserve)/100),'note-block'));
      costs.replaceChildren(el('div','quote',row(t.staff,rm(m.support)),row(t.hosting,rm(m.reserve)),
         row(t.available,rm(m.remainder),'total')));
      if(!refund.checked&&budget.donors){
        const risk=G.lossRisk(budget.donors,m.minimum);
        const shown=risk<.0005?'<0.1%':risk>.9995?'>99.9%':percent(risk);
        costs.append(para(t.variation(budget.donors,shown),'note-block'));
      }
      const diff=G.compareAppeal(budget.amount,budget.donors,+refund.checked,+direct.value,budget.minutes,budget.reserve);
      directCount.textContent=t.directCount+' · '+direct.value;
      compared.replaceChildren(el('div','quote',row(t.directNet,rm(diff.direct)),
        row(t.directCard,rm(diff.card)),row(t.directChange,(diff.difference>0?'+':'')+rm(diff.difference),'total')),
        para(t.needToBeat(diff.threshold)));
    }
    b.append(el('label','refund-option',refund,t.oneRefund),panel,spend,scenario,para(t.estimates,'subtle'),para(t.feeNote,'subtle'),
      el('div','center',button(t.back,how),button(t.done,finish)));
    update();
  }
  function privacy(){
    const b=popup(t.policy);
    b.append(el('h3','',t.privacyTitle),para(t.privacyNote),para(t.caution,'note-block'),
      el('h3','',t.credit),para(t.creditNote),para(t.uiCredit),para(t.fonts,'subtle'));
    if(globalThis.PAW_LICENSES){
      b.append(el('details','',el('summary','',t.licenses),el('pre','',globalThis.PAW_LICENSES)));
    }else{
      const names=['Fraunces','DM Sans','Caveat'];
      const d=el('details','',el('summary','',t.licenses));
      const code=el('a','','PawPost · MIT / torchvision');
      code.href='LICENSE.txt';code.target='_blank';code.rel='noopener noreferrer';d.append(para(code));
      for(const name of names){
        const a=el('a','',name);
        a.href='assets/fonts/'+name.toLowerCase().replace(' ','-')+'-LICENSE.txt';
        a.target='_blank';a.rel='noopener noreferrer';d.append(para(a));
      }
      b.append(d);
    }
    b.append(primary(t.done,finish));
  }
  function ideas(){
    const b=popup(t.ideas);
    b.append(para(t.template));
    t.messages.forEach(([name,body],i)=>{
      const action=button('',()=>{messageIndex=i;edit.value=body;finish();draw();edit.focus()},'message');
      action.append(el('strong','',name),span(body));b.append(action);
    });
  }
  function rendered(w=1680,h=1192,other={}){
    const c=F.canvas(w,h);A.draw(c,{...opts(),...other});
    c.setAttribute('role','img');label(c,greeting());return c;
  }
  async function savePNG(type='postcard'){
    try{
      const wall=type==='wallpaper';
      if(!currentPhoto() || (wall && !book.totals().paid))return;
      const c=wall?F.canvas(1080,1920):rendered();
      if(wall)A.wallpaper(c,opts());
      const blob=await new Promise(resolve=>c.toBlob(resolve,'image/png'));
      if(!blob)throw new Error();
      const url=URL.createObjectURL(blob);
      const download=el('a');download.href=url;download.download='PawPost-'+type+'.png';
      document.body.append(download);download.click();download.remove();
      setTimeout(()=>URL.revokeObjectURL(url),40000);
      showNotice(wall?t.wallSaved:t.saved);
      if(!wall&&!modal.open)preview(true);
    }catch{showNotice(t.failedSave)}
  }
  async function copyText(msg,title,success){
    try{
      await navigator.clipboard.writeText(msg);
      showNotice(success);
    }catch{
      if(!feedback)return;
      const box=el('textarea');box.readOnly=true;box.value=msg;label(box,title);
      feedback.hidden=false;feedback.replaceChildren(box);box.select();
    }
  }
  function copyGreeting(){return copyText(greeting(),t.copy,t.copied)}
  function invitation(cause){
    const b=popup(t.shareCause);
    const address=G.invitation(PUBLIC_SITE,cause);
    const note=t.invitation(t[cause]);
    b.append(para(address?t.inviteNote:t.previewOnly),para(note+(address?' '+address:''),'note-block'));
    if(address)b.append(primary(t.copyInvite,()=>copyText(note+' '+address,t.copyInvite,t.copiedInvite),'copy'));
    b.append(button(t.receiver,()=>welcome(cause,true),'btn secondary full','arrow'),el('div','center',button(t.return,finish)));
  }
  function welcome(cause,previewOnly=false){
    if(!previewOnly)current={cause,amount:2000};
    const b=popup(t.welcome);
    b.append(sandbox(),para(t.invited(t[cause])),para(t.recipientNote,'subtle'),
      primary(t.tryOwn,finish,'pen'));
    if(currentPhoto()&&!busy)b.append(button(t.seeCause,()=>{
      current={cause,amount:2000};gift();
    },'btn secondary full','heart'));
    if(previewOnly)b.append(el('div','center',button(t.again,()=>invitation(cause))));
  }
  function preview(saved=false){
    const b=popup(saved?t.saved:t.postcard,true);
    const c=rendered();c.className='dialog-preview';
    b.append(c,el('div','actions',
      button(t.saveFile,()=>savePNG(),'btn primary','download'),
      button(t.copy,copyGreeting,'btn secondary','copy')));
    if(!saved&&roll.photos.length>=2)b.append(compareLink());
    if(saved && !book.totals().paid){
      b.append(el('div','center',button(t.give,()=>gift(),'plain','heart'),button(t.done,finish)),para(t.demo,'sandbox-text'));
    }
  }
  function reframe(){
    const photo=currentPhoto();
    if(!photo)return;
    let draft={...photo.frame};
    const b=popup(t.frame);
    const c=rendered(1008,715);c.className='dialog-preview frame-preview';
    const fill=button(t.fill,()=>{draft.fit='fill';update()},'');
    const fit=button(t.fit,()=>{draft.fit='contain';update()},'');
    const controls=el('div','reframe'),inputs={};
    for(const [key,caption,min,max] of [['zoom',t.zoom,100,225],['x',t.panX,0,100],['y',t.panY,0,100]]){
      const l=el('label','',caption);l.htmlFor='slider-'+key;
      const field=el('input');field.type='range';field.id=l.htmlFor;field.min=min;field.max=max;
      field.addEventListener('input',()=>{draft[key]=Number(field.value)/100;update()});
      inputs[key]=field;controls.append(l,field);
    }
    function update(){
      for(const [key,item] of Object.entries(inputs)){
        item.value=Math.round(draft[key]*100);item.disabled=draft.fit==='contain';
      }
      press(fill,draft.fit==='fill');press(fit,draft.fit==='contain');A.draw(c,{...opts(),frame:draft});
    }
    b.append(c,el('div','switch',fill,fit),controls,el('div','actions',
      button(t.reset,()=>{draft=frame();update()},'btn secondary'),
      button(t.apply,()=>{photo.frame=draft;roll.manual=true;draw();finish()},'btn primary','check')));
    update();
  }
  function quoteBlock(q){
    return el('div','quote',row(t.gross,G.ringgit(q.amount)),row(t.fee,'−'+G.ringgit(q.fee)),row(t.net,G.ringgit(q.payout),'total'));
  }
  function displayRewards(b,complete=false){
    const c=rendered(504,358,{special:true}),wall=F.canvas(216,384);
    wall.className='lockscreen';A.wallpaper(wall,opts());wall.setAttribute('aria-hidden','true');
    b.append(el('div','gift-lead',c,wall,para(complete?t.paidNote:t.offer)));
  }
  function gift(){
    if(!currentPhoto()||busy)return;
    const b=popup(t.gift);b.append(sandbox());
    displayRewards(b);
    const causes=el('div','cards'),amounts=el('div','values');
    const choices=el('fieldset','',el('legend','',t.causes),causes);
    const funds=el('fieldset','',el('legend','',t.amount),amounts);
    const breakdown=el('div');breakdown.setAttribute('aria-live','polite');
    G.causes.forEach((key,i)=>{
      const btn=button('',()=>{current.cause=key;update()},'option');
      btn.append(icon(i?'cross':'bowl'),el('strong','',t[key]),span(i?t.clinic:t.meals));causes.append(btn);
    });
    G.gifts.forEach(value=>amounts.append(button('RM'+value/100,()=>{current.amount=value;update()},'')));
    function update(){
      Array.from(causes.children).forEach((btn,i)=>press(btn,current.cause===G.causes[i]));
      Array.from(amounts.children).forEach((btn,i)=>press(btn,current.amount===G.gifts[i]));
      breakdown.replaceChildren(quoteBlock(G.quote(current.cause,current.amount)));
    }
    function review(){
      try{
        const order=book.open(current.cause,current.amount,'action-'+(++ticket));
        updateButtons();checkout(order);
      }catch(e){showNotice(e.message==='limit'?t.limit:t.blocked)}
    }
    b.append(choices,funds,breakdown,para(t.feeNote,'subtle'),button(t.review,review,'btn coral full','arrow'),
      el('div','center',button(t.cancel,finish,'light-link')));
    update();
  }
  function move(item,action){
    const record=book.event(item.id,action,item.id+'/'+action);
    if(action==='paid')special=true;
    if(!book.totals().paid)special=false;
    updateButtons();draw();return record;
  }
  function checkout(item){
    const cancel=()=>{
      if(book.get(item.id).state==='pending')move(item,'cancelled');
    };
    const b=popup(t.check,false,cancel);
    let used=false;
    const decide=action=>{
      if(used||book.get(item.id).state!=='pending')return;
      used=true;
      const result=move(item,action);receipt(result);
    };
    const change=()=>{if(!used){used=true;cancel();gift()}};
    b.append(sandbox(),row(t.giftPath,t[item.cause]),quoteBlock(item),
      para(t.route),para(t.feeNote,'subtle'),
      button(t.confirm+' · RM'+item.amount/100,()=>decide('paid'),'btn coral full','heart'),
      el('div','center',button(t.change,change),button(t.decline,()=>decide('declined')),button(t.cancelGift,()=>decide('cancelled'))));
  }
  function receipt(item){
    const b=popup(t[item.state]);
    b.append(sandbox(),row(item.id,t[item.cause]));
    if(item.state==='paid'){
      b.append(quoteBlock(item));
      displayRewards(b,true);
      b.append(el('div','actions',button(t.save,()=>savePNG(),'btn primary','download'),
        button(t.wall,()=>savePNG('wallpaper'),'btn secondary','phone')),
        el('div','center',button(t.invite,()=>invitation(item.cause),'plain','heart')));
    }else if(item.state==='refunded'){
      b.append(el('div','quote',row(t.refunds,G.ringgit(item.amount)),row(t.fees,G.ringgit(item.fee)),row(t.netTotal,G.ringgit(-item.fee),'total')),
        para(t.logNote,'subtle'));
    }else b.append(para(t.noGift,'note-block'),primary(t.retry,()=>gift()));
    b.append(el('div','center',button(t.return,finish,'plain'),button(t.log,()=>history(),'plain','receipt')));
  }
  function refund(item){
    const b=popup(t.refundConfirm);
    b.append(sandbox(),row(item.id,t[item.cause]),quoteBlock(item),para(t.refundText),
      el('div','actions',button(t.cancel,()=>history(),'btn secondary'),
      button(t.yesRefund,()=>{if(book.get(item.id).state==='paid')receipt(move(item,'refunded'))},'btn primary')));
  }
  function history(){
    const b=popup(t.log);
    b.append(sandbox());
    const rows=book.rows(),amount=book.totals();
    if(!rows.length){
      b.append(para(t.empty));
      if(currentPhoto() && !busy)b.append(primary(t.give,()=>gift(),'heart'));
    }else{
      b.append(el('div','quote',row(t.confirmed,String(amount.paid)),row(t.gross,G.ringgit(amount.gross)),row(t.refunds,G.ringgit(amount.refunds)),
        row(t.fees,G.ringgit(amount.fees)),row(t.netTotal,G.ringgit(amount.net),'total')),para(t.logNote,'subtle'));
      for(const item of rows){
        const state=item.state==='pending'?t.pending:t[item.state+'Label'];
        const line=el('div','event',el('div','row',el('strong','',t[item.cause]),el('span','state',state)),
          row(item.id,G.ringgit(item.amount)));
        if(item.state==='paid')line.append(el('div','center',button(t.replay,()=>{
          const before=book.totals().net;
          book.event(item.id,'paid',item.id+'/paid');
          if(book.totals().net===before){
            const s=para(t.replayed,'note-block');s.setAttribute('role','status');
            line.querySelector('.note-block')?.remove();line.append(s);
          }
        }),button(t.refund,()=>refund(item),'light-link')));
        b.append(line);
      }
    }
    b.append(el('div','center',button(t.planner,planner,'plain','receipt')),primary(t.done,finish));
  }
  all('[data-i]').forEach(n=>n.append(icon(n.dataset.i)));
  all('[data-roll]').forEach(n=>n.onclick=()=>switchRoll(n.dataset.roll));
  all('[data-theme]').forEach(n=>n.onclick=()=>{theme=n.dataset.theme;updateButtons();draw()});
  $('language').onclick=()=>{lang=lang==='en'?'ms':'en';translate()};
  $('why').onclick=explanation;$('how').onclick=how;$('results').onclick=results;$('policy').onclick=privacy;
  $('ideas').onclick=ideas;$('crop').onclick=reframe;$('expand').onclick=()=>preview();
  $('download').onclick=()=>savePNG();$('jump').onclick=()=>{$('preview').scrollIntoView({block:'start'});$('preview').focus({preventScroll:true})};
  $('give').onclick=()=>gift();$('history').onclick=()=>history();
  $('wallpaper').onclick=()=>savePNG('wallpaper');
  $('stampToggle').onclick=()=>{if(book.totals().paid){special=!special;updateButtons();draw()}};
  $('clear').onclick=clearMine;$('remove').onclick=removePhoto;
  $('upload').onclick=()=>{quickPick=false;$('files').click()};
  $('quickAdd').onclick=async()=>{
    if(mine.photos.length){
      if(active!=='mine')await switchRoll('mine');
      $('picker').scrollIntoView({block:'center'});
    }else{quickPick=true;$('files').click()}
  };
  $('files').onchange=e=>{const files=Array.from(e.target.files);e.target.value='';include(files)};
  $('drop').addEventListener('dragover',e=>{e.preventDefault();$('drop').classList.add('drag')});
  $('drop').addEventListener('dragleave',e=>{if(!$('drop').contains(e.relatedTarget))$('drop').classList.remove('drag')});
  window.addEventListener('dragover',e=>{if(e.dataTransfer?.types.includes('Files'))e.preventDefault()});
  window.addEventListener('drop',e=>{
    if(!e.dataTransfer?.files?.length)return;
    e.preventDefault();$('drop').classList.remove('drag');
    if(!modal.open)include(e.dataTransfer.files);
  });
  for(const field of [$('petName'),$('toName'),edit]){
    field.addEventListener('input',()=>{
      if(field===edit)messageIndex=null;
      scheduleDraw();
    });
  }
  translate();
  switchRoll('milo').then(()=>{
    const cause=G.causeFromFragment(location.hash);
    if(cause&&!modal.open)welcome(cause);
    else if(location.hash==='#compare'&&!modal.open)compareCards();
    else if(location.hash==='#check'&&!modal.open)testDevice();
    else if(location.hash==='#budget'&&!modal.open)planner();
    else if(location.hash==='#settlement'&&!modal.open)settlementCheck();
    else if(location.hash==='#sizes'&&!modal.open&&E?.sizes)sizes();
  });
  if(document.fonts){
    Promise.allSettled(['650 78px Fraunces','600 72px Caveat','750 20px DM'].map(v=>document.fonts.load(v))).then(draw);
  }
})();
