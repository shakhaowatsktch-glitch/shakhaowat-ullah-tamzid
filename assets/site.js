{
const tick=()=>{try{const t=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Dhaka',hour:'2-digit',minute:'2-digit'}).format(new Date());document.querySelectorAll('.clk').forEach(c=>c.textContent=t)}catch(e){}};tick();setInterval(tick,15000);


/* footer name fits the full width */
const word=document.getElementById('word');
if(word){const sp=word.querySelector('span');const fit=()=>{word.style.fontSize='100px';const r=word.clientWidth/sp.getBoundingClientRect().width;word.style.fontSize=(100*r*0.995)+'px'};fit();addEventListener('resize',fit);document.fonts&&document.fonts.ready.then(fit)}
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const G=!!window.gsap&&!reduce;
const curtain=document.querySelector('.curtain');
const ov=document.getElementById('ov'),mb=document.getElementById('mb');let open=false;

function setMenu(o){open=o;document.getElementById('hd').classList.toggle('mo',o);mb.setAttribute('aria-expanded',o);document.querySelectorAll('.mbt').forEach(s=>s.textContent=o?'Close':'Menu');
 if(!G){ov.style.visibility=o?'visible':'hidden';ov.style.clipPath=o?'inset(0)':'inset(0 0 100% 0)';return}
 if(o){gsap.set(ov,{visibility:'visible'});gsap.to(ov,{clipPath:'inset(0 0 0% 0)',duration:.9,ease:'expo.inOut'});gsap.fromTo('.ov li a',{yPercent:100},{yPercent:0,duration:1,stagger:.06,ease:'expo.out',delay:.35})}
 else{gsap.to(ov,{clipPath:'inset(0 0 100% 0)',duration:.7,ease:'expo.inOut',onComplete:()=>gsap.set(ov,{visibility:'hidden'})})}}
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
 const hd=document.getElementById('hd');let ly=scrollY,tk=false;
 addEventListener('scroll',()=>{if(tk)return;tk=true;requestAnimationFrame(()=>{const y=scrollY;hd.classList.toggle('hide',y>ly&&y>200&&!open);hd.classList.toggle('sc',y>8);ly=y;tk=false})},{passive:true});

 /* entrance */
 const tl=gsap.timeline({defaults:{ease:'expo.out'}});
 if(curtain)tl.to(curtain,{yPercent:-100,duration:.8,ease:'expo.inOut',onComplete:()=>curtain.style.pointerEvents='none'});
 const h1=document.querySelector('h1');
 if(h1){const lines=h1.querySelectorAll('.ln');const s=SplitText.create(lines.length?lines:h1,{type:'words',mask:'words'});tl.from(s.words,{yPercent:110,duration:1.2,stagger:.05},curtain?'-=.4':0)}
 tl.from('.hin',{opacity:0,y:16,duration:1,stagger:.08},'<.25');
 const hm=document.getElementById('hm');
 if(hm)tl.from(hm,{clipPath:'inset(12% 4% 0% 4% round 22px)',duration:1.3,ease:'expo.inOut'},'<');

 /* scroll reveals: one-shot, no scrubbing except the short statement */
 document.querySelectorAll('.scrub').forEach(el=>{const s=SplitText.create(el,{type:'words'});gsap.fromTo(s.words,{opacity:.14},{opacity:1,stagger:.06,ease:'none',scrollTrigger:{trigger:el,start:'top 80%',end:'bottom 55%',scrub:.5}})});
 document.querySelectorAll('.sp').forEach(h=>{const s=SplitText.create(h,{type:'words',mask:'words'});gsap.from(s.words,{yPercent:110,duration:1.1,stagger:.05,ease:'expo.out',scrollTrigger:{trigger:h,start:'top 88%',once:true}})});
 gsap.utils.toArray('.rv').forEach(el=>gsap.from(el,{y:24,opacity:0,duration:1,ease:'expo.out',scrollTrigger:{trigger:el,start:'top 92%',once:true}}));
 document.querySelectorAll('video').forEach(vid=>{
  if(vid.muted)ScrollTrigger.create({trigger:vid,start:'top 75%',end:'bottom 25%',onToggle:s=>s.isActive?vid.play().catch(()=>{}):vid.pause()});
  else ScrollTrigger.create({trigger:vid,start:'top bottom',end:'bottom top',onLeave:()=>vid.pause(),onLeaveBack:()=>vid.pause()})});

 addEventListener('load',()=>ScrollTrigger.refresh());document.fonts&&document.fonts.ready.then(()=>ScrollTrigger.refresh());
}
}
