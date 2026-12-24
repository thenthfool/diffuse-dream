// Runs inside a sandboxed frame (no network, no access to the page). The page sends button presses and a tick 30 times a
// second; this sends back pictures and scores. Same console, scoring, good player and save/load as carts/play.js.
const L=globalThis.__lib,send=(m)=>parent.postMessage(m,"*"),FRAMES=600,GENS=40;
const using=(src)=>{globalThis.__make=new Function("return "+maker(src))()},pic=(g)=>new Uint8Array(g.px.buffer).slice();
const open_=(d)=>{using(d.src);return L.fresh(d.seed,true)};
let cur=null,demos=[],still=false,job=null,school=null;
const show=(over)=>send({id:cur.id,fb:pic(cur.g),f:cur.f,points:cur.g.points,lost:cur.g.lost,over:!!over});
const pilot=()=>{using(cur.src);cur.next=L.pilot(cur.g,77,L.fresh(cur.seed))};        // the good player, thinking as it goes
const reset=(mode)=>{cur.g=open_(cur);cur.f=0;cur.snaps=[];cur.wait=0;cur.next=null;cur.mode=mode;if(mode==="watch"&&!cur.tape)pilot()};
const turn=(k,v)=>{const i=5+topLevel(cur.src).filter((x)=>!x[1]).findIndex((x)=>x[0]===k);if(i<5)return;const q=L.save(cur.g);q.z.free[i]=v;L.load(cur.g,q)};
const demo=(d)=>{d.g=open_(d);d.f=0};
// The agent: carts/learn.js, a few games at a time. While it learns, the screen shows what it can do so far.
const S=globalThis.__learn;
function enrol(){using(cur.src);const make=globalThis.__make;L.trydraw();school={make,s:S.school(5),on:true,next:0}}
function teach(ms){const t=performance.now();while(school&&school.on&&performance.now()-t<ms&&performance.now()>school.next){globalThis.__make=school.make;
 if(school.s.lesson()){const k=school.s;school.next=performance.now()+120;   // slow enough to watch
  school.on=k.gen<GENS;send({id:cur.id,gen:k.gen,gens:GENS,avg:k.curve[k.gen-1]});if(!school.on){send({id:cur.id,taught:exam(school.make,cur.seed),learns:learns(school.make)});if(cur.mode==="agent")reset("agent")}}}}
// Did it learn? The rule of carts/learn.js: ahead of the best blind player in each of three test games, by 2 or more on average.
function learns(make){globalThis.__make=make;const T=[4041,5053,6067],b=T.map((s,i)=>L.blind(s,i)),all=(n)=>b.reduce((a,q)=>a+q[n].points-5*q[n].lost,0),n=Object.keys(b[0]).reduce((x,y)=>all(y)>all(x)?y:x);
 const d=T.map((s,i)=>L.worth(S.run(school.s.mean,school.s.z,s))-b[i][n].points+5*b[i][n].lost);return d.every((v)=>v>0)&&d.reduce((a,v)=>a+v,0)>=6}
const exam=(make,seed)=>{globalThis.__make=make;const g=S.run(school.s.mean,school.s.z,seed);return{points:g.points,lost:g.lost}};
function press(){if(cur.mode==="agent"){if(cur.f%S.HOLD===0||cur.hold===undefined)cur.hold=S.buttons(school.s.mean,school.s.z,cur.g);return cur.hold}
 if(!cur.next)return cur.tape.charCodeAt(cur.f)-48;if(cur.f%L.STEP===0||cur.hold===undefined)cur.hold=cur.next();return cur.hold}
// How do the good player and the seven blind ones do with these numbers? A little at a time, so that nothing stutters.
function ask(m){using(m.src);const make=globalThis.__make;L.trydraw();const g=L.fresh(m.seed);job={n:m.ask,make,seed:m.seed,g,next:L.pilot(g,77),f:0}}
function work(ms){const t=performance.now();while(job&&performance.now()-t<ms){
 if(job.f<FRAMES){const b=job.next();for(let j=0;j<L.STEP&&job.f<FRAMES;j++,job.f++)L.frame(job.g,b)}
 else{globalThis.__make=job.make;send({asked:job.n,good:{points:job.g.points,lost:job.g.lost},blind:L.blind(job.seed,0),agent:school&&!school.on?exam(job.make,job.seed):null});job=null}}}
function tick(){
 const live=cur&&(cur.mode==="you"||cur.mode==="watch"||cur.mode==="agent");
 if(job)try{work(live?8:20)}catch(err){send({asked:job.n,err:1});job=null}
 if(school&&school.on)try{teach(15)}catch(err){school=null;throw err}
 if(live){
  if(cur.wait)cur.wait--;
  else{if(cur.f%15===0)cur.snaps.push({f:cur.f,q:L.save(cur.g)});
   L.frame(cur.g,cur.mode==="you"?cur.btn:press());cur.f++;
   if(cur.f>=FRAMES&&cur.mode==="agent"&&school.on)reset("agent");
   const over=cur.f>=FRAMES;if(over)cur.mode="over";show(over)}}
 for(const d of demos){if(still&&d.f>=150)continue;try{L.frame(d.g,d.tape.charCodeAt(d.f)-48);d.f++;if(still?d.f===150:d.f%3===1)send({id:d.id,fb:pic(d.g)});if(d.f>=FRAMES)demo(d)}catch(err){demo(d)}}}
const ready=()=>{reset("ready");L.frame(cur.g,0);show()};
addEventListener("message",(e)=>{if(e.source!==parent)return;const m=e.data;try{
 if(m.tick)tick();
 else if(m.load){job=school=null;cur={id:m.load,src:m.src,seed:m.seed,tape:m.tape,btn:0,knobs:{}};ready()}
 else if(m.demos){still=!!m.still;demos=m.demos;demos.forEach(demo)}
 else if(m.ask)ask(m);
 else if(!cur)return;
 else if(m.play)reset("you");
 else if(m.watch)reset("watch");
 else if(m.agent){if(!school)enrol();reset("agent")}
 else if(m.take){if(cur.mode==="watch"||cur.mode==="agent"){cur.mode="you";send({id:cur.id,took:cur.f})}}
 else if(m.btn!==undefined)cur.btn=m.d?cur.btn|1<<m.btn:cur.btn&~(1<<m.btn);
 else if(m.knob){cur.src=m.src;cur.tape=m.tape;cur.knobs[m.knob]=m.v;job=null;
  if(school){using(cur.src);school.make=globalThis.__make}
  if(cur.mode==="you"||cur.mode==="watch"||cur.mode==="agent"){turn(m.knob,m.v);if(cur.mode==="watch")pilot()}else ready()}
 else if(m.back&&cur.mode==="you"){const at=Math.max(0,cur.f-m.back);while(cur.snaps.length>1&&cur.snaps[cur.snaps.length-1].f>at)cur.snaps.pop();
  const s=cur.snaps[cur.snaps.length-1];if(s){L.load(cur.g,s.q);for(const k in cur.knobs)turn(k,cur.knobs[k]);cur.f=s.f;cur.snaps.pop();cur.wait=15;show()}}
}catch(err){if(cur){cur.mode="over";send({id:cur.id,err:String(err&&err.message||err).slice(0,120)})}}});
send({up:1});
