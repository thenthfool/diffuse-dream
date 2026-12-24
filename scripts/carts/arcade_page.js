const D=/*DATA*/null;
const PAL=["#0b0b12","#f4f1e8","#e0464a","#f2a93b","#f4e04d","#4fb06d","#3f7fd9","#b06ad9"].map(h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)));
const $=i=>document.getElementById(i),paint=(cv,fb)=>{const c=cv.getContext("2d"),m=c.createImageData(64,64);for(let i=0;i<4096;i++){const p=PAL[fb[i]&7];m.data[i*4]=p[0];m.data[i*4+1]=p[1];m.data[i*4+2]=p[2];m.data[i*4+3]=255}c.putImageData(m,0,0)};
// Dreamed code runs only inside these two frames: sandboxed, no network, no access to this page. They get button presses
// and thirty ticks a second, and send back pictures and scores.
function room(onmsg){const f=document.createElement("iframe");f.setAttribute("sandbox","allow-scripts");f.setAttribute("aria-hidden","true");f.tabIndex=-1;f.title="game engine";f.style.cssText="position:absolute;left:0;top:0;width:1px;height:1px;border:0;opacity:0;pointer-events:none";
f.srcdoc='<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\' \'unsafe-eval\'"><script>'+D.engine.replace(/<\/(script)/gi,"<\\/$1")+'<\/script>';document.body.append(f);
addEventListener("message",e=>{if(e.source===f.contentWindow&&e.data)onmsg(e.data)});return m=>f.contentWindow&&f.contentWindow.postMessage(m,"*")}
const hash=()=>decodeURIComponent(location.hash.slice(1)),FROM=()=>D.games.find(g=>g.id===hash()||g.cart===hash());
let G=FROM()||D.games[0],mode="ready",took=0,rewinds=0,now=0,bar=null,val={},turned=false,asked=0,waiting=0,learning=false,curve=[],pupil=null;
const stage=room(m=>{
 if(m.up){pick(G,true);if(hash()&&!FROM())other(hash());return}if(m.asked)return m.asked===asked&&answer(m);if(m.id!==G.id)return;if(m.gen)return lesson(m);if(m.taught)return taught(m.taught,m.learns);
 if(m.err){learning=false;set("over");say("this one broke");$("out").textContent="It stopped with: "+m.err;return}
 if(m.took!==undefined){took=m.took;return}
 paint($("cv"),m.fb);now=m.f;$("time").style.width=100*m.f/D.frames+"%";$("back").disabled=!(mode==="you"&&m.f>10);
 if(mode==="you")mine(m);if(m.over)finish(m)});
const shelf=room(m=>{if(m.up)return shelf({demos:D.games.map(g=>({id:g.id,src:g.src,seed:g.seed,tape:g.tape})),still:calm});if(m.fb){const c=document.querySelector('[data-g="'+m.id+'"] canvas');if(c)paint(c,m.fb)}});
const calm=matchMedia("(prefers-reduced-motion:reduce)").matches,seen={stage:true,shelf:true};
if("IntersectionObserver"in window)for(const[k,q]of[["stage","#stage"],["shelf",".shelf"]]){const on=new Set(),o=new IntersectionObserver(z=>{for(const e of z)on[e.isIntersecting?"add":"delete"](e.target);seen[k]=on.size>0});document.querySelectorAll(q).forEach(e=>o.observe(e))}
let last=0;(function loop(ts){requestAnimationFrame(loop);if(ts-last<32)return;last=ts;if(seen.stage&&(mode==="you"||mode==="watch"||mode==="agent"||waiting||learning))stage({tick:1});if(seen.shelf)shelf({tick:1})})(0);
const worth=r=>Math.round(10*(r.points-5*r.lost))/10,lives=n=>n===0?"no lives lost":n===1?"one life lost":n+" lives lost",pts=n=>n+(n===1?" point":" points");
function row(k,r){$(k+"p").textContent=r?r.points:"–";$(k+"l").textContent=r?r.lost:"–";$(k+"t").textContent=r?worth(r):"–"}
const mine=m=>row("y",m);
function say(t){$("say").innerHTML=t?"<span></span>":"";if(t)$("say").firstChild.textContent=t}
function set(m){mode=m;$("mode").textContent={ready:"",you:"you are playing",watch:"the good player",agent:learning?"the agent, learning":"the agent",over:"time's up"}[m];$("go").textContent=m==="ready"?"Play":"Play again";$("watch").classList.toggle("on",m==="watch");if($("teach"))$("teach").classList.toggle("on",m==="agent");if(m!=="you")$("back").disabled=true}
function pick(g,first){G=g;document.querySelectorAll("[data-g]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.g===g.id));document.querySelectorAll("[data-a]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.a===g.cart));$("name").textContent=g.name;$("about").textContent=g.about;$("keys").textContent=g.keys;$("made").textContent=g.made;if($("rule")){$("rule").hidden=!g.rule;$("said").textContent=g.rule?"“"+g.rule+"”":"";$("wrote").textContent=g.wrote||"";$("does").textContent=g.does||""}if(g.diff)$("src").innerHTML=g.diff;else $("src").textContent=g.src;
 forget();knobs();goal(g);$("legend").textContent=g.diff?"Marked words are the ones the model wrote in its last step.":"";row("y",null);$("out").textContent="";took=rewinds=0;$("time").style.width=0;set("ready");say("press a button to play");waiting=0;stage({load:g.id,src:g.src,seed:g.seed,tape:g.tape});
 if(!first){if(hash()!==g.id&&hash()!==g.cart)history.replaceState(null,"","#"+g.id);if($("stage").getBoundingClientRect().top<0)$("stage").scrollIntoView({behavior:calm?"auto":"smooth"})}}
function start(){took=rewinds=0;turned=false;set("you");say("");$("out").textContent="";row("y",{points:0,lost:0});stage({play:1})}
// The agent: a small network that learns this world by trial and error, inside the frame, while you look on.
function forget(){learning=false;curve=[];pupil=null;if(!$("teach"))return;$("teach").textContent="Train an agent";$("school").hidden=$("agent").hidden=true}
function agent(){took=rewinds=0;turned=false;if(!curve.length&&!pupil){learning=true;$("school").hidden=false;$("lesson").removeAttribute("aria-live");$("lesson").textContent="It starts out pressing buttons at random…";draw()}set("agent");say(learning?"":"press a button to take over");$("out").textContent="";row("y",null);stage({agent:1})}
function lesson(m){curve.push(m.avg);draw();$("lesson").textContent="Generation "+m.gen+" of "+m.gens+". Its tries average "+pts(Math.round(10*m.avg)/10)+", lives lost included."}
function taught(r,ok){learning=false;pupil=r;$("lesson").setAttribute("aria-live","polite");$("agent").hidden=false;row("a",r);$("teach").textContent="Watch the agent";set(mode);$("lesson").textContent=(!ok?"It didn’t find out how this works. ":worth(r)>worth(bar.good)?"It learned this, and beats the good player. ":"It learned this. ")+"That was 3,840 games: 21 hours of practice."+(ok&&(G.knobs||[]).length?" Now turn a knob and see whether it copes.":"")}
function draw(){const g=worth(bar.good),b=worth(bar.rival),lo=Math.min(g,b,...curve,0),hi=Math.max(g,b,...curve,1),y=v=>(56-48*(v-lo)/(hi-lo)).toFixed(1),x=i=>(i*300/39).toFixed(1);
 const mark=(v,t)=>`<line x1="0" x2="300" y1="${y(v)}" y2="${y(v)}" class="ref"/><text x="306" y="${(+y(v)+4).toFixed(1)}">${t}</text>`,near=Math.abs(y(g)-y(b))<13;
 $("curve").innerHTML=mark(g,near?"the others":"good player")+(near?"":mark(b,"best blind"))+(curve.length>1?`<polyline points="${curve.map((v,i)=>x(i)+","+y(v)).join(" ")}"/>`:"");$("curve").setAttribute("aria-label","The agent's average score, generation by generation"+(curve.length?": from "+Math.round(curve[0])+" to "+Math.round(curve[curve.length-1]):""))}
function watch(){took=rewinds=0;turned=false;set("watch");say("press a button to take over");$("out").textContent="";row("y",null);stage({watch:1})}
function finish(m){const was=mode;set("over");if(was==="agent"){say("");$("out").textContent="That was the agent: "+pts(m.points)+", "+lives(m.lost)+". Your turn?";return}if(was==="watch"){say("");$("out").textContent="That was the good player: "+pts(m.points)+", "+lives(m.lost)+". Your turn?";return}
 const you=worth(m),good=worth(bar.good),rnd=worth(bar.rival);let t=you>good?"You beat the good player!":you===good?"A tie with the good player.":you>rnd?"Better than "+bar.rname+". The good player is still ahead.":you===rnd?"The same as "+bar.rname+". Try again?":"Even "+bar.rname+" did better. Try again?";
 if(turned||waiting)t="You turned a knob on the way, so nobody else has played this exact run.";if(took)t+=" You took over at "+Math.round(took/30)+" seconds.";if(rewinds)t+=" You went back "+(rewinds===1?"once":rewinds+" times")+", so call it practice.";say(turned||waiting?pts(m.points):you+" to "+good);$("out").textContent=t}
const KEYS={ArrowLeft:0,ArrowRight:1,ArrowUp:2,ArrowDown:3," ":4,z:4,x:4,Z:4,X:4},held=[0,0,0,0,0];
// Knobs: the numbers at the top of a world. Turning one changes the world that is running, and asks the good player and the blind
// ones to play the new world from the start, to see whether it can still be solved.
const RN={idle:"doing nothing",random:"random buttons",left:"holding left",right:"holding right",up:"holding up",down:"holding down",fire:"holding fire"};
function goal(b){bar=b;row("g",b.good);row("r",b.rival);$("rn").textContent=b.rname}
const show=v=>String(+v.toPrecision(Math.abs(v)>=100?3:2)),line=(k,v)=>"let "+k.name+" = "+show(v)+";",changed=()=>(G.knobs||[]).some(k=>val[k.name]!==k.value);
const source=()=>(G.knobs||[]).reduce((s,k)=>val[k.name]===k.value?s:s.replace(k.line,()=>line(k,val[k.name])),G.src);
function knobs(){val={};turned=false;const box=$("knobs");if(!box)return;const ks=G.knobs||[];for(const k of ks)val[k.name]=k.value;
 box.innerHTML=ks.length?'<div class="khead"><b>knobs</b><button id="def" hidden>Put them back</button></div>'+ks.map((k,i)=>`<label class="knob"><span>${k.name}</span><input type="range" min="-100" max="100" value="0" data-k="${i}"><output>${show(k.value)}</output></label>`).join("")+'<p id="verdict" aria-live="polite"></p>':"";
 if(!ks.length)return;$("def").onclick=()=>box.querySelectorAll("[data-k]").forEach(r=>{if(+r.value){r.value=0;r.oninput()}});verdict(G);
 box.querySelectorAll("[data-k]").forEach(r=>{const k=ks[+r.dataset.k];r.oninput=()=>{const x=+r.value,v=k.value*Math.pow(3,x/100);val[k.name]=Math.abs(x)<4?k.value:+show(k.whole?Math.max(1,Math.round(v)):v);
   r.nextElementSibling.textContent=show(val[k.name]);r.setAttribute("aria-valuetext",show(val[k.name]));$("def").hidden=!changed();if(mode==="you"||mode==="watch"||mode==="agent")turned=true;else{set("ready");say("press a button to play");row("y",null);$("out").textContent=""}
   stage({knob:k.name,v:val[k.name],src:source(),tape:changed()?null:G.tape});clearTimeout(knobs.t);waiting=1;$("verdict").textContent="Asking the good player…";knobs.t=setTimeout(()=>{stage({ask:++asked,src:source(),seed:G.seed})},220)}})}
function answer(m){waiting=0;if(m.err){$("verdict").textContent="With these numbers the world breaks.";return}
 const best=Object.keys(m.blind).reduce((a,b)=>worth(m.blind[b])>worth(m.blind[a])?b:a),r=m.blind[best];goal({good:m.good,rival:{points:Math.round(10*r.points)/10,lost:Math.round(10*r.lost)/10},rname:RN[best]});verdict(bar);if(m.agent){pupil=m.agent;row("a",pupil);$("lesson").textContent=changed()?"It never practised with these numbers. Here it gets "+worth(pupil)+".":"Back to the numbers it learned with: it gets "+worth(pupil)+".";draw()}}
function verdict(b){const g=worth(b.good),r=worth(b.rival);$("verdict").innerHTML=g-r>=2?"<b>Can be won.</b> ":r>=2?"<b>Too easy.</b> ":"<b>Too hard.</b> ";$("verdict").append(g-r>=2?"The good player finishes "+Math.round(g-r)+" ahead of "+b.rname+".":r>=2?b.rname[0].toUpperCase()+b.rname.slice(1)+" does as well as the good player.":"Even the good player gets nowhere.")}
function press(i,d){if(d&&mode==="ready")start();if(d&&(mode==="watch"||mode==="agent")){set("you");say("");stage({take:1})}held[i]=d?1:0;const b=document.querySelector('#pad [data-b="'+i+'"]');if(b)b.classList.toggle("on",!!d);stage({btn:i,d:!!d})}
function back(){rewinds++;stage({back:60})}
addEventListener("keydown",e=>{if(e.metaKey||e.ctrlKey||e.altKey)return;const on=e.target.closest&&e.target.closest("button,summary,a,pre");if(e.key===" "&&on||e.target.type==="range")return;
 if(e.key==="Backspace"&&mode==="you"){e.preventDefault();if(!e.repeat)back();return}
 if(!(e.key in KEYS)||mode==="over"||!seen.stage)return;e.preventDefault();if(!e.repeat)press(KEYS[e.key],true)});
addEventListener("keyup",e=>{if(e.key in KEYS&&held[KEYS[e.key]])press(KEYS[e.key],false)});addEventListener("blur",()=>held.forEach((h,i)=>h&&press(i,false)));
document.querySelectorAll("#pad [data-b]").forEach(b=>{const i=+b.dataset.b;b.addEventListener("pointerdown",e=>{e.preventDefault();press(i,true);try{b.setPointerCapture(e.pointerId)}catch(_){}});for(const v of["pointerup","pointercancel","lostpointercapture"])b.addEventListener(v,()=>held[i]&&press(i,false))});
for(const[k,f]of[["go",start],["watch",watch],["teach",agent],["back",back]])if($(k))$(k).onclick=()=>{$(k).blur();f()};
for(const u of document.querySelectorAll(".shelf"))u.innerHTML=D.games.filter(g=>(g.shelf||"shelf")===u.id).map(g=>`<li><button data-g="${g.id}" aria-pressed="false"><canvas width="64" height="64" aria-hidden="true"></canvas><b>${g.name}</b><small>${g.short}</small></button></li>`).join("");
document.querySelectorAll("[data-g]").forEach(b=>b.onclick=()=>pick(D.games.find(g=>g.id===b.dataset.g)));
addEventListener("hashchange",()=>{const g=FROM();if(g){if(g!==G)pick(g)}else if(hash()&&hash()!==G.id)other(hash())});
// Every player with every goal: a still picture each. The worlds themselves are fetched the first time a square is clicked.
let MIX=null;const GR={};for(const r of(D.grid||{rows:[]}).rows)for(const c of r[2])GR[c[0]]=c;
async function crossed(id){if(!MIX){$("out").textContent="Fetching the worlds…";try{MIX=await(await fetch("worlds-all.json")).json()}catch(e){$("out").textContent="Couldn’t load the other worlds. Try again?";return}}
 if(MIX[id])pick({...MIX[id],id,cart:id,diff:""})}
if($("mix")&&D.grid){const box=$("mix"),n=D.grid.goals.length,how=["","can’t be won","can be won","one of ours"];
 box.innerHTML='<table><thead><tr><td></td>'+D.grid.goals.map(g=>`<th scope="col"><span>${g[0]}</span></th>`).join("")+"</tr></thead><tbody>"+D.grid.rows.map(r=>`<tr><th scope="row">${r[0]}</th>`+r[2].map((c,j)=>"<td>"+(c[1]?`<button data-a="${c[0]}" class="s${c[1]}" tabindex="-1" aria-pressed="false" aria-label="${r[1]}, with the goal of ${D.grid.goals[j][1]}: ${how[c[1]]}"><canvas width="64" height="64" aria-hidden="true"></canvas></button>`:'<span aria-label="doesn’t run">×</span>')+"</td>").join("")+"</tr>").join("")+"</tbody></table>";
 const b=[...box.querySelectorAll("button")],at=(r,c)=>{const td=box.querySelectorAll("tbody tr")[r];return td&&td.children[c+1]&&td.children[c+1].querySelector("button")};b[0].tabIndex=0;
 for(const e of b){const q=GR[e.dataset.a][2],fb=new Uint8Array(4096);let k=0;for(let i=0;i<q.length;i+=2)for(let m=q.charCodeAt(i+1)-39;m--;)fb[k++]=+q[i];paint(e.firstChild,fb)}
 box.onclick=e=>{const q=e.target.closest("[data-a]");if(!q)return;q.blur();if(hash()===q.dataset.a&&G.id===q.dataset.a)$("stage").scrollIntoView({behavior:calm?"auto":"smooth"});else location.hash=q.dataset.a};
 box.onkeydown=e=>{const d={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[-1,0],ArrowDown:[1,0]}[e.key],q=e.target.closest("button");if(!d||!q){if(e.key===" ")e.stopPropagation();return}e.preventDefault();e.stopPropagation();
  const tr=q.closest("tr");let r=[...tr.parentNode.children].indexOf(tr),c=[...tr.children].indexOf(q.parentNode)-1,to;do{r+=d[0];c+=d[1];to=at(r,c)}while(!to&&r>=0&&c>=0&&r<D.grid.rows.length&&c<n);if(to){q.tabIndex=-1;to.tabIndex=0;to.focus()}}}
// Every dreamed game: a square each. Their code is fetched the first time one is clicked.
let ALL=null;const SQ=Object.fromEntries((D.all||[]).map(a=>[a[0],a]));
async function other(id){if(GR[id])return crossed(id);const a=SQ[id];if(!a)return;const ten=D.games.find(g=>g.cart===id);if(ten)return pick(ten);
 if(!ALL){$("out").textContent="Fetching the games…";try{ALL=await(await fetch("arcade-all.json")).json()}catch(e){$("out").textContent="Couldn’t load the other games. Try again?";return}}
 const g=ALL[id],own=a[4]?" It calls itself: “"+a[4]+"”":"";pick({id,cart:id,name:"Dreamed game "+id.replace("carts-","").replace("/","·"),seed:g.seed,src:g.src,tape:g.tape,good:g.good,rival:g.rival,rname:g.rname,made:g.made,diff:"",keys:"Arrows and space, whatever they do here.",
  about:(a[1]?"This one passed: the good player finishes "+a[3]+" points ahead of "+g.rname+", on average.":a[3]===null?"This one crashed when the good player tried it: "+g.err+".":"No game here: playing well doesn’t beat "+g.rname+".")+own})}
if($("fams"))$("fams").innerHTML=[["g",1,"Their first parent was a game"],["n",0,"Their first parent wasn’t"]].map(([k,p,t])=>{const q=D.all.filter(a=>a[2]===p),n=q.filter(a=>a[1]).length;return`<div role="group" aria-label="${t}: ${n} of ${q.length} are games"><h3>${t}<span>${n} of ${q.length} are games (${Math.round(100*n/q.length)}%)</span></h3><div class="sq">${q.map((a,i)=>`<button data-a="${a[0]}" class="${a[1]?"g":""}" tabindex="${i?-1:0}" aria-label="${a[1]?"game":"not a game"}, ${a[0]}" title="${a[4].replace(/"/g,"&quot;")}"></button>`).join("")}</div></div>`}).join("");
document.querySelectorAll(".sq").forEach(s=>{const b=[...s.children];s.onclick=e=>{const q=e.target.closest("[data-a]");if(q){q.blur();location.hash=q.dataset.a}};
 s.onkeydown=e=>{const i=b.indexOf(e.target),d={ArrowLeft:-1,ArrowRight:1}[e.key];if(i<0)return;if(d||e.key==="ArrowUp"||e.key==="ArrowDown"||e.key===" ")e.stopPropagation();if(d&&b[i+d]){e.preventDefault();b[i].tabIndex=-1;b[i+d].tabIndex=0;b[i+d].focus()}}});
