{
const tick=()=>{try{const t=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Dhaka',hour:'2-digit',minute:'2-digit'}).format(new Date());document.querySelectorAll('.clk').forEach(c=>c.textContent=t)}catch(e){}};tick();setInterval(tick,15000);


/* footer name fits the full width */
const word=document.getElementById('word');
if(word){const sp=word.querySelector('span');const fit=()=>{word.style.fontSize='100px';const r=word.clientWidth/sp.getBoundingClientRect().width;word.style.fontSize=(100*r*0.995)+'px'};fit();addEventListener('resize',fit);document.fonts&&document.fonts.ready.then(fit)}
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const G=!!window.gsap&&!reduce;
const curtain=document.querySelector('.curtain');
const ov=document.getElementById('ov'),mb=document.getElementById('mb');let open=false,lenis=null;

function setMenu(o){open=o;mb.setAttribute('aria-expanded',o);document.querySelectorAll('.mbt').forEach(s=>s.textContent=o?'Close':'Menu');
 if(!G){ov.style.visibility=o?'visible':'hidden';ov.style.clipPath=o?'inset(0)':'inset(0 0 100% 0)';return}
 if(o){gsap.set(ov,{visibility:'visible'});gsap.to(ov,{clipPath:'inset(0 0 0% 0)',duration:.9,ease:'expo.inOut'});gsap.fromTo('.ov li a',{yPercent:100},{yPercent:0,duration:1,stagger:.06,ease:'expo.out',delay:.35});lenis&&lenis.stop()}
 else{gsap.to(ov,{clipPath:'inset(0 0 100% 0)',duration:.7,ease:'expo.inOut',onComplete:()=>gsap.set(ov,{visibility:'hidden'})});lenis&&lenis.start()}}
mb&&mb.addEventListener('click',()=>setMenu(!open));
addEventListener('keydown',e=>{if(e.key==='Escape'&&open)setMenu(false)});

/* page links: curtain transition */
const isPage=a=>{const h=a.getAttribute('href')||'';return /^[a-z-]+\.html(#.*)?$/.test(h)&&!a.target};
document.querySelectorAll('a').forEach(a=>{if(!isPage(a))return;a.addEventListener('click',e=>{if(e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();const go=()=>location.href=a.getAttribute('href');
 if(!G||!curtain){go();return}
 curtain.style.pointerEvents='auto';gsap.fromTo(curtain,{yPercent:100},{yPercent:0,duration:.75,ease:'expo.inOut',onComplete:go});})});
addEventListener('pageshow',e=>{if(e.persisted&&curtain&&G)gsap.set(curtain,{yPercent:-100})});

if(!G){curtain&&curtain.remove();}
else{
 gsap.registerPlugin(ScrollTrigger,SplitText);
 lenis=new Lenis({lerp:.09});window._lenis=lenis;
 lenis.on('scroll',ScrollTrigger.update);gsap.ticker.add(t=>lenis.raf(t*1000));gsap.ticker.lagSmoothing(0);
 document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',e=>{const t=document.querySelector(a.getAttribute('href'));if(!t)return;e.preventDefault();if(open)setMenu(false);setTimeout(()=>lenis.scrollTo(t,{duration:1.5}),open?500:0)}));
 const hd=document.getElementById('hd');let ly=0;lenis.on('scroll',({scroll})=>{hd.classList.toggle('hide',scroll>ly&&scroll>200&&!open);ly=scroll});

 /* entrance */
 const tl=gsap.timeline({defaults:{ease:'expo.out'}});
 if(curtain)tl.to(curtain,{yPercent:-100,duration:.9,ease:'expo.inOut',onComplete:()=>curtain.style.pointerEvents='none'});
 const h1=document.querySelector('h1');
 if(h1){const lines=h1.querySelectorAll('.ln');const s=SplitText.create(lines.length?lines:h1,{type:'words',mask:'words'});tl.from(s.words,{yPercent:110,duration:1.3,stagger:.06},curtain?'-=.45':0)}
 tl.from('header .wrap>*',{opacity:0,y:-10,duration:1,stagger:.08},'<')
   .from('.hin',{opacity:0,y:18,duration:1.1,stagger:.08},'<.25');
 const hm=document.getElementById('hm');
 if(hm){tl.from(hm,{clipPath:'inset(18% 6% 0% 6% round 22px)',duration:1.6,ease:'expo.inOut'},'<').from('#hm img',{scale:1.25,duration:2},'<.15');
  gsap.to('#hm img',{yPercent:10,ease:'none',scrollTrigger:{trigger:hm,start:'top top+=120',end:'bottom top',scrub:true}})}

 /* scrub statements */
 document.querySelectorAll('.scrub').forEach(el=>{const s=SplitText.create(el,{type:'words'});gsap.fromTo(s.words,{opacity:.14},{opacity:1,stagger:.06,ease:'none',scrollTrigger:{trigger:el,start:'top 80%',end:'bottom 55%',scrub:true}})});
 /* headings */
 document.querySelectorAll('.sp').forEach(h=>{const s=SplitText.create(h,{type:'words',mask:'words'});gsap.from(s.words,{yPercent:110,duration:1.2,stagger:.06,ease:'expo.out',scrollTrigger:{trigger:h,start:'top 88%'}})});
 gsap.utils.toArray('.rv').forEach(el=>gsap.from(el,{y:28,opacity:0,duration:1.2,ease:'expo.out',scrollTrigger:{trigger:el,start:'top 92%'}}));
 gsap.utils.toArray('.card .cm img').forEach(im=>gsap.fromTo(im,{yPercent:-6},{yPercent:6,ease:'none',scrollTrigger:{trigger:im.parentNode,start:'top bottom',end:'bottom top',scrub:true}}));

 document.querySelectorAll('video').forEach(vid=>{
  if(vid.muted)ScrollTrigger.create({trigger:vid,start:'top 75%',end:'bottom 25%',onToggle:s=>s.isActive?vid.play().catch(()=>{}):vid.pause()});
  else ScrollTrigger.create({trigger:vid,start:'top bottom',end:'bottom top',onLeave:()=>vid.pause(),onLeaveBack:()=>vid.pause()});
  gsap.from(vid,{scale:.9,ease:'none',scrollTrigger:{trigger:vid,start:'top bottom',end:'center center',scrub:true}})})

 
 

 addEventListener('load',()=>ScrollTrigger.refresh());document.fonts&&document.fonts.ready.then(()=>ScrollTrigger.refresh());
}
}
