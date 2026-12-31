/* One canvas renderer for the preview and the actual files. */
(function(root){
  'use strict';
  const themes={
    fern:{ink:'#144c3f',accent:'#d64328',paper:'#fffdf1',mat:'#cae3c9',stamp:'#9ad3bc',petal:'#dc4323',wall:'#eab84d'},
    tomato:{ink:'#ab351f',accent:'#145446',paper:'#fff3df',mat:'#f3c097',stamp:'#f8ba65',petal:'#d73b24',wall:'#ee9260'},
    blue:{ink:'#214e8e',accent:'#ca4128',paper:'#f6f7fa',mat:'#b9dbe8',stamp:'#b6d6ee',petal:'#bd3c62',wall:'#8bc3d9'},
    plum:{ink:'#6d3158',accent:'#bc394f',paper:'#fff6f1',mat:'#e6bbcb',stamp:'#e8bdd4',petal:'#ac3150',wall:'#d49fb6'}
  };
  const path=(c,p,color,stroke)=>{
    const shape=new Path2D(p);
    if(stroke){c.strokeStyle=color;c.lineWidth=stroke;c.stroke(shape)}
    else {c.fillStyle=color;c.fill(shape)}
  };
  const dot=(c,x,y,r,color)=>{
    c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fillStyle=color;c.fill();
  };
  function local(c,x,y,scale,rotate,fn){
    c.save();c.translate(x,y);c.rotate(rotate);c.scale(scale,scale);fn();c.restore();
  }
  function heart(c,x,y,size,color,angle=-.12) {
    local(c,x,y,size/100,angle,()=>{
      path(c,'M -2 -17 C -3 -46 -45 -49 -47 -20 Q -52 6 3 48 C 17 34 48 9 47 -19 C 45 -47 14 -50 -2 -17 Z',color);
    });
  }
  function sparkle(c,x,y,r,color) {
    local(c,x,y,r/30,0,()=>path(c,'M0 -30Q2 -3 24 0Q2 3 0 30Q-3 3 -24 0Q-3 -3 0 -30Z',color));
  }
  function paw(c,x,y,r,col,angle=0) {
    local(c,x,y,r/50,angle,()=>{
      path(c,'M-27 4C-15 -18 13 -19 25 2C47 26 37 44 14 38 Q0 32 -14 38 C-38 45 -47 25 -27 4Z',col);
      for(const [a,b,t] of [[-39,-11,-.44],[-15,-31,-.12],[15,-31,.12],[39,-11,.44]]){
        c.beginPath();c.ellipse(a,b,10.7,15.2,t,0,Math.PI*2);c.fill();
      }
    });
  }
  function text(c,s,x,y,color,font,align='left',width=1600){
    c.fillStyle=color;c.font=font;c.textAlign=align;c.textBaseline='alphabetic';c.fillText(s,x,y,width);
  }
  function stamp(c,x,y,scale,p,special){
    local(c,x,y,scale,.076,()=>{
      const frame=special?'#e1ab35':p.ink;
      c.fillStyle=frame;c.fillRect(-116,-137,232,274);
      for(let i=-100;i<=100;i+=20) for(const j of [-137,137])dot(c,i,j,6.6,p.paper);
      for(let i=-120;i<=120;i+=20) for(const j of [-116,116])dot(c,j,i,6.6,p.paper);
      c.fillStyle=special?'#123e3d':p.stamp;c.fillRect(-101,-121,202,242);
      c.lineWidth=3;c.strokeStyle=special?'#f9d263':p.paper;c.strokeRect(-95,-115,190,230);
      if(special){
        const gold='#ffd969';
        dot(c,0,-12,71,'#2c6653');
        c.strokeStyle=gold;c.lineWidth=3;c.stroke();
        paw(c,0,-19,44,gold,-.10);
        heart(c,0,-4,20,'#b53522');
        for(const [u,v] of [[-74,-77],[74,47],[64,-79],[-66,45]])sparkle(c,u,v,13,gold);
        text(c,'F R I E N D',0,98,gold,'800 24px DM','center',165);
      }else{
        path(c,'M-69 82C-73 16 -45 -23 27 5Q-10 73 -69 82 M-5 11Q29 -17 83 -7Q78 64 -5 11Z','#1d7257');
        path(c,'M-65 77Q-43 29 -15 12M29 9L75 0','#a4d893',2.6);
        local(c,-12,-29,1,-.28,()=>{
          for(let petal=0;petal<5;petal++){
            c.rotate(2*Math.PI/5);
            path(c,'M0 4 C-38 -2 -52 -41 -36 -52 Q-28 -72 -17 -66 Q-2 -81 8 -67 Q35 -78 32 -58 Q55 -41 34 -15 Q19 -4 0 4Z',petal%2===0?p.petal:'#f05732');
            path(c,'M0 4 Q-12 -14 -26 -36 M-1 0Q10 -14 19 -29M2 0L-2 -40','#9e2924',2.4);
          }
          dot(c,0,0,15,'#812825');
          path(c,'M0 0Q17 35 48 44','#ffd761',6);
          for(const [a,b] of [[46,37],[38,44],[51,50],[30,40],[40,31],[56,41]])dot(c,a,b,4,'#ffe870');
        });
        text(c,'M A L A Y S I A',0,102,p.ink,'850 20px DM','center',164);
      }
    });
  }
  function postmark(c,x,y,p){
    local(c,x,y,1,-.11,()=>{
      c.globalAlpha=.72;c.strokeStyle=p.ink;
      for(let j=0;j<4;j++)local(c,0,-40+j*26,1,0,()=>path(c,'M81 0Q124 -22 162 0T245 0',p.ink,5));
      for(const r of [90,78]){c.beginPath();c.arc(0,0,r,0,Math.PI*2);c.lineWidth=r===90?5:3;c.stroke()}
      paw(c,0,-23,34,p.ink);
      text(c,'PAWPOST',0,31,p.ink,'850 24px DM','center',124);
      text(c,'•   M Y   •',0,56,p.ink,'800 16px DM','center',88);
    });
  }
  function photo(c,photo,x,y,w,h,frame,p){
    c.save();
    c.beginPath();c.rect(x,y,w,h);c.clip();c.fillStyle=p.mat;c.fillRect(x,y,w,h);
    if(photo){
      const fw=photo.width,fh=photo.height;
      const fit=frame.fit==='contain';
      const scale=(fit?Math.min(w/fw,h/fh):Math.max(w/fw,h/fh))*(fit?1:frame.zoom);
      const dw=fw*scale, dh=fh*scale;
      const left=x+(w-dw)*(fit?.5:frame.x);
      const top=y+(h-dh)*(fit?.5:frame.y);
      c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
      c.drawImage(photo,left,top,dw,dh);
    }else{
      paw(c,x+w/2,y+h/2,w/6,p.ink,-.22);
    }
    c.restore();
  }
  const clean=s=>String(s||'').replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g,' ').replace(/\s+/gu,' ').trim();
  const segments=typeof Intl.Segmenter==='function'?new Intl.Segmenter(undefined,{granularity:'grapheme'}):null;
  const chars=s=>segments?Array.from(segments.segment(s),q=>q.segment):Array.from(s);
  function lines(c,words,width){
    const out=[];
    let line='';
    for(const word of words){
      const both=line?line+' '+word:word;
      if(c.measureText(both).width<=width){line=both;continue}
      if(line)out.push(line);
      line='';
      for(const glyph of chars(word)) {
        if(line && c.measureText(line+glyph).width>width){out.push(line);line=''}
        line+=glyph;
      }
    }
    if(line)out.push(line);
    return out;
  }
  function fitText(c,value,style,maxWidth,maxHeight,maxSize,minSize=19){
    const words=clean(value).split(' ');
    let size=maxSize,rows=[],step;
    do{
      c.font=style(size);
      rows=lines(c,words,maxWidth);
      step=Math.round(1.19*size);
      if(rows.length*step<=maxHeight || size<=minSize)break;
      size-=1;
    }while(size>0);
    return {rows,step:Math.min(step,maxHeight/Math.max(1,rows.length)),font:style(size),size};
  }
  function fitted(c,s,x,y,w,h,style,max,ink){
    const layout=fitText(c,s,style,w,h,max);
    const top=y+(h-layout.rows.length*layout.step)*.5;
    layout.rows.forEach((v,i)=>text(c,v,x,top+(i+.76)*layout.step,ink,layout.font,'left',w));
    return layout;
  }
  function draw(canvas,options){
    const c=canvas.getContext('2d',{alpha:false});
    const p=themes[options.theme]||themes.fern;
    c.save();c.setTransform(canvas.width/1680,0,0,canvas.height/1192,0,0);
    c.fillStyle=p.paper;c.fillRect(0,0,1680,1192);
    c.lineJoin='round';c.lineCap='round';
    for(let i=-1;i<22;i++) for(const y of [0,1164]){
      const x=82*i;
      c.fillStyle=i%2?p.ink:p.accent;
      c.beginPath();c.moveTo(x,y);c.lineTo(x+45,y);c.lineTo(x+19,y+28);c.lineTo(x-26,y+28);c.fill();
    }
    photo(c,options.source,52,80,817,1032,options.frame,p);
    c.save();c.strokeStyle=p.ink;c.globalAlpha=.32;c.lineWidth=3;c.setLineDash([6,14]);
    c.beginPath();c.moveTo(913,84);c.lineTo(913,1109);c.stroke();c.restore();
    stamp(c,1501,210,1,p,options.special);
    postmark(c,1195,232,p);
    const bm=options.lang==='ms', who=clean(options.toName), pet=clean(options.petName);
    const salutation=who?(bm?'Buat ':'Dear ')+who+',':bm?'Hai sahabat,':'Hello, friend!';
    const header=fitted(c,salutation,973,362,635,139,n=>'650 '+n+'px Fraunces, Georgia, serif',78,p.ink);
    const note=fitText(c,options.message,n=>'600 '+n+'px Caveat, cursive',634,380,72);
    const gap=Math.min(107,380/Math.max(1,note.rows.length),note.step+10);
    const count=Math.max(3,note.rows.length);
    for(let i=0;i<count && (i+1)*gap<400;i++){
      c.globalAlpha=.23;
      path(c,'M975 '+(509+gap*(i+1))+'h635',p.ink,2.4);
      c.globalAlpha=1;
    }
    note.rows.forEach((s,i)=>text(c,s,977,497+gap*(i+1),p.ink,note.font,'left',631));
    const sign=(bm?'Salam, ':'Love, ')+(pet|| (bm?'si comel':'a friend'));
    heart(c,1013,1014,74,p.accent,-.16);
    const signature=fitted(c,sign,1078,934,518,150,n=>'600 '+n+'px Caveat, cursive',83,p.ink);
    c.restore();
    return {lines:note.rows.length,size:note.size,headingSize:header.size,signSize:signature.size};
  }
  function wallpaper(canvas,options){
    const c=canvas.getContext('2d',{alpha:false});
    const p=themes[options.theme]||themes.fern;
    c.save();c.setTransform(canvas.width/1080,0,0,canvas.height/1920,0,0);
    c.fillStyle=p.wall;c.fillRect(0,0,1080,1920);
    for(let y=40;y<1920;y+=152)for(let x=28;x<1080;x+=154){
      c.globalAlpha=.105;paw(c,x+(y%304===40?0:80),y,29,p.ink,-.25);c.globalAlpha=1;
    }
    local(c,541,986,1,-.05,()=>{
      c.shadowColor='#172b282f';c.shadowBlur=41;c.shadowOffsetY=25;
      c.fillStyle=p.paper;c.fillRect(-450,-599,900,1198);
      c.shadowColor='transparent';
      photo(c,options.source,-412,-561,824,950,options.frame,p);
      text(c,clean(options.petName)||'PawPost',10,522,p.ink,'700 115px Fraunces, Georgia, serif','center',660);
      heart(c,383,491,60,p.accent);
    });
    stamp(c,892,424,.95,p,true);
    for(const [a,b] of [[75,382],[192,305],[134,1630],[901,1650],[987,1584]])sparkle(c,a,b,41,p.paper);
    c.restore();
  }
  root.PawArt=Object.freeze({draw,wallpaper,clean,themes,chars});
})(globalThis);
