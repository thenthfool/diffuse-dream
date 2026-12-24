// Plover, 2026-12-23. Can a dreamed cart with no game in it be saved by changing only its numbers?
// 64 playable children that play.js says have no game, drawn at random (seed 0) from both runs, without the 11 slowest.
// Each gets three treatments, with the same number of tries and the same random proposals:
//   play    tune_play.js: keep a change if it helps the good player's lead (on two seeds of its own)
//   action  what the dreamer's tuner (tune.js) does now: keep a change if more happens under random buttons
//   random  two rounds of the same kind of changes, kept without looking
// Each result is then scored once by the frozen play.js on its own three seeds, and must still be playable.
// Written before the run:  K7  play-tuning turns at least 1 in 4 of them into games.   K8  at least twice as many as action-tuning does.
const fs=require("fs"),path=require("path"),vm=require("vm"),{play,playable,context}=require("../../carts/play.js"),{tune}=require("../../carts/tune_play.js");
const B=path.join(__dirname,"../../runs"),R=B;
// tune.js's "eventful", computed without the judge's 50 ms clock on each frame (this machine is busy)
const eventful=(src,seed,playSeed)=>{try{return vm.runInContext(`(function(){const L=__lib,F=600,a=L.fresh(${seed},true),b=L.fresh(${seed},true);let s=${playSeed}>>>0||1,hold=0,m=0,still=0,cur=0,blank=0,differ=0,last=null,lost=0,pl=null;const seen=new Set();
 const r=()=>{s^=s<<13;s>>>=0;s^=s>>>17;s^=s<<5;s>>>=0;return s/4294967296};
 for(let f=0;f<F;f++){if(hold--<=0){hold=6+Math.floor(r()*14);let q=0;for(let i=0;i<5;i++)if(r()<.3)q|=1<<i;if((q&3)===3)q&=r()<.5?~1:~2;m=q}
  L.frame(a,m);L.frame(b,0);const px=a.px;let same=true,eq=true,one=true;for(let i=0;i<px.length;i++){if(last&&px[i]!==last[i])same=false;if(px[i]!==b.px[i])eq=false;if(px[i]!==px[0])one=false}
  if(last&&same)cur++;else cur=0;still=Math.max(still,cur);if(one)blank++;if(!eq)differ++;last=px.slice();seen.add(last.join());
  if(f%10===0){const l=a.cart.state().lives;if(pl!==null&&l<pl)lost++;pl=l}}
 const sc=+a.cart.state().score||0,resp=differ/F,alive=seen.size/F;return (resp>=.3&&still<120&&blank/F<.5?1:0)+Math.min(resp,.9)+.5*Math.min(alive,.9)+.5*Math.min(1,Math.min(1,Math.max(0,sc)/100)*10)+.3*(lost>0?1:0)})()`,context(src),{timeout:60000})}catch(e){return -1}};
const action=(src)=>({v:(eventful(src,101,1001)+eventful(src,202,2002))/2});
const verdict=(src)=>{const ok=playable(src),r=play(src);return{playable:ok,game:!!(ok&&r.game),lead:r.lead,beats:r.beats,seen:r.seen}};
module.exports={eventful,action};
if(require.main===module){const part=+process.argv[2],of=+process.argv[3],out=process.argv[4],jobs=JSON.parse(fs.readFileSync(path.join(B,"carts-rescue/rescue.jobs.json")));
jobs.forEach(([run,id],i)=>{if(i%of!==part)return;const src=fs.readFileSync(path.join(R,run,"carts",id+".js"),"utf8"),t0=Date.now(),t=tune(src,{evals:24,seed:i+1}),a=tune(src,{evals:24,seed:i+1,value:action});
 fs.appendFileSync(out,JSON.stringify({run,id,play:t.tuned?verdict(t.src):{game:false,same:true},action:a.tuned?verdict(a.src):{game:false,same:true},random:verdict(t.random),evals:t.evals,before:t.before,after:t.after,changes:t.changes,src:t.src,secs:Math.round((Date.now()-t0)/1000)})+"\n")})}
