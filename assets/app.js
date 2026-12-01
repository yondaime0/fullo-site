(function(){
var L=document.documentElement.lang||'en';
function n(v,d){return v.toLocaleString(L,{maximumFractionDigits:d||0})}
function $(s,r){return (r||document).querySelector(s)}
function set(s,v){var e=$(s);if(e)e.textContent=v}
var RM=window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches;
function tw(s,to,d){
  var e=$(s);if(!e)return;var from=e._v==null?to:e._v;e._v=to;cancelAnimationFrame(e._r);
  if(RM||from===to){e.textContent=n(to,d);return}
  var t0=performance.now();
  (function step(t){var k=Math.min(1,(t-t0)/380),x=1-Math.pow(1-k,3);e.textContent=n(from+(to-from)*x,d);if(k<1)e._r=requestAnimationFrame(step)})(t0);
}
var c=$('#calc');
if(c){
  var st={sex:'f',act:1.375,goal:'lose'};
  var upd=function(){
    var a=+$('#age').value||0,h=+$('#height').value||0,w=+$('#weight').value||0;
    var bmr=Math.round(10*w+6.25*h-5*a+(st.sex==='m'?5:-161)),tdee=Math.round(bmr*st.act);
    var k=tdee;
    if(st.goal==='lose')k=Math.max(st.sex==='m'?1500:1200,Math.round(tdee*.82));
    if(st.goal==='gain')k=Math.round(tdee*1.1);
    k=Math.round(k/10)*10;
    var p=Math.round(w*(st.goal==='lose'?1.8:1.6)),f=Math.round(k*.28/9),cb=Math.max(0,Math.round((k-p*4-f*9)/4));
    tw('#r-kcal',k);tw('#r-p',p);tw('#r-f',f);tw('#r-c',cb);tw('#r-bmr',bmr);tw('#r-tdee',tdee);
    set('#r-note',c.getAttribute('data-n-'+st.goal));
    $('#b-p').style.flex=Math.max(1,p*4);$('#b-f').style.flex=Math.max(1,f*9);$('#b-c').style.flex=Math.max(1,cb*4);
  };
  c.addEventListener('click',function(e){
    var b=e.target.closest('.opt');if(!b)return;
    var k=b.getAttribute('data-k');st[k]=k==='act'?+b.getAttribute('data-v'):b.getAttribute('data-v');
    [].forEach.call(c.querySelectorAll('.opt[data-k='+k+']'),function(x){x.setAttribute('aria-pressed',x===b)});
    upd();
  });
  c.addEventListener('input',upd);upd();
}
var fd=$('#food');
if(fd){
  var d=fd.dataset,g=$('#grams');
  var up=function(){
    var q=Math.max(0,+g.value||0),k=q/100,p=d.p*k,f=d.f*k,cb=d.c*k,t=p*4+f*9+cb*4||1;
    set('#p-g',n(q,1));tw('#p-kcal',Math.round(d.kcal*k));tw('#p-p',p,1);tw('#p-f',f,1);tw('#p-c',cb,1);
    $('#w-p').style.width=Math.round(p*4/t*100)+'%';$('#w-f').style.width=Math.round(f*9/t*100)+'%';$('#w-c').style.width=Math.round(cb*4/t*100)+'%';
    [].forEach.call(fd.querySelectorAll('.opt'),function(x){x.setAttribute('aria-pressed',+x.getAttribute('data-g')===q)});
  };
  fd.addEventListener('click',function(e){var b=e.target.closest('.opt');if(b){g.value=b.getAttribute('data-g');up()}});
  g.addEventListener('input',up);up();
}
if(!RM&&'IntersectionObserver' in window){
  var io=new IntersectionObserver(function(es){es.forEach(function(x){
    if(!x.isIntersecting)return;var el=x.target;io.unobserve(el);el.classList.add('in');
    setTimeout(function(){el.classList.remove('rv','in');el.style.removeProperty('--d')},2200);
  })},{rootMargin:'0px 0px -40px 0px'});
  var vh=window.innerHeight;
  [].forEach.call(document.querySelectorAll('.teaser,.head,.card,.shots>div,.steps li,.between,.tw,.faq details,.final,.prose,.sim a,.pills'),function(el){
    if(el.getBoundingClientRect().top<vh)return;
    var i=[].indexOf.call(el.parentNode.children,el);
    el.style.setProperty('--d',Math.min(i,5)*70+'ms');el.classList.add('rv');io.observe(el);
  });
}
})();
