/* ============================================================
   JIMMY CASTAWAY: every sound on the island.
   Nothing here is a recording. Each sound is worked out from
   scratch the first time it is needed, so there is nothing to
   download and nothing to credit. The page only loads this file
   once somebody has switched the sound on.

   JIMMY_SOUND(ctx) gives back:
     cue(name, {at, vol, pan})      play one of the effects in FX below
     speak(who, text, {at, max})    mumble a line; nobody on the island speaks clearly
     island(state, at)              keep the sea, gulls, fire and rain going; call it a few times a second
     levels({vol, amb, fx}, at)     0 to 1 each
   "at" is a time on ctx's own clock, so the same code can also write a soundtrack
   for a film with an OfflineAudioContext.
   ============================================================ */
window.JIMMY_SOUND=ctx=>{
let sr=ctx.sampleRate;const TAU=Math.PI*2,{sin,exp,min,max,abs,pow,floor}=Math;
// its own dice, so that switching sound on never changes which scenes come up
let seed=Date.now()|1;const roll=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed};
const rand=(a=1,b)=>{const r=(roll()>>>0)/4294967296;return b===undefined?r*a:a+r*(b-a)},noise=()=>roll()/2147483648,clamp=(v,a=0,b=1)=>v<a?a:v>b?b:v,mix=(a,b,t)=>a+(b-a)*t,one=a=>a[floor(rand(a.length))];

/* ---------- building blocks ---------- */
const make=s=>new Float32Array(Math.ceil(s*sr));
// a resonant filter that can be steered while it runs: l low, b band, h high (g is a quick stand-in for tan)
class Filt{constructor(){this.x=this.y=0;this.l=this.b=this.h=0}
 run(v,f,q=.7){const w=Math.PI*min(f,sr*.45)/sr,g=w*(15-w*w)/(15-6*w*w),k=1/q,a=1/(1+g*(g+k)),c=v-this.y,m=a*this.x+g*a*c,n=this.y+g*a*this.x+g*g*a*c;this.x=2*m-this.x;this.y=2*n-this.y;this.l=n;this.b=m*k;this.h=v-k*m-n;return n}}
const fill=(o,at,d,fn)=>{const i0=max(0,floor(at*sr)),n=min(o.length-i0,floor(d*sr));for(let i=0;i<n;i++)o[i0+i]+=fn(i/sr,i/n);return o};
const hit=(t,a,d)=>t<a?t/a:exp(-(t-a)/d);              // struck: quick up, dying away
const swell=(q,a=.1,r=.2)=>min(1,q/a,(1-q)/r);         // held: up, along, down (q runs 0 to 1)
// a tone whose pitch and colour may move: f(q,t) in Hz, w(phase 0..1) is one turn of the wave
const tone=(o,at,d,f,w,v)=>{let p=0;return fill(o,at,d,(t,q)=>{p+=(typeof f=='number'?f:f(q,t))/sr;p-=floor(p);return w(p,t,q)*v(q,t)})};
const pure=p=>sin(TAU*p);
const rich=(n,k)=>{const w=new Float32Array(2049);for(let j=0;j<2049;j++)for(let i=1;i<=n;i++)w[j]+=sin(TAU*j/2048*i)/pow(i,k);return p=>{const x=p*2048,j=x|0;return w[j]+(w[j+1]-w[j])*(x-j)}}; // n overtones
const room=(o,d,k)=>{const n=floor(d*sr);for(let i=n;i<o.length;i++)o[i]+=o[i-n]*k;return o}; // a little echo
function pluck(o,at,f,v,ring=.994){// a nylon string
 const n=max(2,Math.round(sr/f)),s=new Float32Array(n);let z=0;for(let i=0;i<n;i++){z+=(noise()-z)*.45;s[i]=z}
 let i=0;return fill(o,at,1.4,()=>{const a=s[i],b=s[(i+1)%n];s[i]=(a+b)*.5*ring;i=(i+1)%n;return a*v*2.2})}
function brass(o,at,d,f,v,wah){// a muted trombone or a small brass band; wah opens and closes the mute
 const F=new Filt(),w=rich(12,.75);let p=0;return fill(o,at,d,(t,q)=>{p+=(typeof f=='number'?f:f(q,t))*(1+.006*sin(TAU*5.4*t)*min(1,t*3))/sr;p-=floor(p);
  const open=wah?wah(q,t):700+2600*hit(t,.05,.6);return F.run(w(p),open,1.6)*v*min(1,t/.035)*min(1,(1-q)/.12)})}

/* ---------- the effects ----------
   name: [how loud (the strongest moment, not the tallest spike), seconds, draw(o), how many different ones to keep] */
const FX={
click:[.05,.12,o=>{const F=new Filt();for(const[t,f]of[[0,3400],[.045,2300]])fill(o,t,.03,q=>{F.run(noise(),f,5);return F.b*hit(q,.0005,.005)})},2],
jab:[.09,.9,o=>{tone(o,0,.12,q=>1900-900*q,pure,(q,t)=>.5*hit(t,.002,.03));tone(o,.1,.8,(q,t)=>230+150*sin(TAU*11*t)*exp(-t*3)+90*q,rich(4,1.4),(q,t)=>hit(t,.008,.22))}],
slim:[.07,2.1,o=>{const F=new Filt();tone(o,0,1.9,(q,t)=>880-560*q+28*sin(TAU*13*t),rich(3,1.6),q=>.6*swell(q,.05,.1));fill(o,0,1.9,(t,q)=>{F.run(noise(),3600-2300*q,2);return F.b*.35*swell(q,.03,.3)})}],
grow:[.08,1.8,o=>{for(let i=0;i<5;i++){const f=150+i*46;tone(o,i*.33,.3,q=>f*(1+.35*q),rich(5,1.3),q=>swell(q,.12,.35));fill(o,i*.33,.3,(t,q)=>noise()*.05*swell(q))}}],
ting:[.06,1.7,o=>{[1568,2093,2637,3136].forEach((f,i)=>{for(const[k,v,d]of[[1,1,.3],[2.76,.25,.12]])tone(o,i*.075,1.3,f*k,pure,(q,t)=>v*hit(t,.002,d)*(1-q))})}],
chomp:[.08,.95,o=>{for(let i=0;i<3;i++){const F=new Filt(),G=new Filt(),a=i*.29+rand(.03);fill(o,a,.17,(t,q)=>{F.run(noise()*(rand()<.35?1.6:.4),1500-700*q,1.6);return F.b*hit(t,.008,.045)});fill(o,a,.16,t=>{G.run(noise(),260,2);return G.l*.9*hit(t,.004,.04)})}},3],
gulp:[.1,.9,o=>{for(const[a,f]of[[0,250],[.36,215]])tone(o,a,.24,q=>f*(1-.45*q+1.5*q*q*q),rich(3,1.8),q=>swell(q,.1,.3))}],
rumble:[.14,2.3,o=>{const F=new Filt();let p=0,w=0;fill(o,0,2.2,(t,q)=>{w+=(noise()-w)*.0025;p+=(58+26*sin(TAU*.9*t)+420*w)/sr;const g=pow(.5+.5*sin(TAU*(9+5*q)*t+3*sin(TAU*1.7*t)),2);return F.run((2*(p%1)-1)*(.25+g),330+190*sin(TAU*1.3*t),2.4)*swell(q,.12,.3)})}],
sad:[.1,3.1,o=>{const w=(q,t)=>520+900*abs(sin(TAU*1.05*t+.6));[[0,.42,233.1],[.48,.42,220],[.96,.42,207.7]].forEach(([a,d,f])=>brass(o,a,d,f,.8,(q)=>500+1300*sin(Math.PI*q)));brass(o,1.44,1.5,(q,t)=>196*(1-.055*q*q)*(1+.022*sin(TAU*5*t)*min(1,t*2)),.85,w);room(o,.09,.16)}],
wah:[.1,1.5,o=>{brass(o,0,.4,207.7,.8,q=>450+1300*sin(Math.PI*q));brass(o,.46,.95,q=>174.6*(1-.05*q*q),.85,q=>1500-1050*q);room(o,.09,.16)}],
sting:[.1,.95,o=>{for(const f of[311.1,440,622.3])brass(o,0,.75,f,.36,q=>3000-1900*q);fill(o,0,.3,t=>noise()*.25*hit(t,.001,.04))}],
claws:[.05,.8,o=>{for(const a of[0,.1,.31,.41,.58]){const F=new Filt(),f=rand(1900,2700);fill(o,a+rand(.015),.07,t=>{F.run(noise(),f,9);return F.b*hit(t,.0005,.011)})}},3],
thud:[.13,.5,o=>{tone(o,0,.4,q=>120-65*q,pure,(q,t)=>hit(t,.003,.07));const F=new Filt();fill(o,0,.4,t=>F.run(noise(),900,.8)*.6*hit(t,.004,.06))},2],
splash:[.08,1.3,o=>{const F=new Filt(),G=new Filt();fill(o,0,1.2,(t,q)=>{F.run(noise(),2600-1700*q,.8);return F.b*hit(t,.02,.2)});fill(o,0,.25,t=>G.run(noise(),320,1.5)*1.2*hit(t,.008,.06));for(let i=0;i<9;i++){const f=rand(700,1900);tone(o,rand(.2,1),.07,q=>f*(1+.7*q),pure,(q,t)=>.16*hit(t,.003,.02))}},3],
shutter:[.07,.3,o=>{for(const[a,f]of[[0,2500],[.09,1700]]){const F=new Filt();fill(o,a,.09,(t,q)=>{F.run(noise(),f,1.5);return F.b*hit(t,.001,.018)})}}],
surface:[.08,3.6,o=>{for(let i=0;i<34;i++){const f=rand(130,520),a=pow(rand(),.8)*3.2;tone(o,a,rand(.06,.16),q=>f*(1+.9*q),pure,q=>rand(.9,1)*.5*swell(q,.1,.5))}const F=new Filt();fill(o,.4,3.1,(t,q)=>F.run(noise(),380+500*q,1)*.5*swell(q,.5,.4))}],
pipes:[.055,5.6,o=>{// somewhere over the water, a distant piper: drones first, then a phrase of my own
 const reed=rich(14,.55),F=new Filt(),d=make(5.6);tone(d,0,5.4,(q,t)=>116.5*(1-.35*exp(-t*3.2)),reed,q=>.34*swell(q,.1,.2));tone(d,.05,5.3,(q,t)=>58.4*(1-.35*exp(-t*3)),reed,q=>.4*swell(q,.1,.2));
 let a=1;for(const[f,l]of[[466.2,.5],[523.3,.16],[587.3,.62],[466.2,.18],[699.2,.55],[587.3,.18],[523.3,.4],[466.2,1.35]]){tone(d,a-.035,.035,784,reed,()=>.3);tone(d,a,l,f,reed,q=>.42*min(1,q*30,(1-q)*30));a+=l+.004}
 for(let i=0;i<d.length;i++)o[i]=F.run(d[i],1900,.8);room(o,.21,.28)}],
clonk:[.08,1.6,o=>{for(const[a,f]of[[0,520],[.34,610],[.5,470],[1.05,560]]){const g=f*rand(.96,1.04);tone(o,a,.2,g,pure,(q,t)=>hit(t,.001,.03));tone(o,a,.1,g*2.42,pure,(q,t)=>.4*hit(t,.001,.012))}},2],
modem:[.07,3.05,o=>{// a coconut getting on the internet in 1997
 const two=(a,d,f,g,v=.5)=>{tone(o,a,d,f,pure,q=>v*swell(q,.04,.04));tone(o,a,d,g,pure,q=>v*swell(q,.04,.04))};
 [[697,1209],[770,1336],[852,1477],[941,1336]].forEach(([f,g],i)=>two(i*.09,.065,f,g));const F=new Filt();
 tone(o,.42,.3,2100,pure,q=>.7*swell(q,.03,.03));two(.74,.2,1300,1850);tone(o,.95,.42,(q,t)=>t%.05<.025?980:1650,pure,q=>.7*swell(q,.03,.03));
 fill(o,1.38,.42,(t,q)=>{F.run(noise(),1750,.9);return F.b*1.1*swell(q,.03,.03)*(.6+.4*sin(TAU*26*t))});tone(o,1.38,.42,q=>600+1300*q,rich(4,1),q=>.35*swell(q));
 fill(o,1.82,.55,(t,q)=>{F.run(noise(),2300,.6);return F.b*1.2*swell(q,.03,.06)});
 [1046.5,1318.5,1568].forEach((f,i)=>tone(o,2.42+i*.12,.5,f,rich(2,1.7),(q,t)=>1.5*hit(t,.002,.12)))}],
hangup:[.06,1.5,o=>{const F=new Filt();for(const a of[0,.13])fill(o,a,.08,t=>{F.run(noise(),1300,3);return F.b*1.6*hit(t,.001,.014)});for(const f of[350,440])tone(o,.3,1.1,f,pure,q=>.3*swell(q,.02,.03))}],
launch:[.04,.65,o=>{const F=new Filt();tone(o,0,.6,(q,t)=>1000+1500*q+35*sin(TAU*17*t),pure,q=>.7*swell(q,.1,.4));fill(o,0,.6,(t,q)=>{F.run(noise(),2600,1);return F.b*.4*swell(q,.05,.5)})},2],
burst:[.17,2.4,o=>{tone(o,0,.8,q=>95-55*q,pure,(q,t)=>1.1*hit(t,.003,.16));const F=new Filt();fill(o,0,1.4,(t,q)=>F.run(noise(),2400*exp(-t*5)+170,.8)*1.5*hit(t,.002,.24));for(let i=0;i<46;i++){const v=rand(.05,.22),G=new Filt();fill(o,.35+pow(rand(),1.4)*1.6,.02,t=>{G.run(noise(),5200,1.5);return G.b*v*hit(t,.0004,.004)})}room(o,.31,.2)},4],
roll:[.07,4,o=>{let a=0;while(a<3.35){const v=.3+.6*a/3.35,F=new Filt();fill(o,a,.09,t=>{F.run(noise(),1900,.7);return(F.b*.9+.35*sin(TAU*190*t))*v*hit(t,.001,.025)});a+=rand(.036,.046)}const G=new Filt();fill(o,3.42,.55,t=>{G.run(noise(),6200,.6);return G.b*1.1*hit(t,.002,.2)});tone(o,3.42,.4,q=>150-60*q,pure,(q,t)=>hit(t,.002,.08))}],
fanfare:[.09,3.1,o=>{// slightly too grand for a crab
 for(const[a,d,...n]of[[0,.16,233.1,293.7],[.2,.16,233.1,293.7],[.4,.36,349.2,293.7],[.82,.16,293.7,233.1],[1.02,.16,349.2,293.7],[1.22,1.5,466.2,349.2,293.7,233.1]])n.forEach((f,i)=>brass(o,a,d,f*(1+(i-1)*.0015),.42));
 const F=new Filt();fill(o,1.22,1.4,t=>{F.run(noise(),5200,.6);return F.b*.5*hit(t,.004,.35)});room(o,.13,.2)}],
pencil:[.045,2,o=>{const F=new Filt();[[0,.4],[.55,.38],[1.3,.5]].forEach(([a,d])=>fill(o,a,d,(t,q)=>{F.run(noise(),2700+900*sin(Math.PI*q),1.4);return F.b*swell(q,.15,.2)*(.55+.45*noise())}))},2],
pop:[.08,.25,o=>{tone(o,0,.13,q=>330+900*q*q,pure,q=>swell(q,.06,.3))}],
strut:[.08,4.1,o=>{// the ukulele of a man with cheekbones
 const C=[[392,261.6,329.6,440],[392,293.7,349.2,440],[349.2,261.6,349.2,440],[392,293.7,392,493.9]],beat=.25;for(let i=0;i<15;i++){if([1,5,9,13].includes(i))continue;const c=C[floor(i/4)],up=i%2;(up?[...c].reverse():c).forEach((f,k)=>pluck(o,i*beat+(up?.02:0)+k*.011,f,(up?.24:.36),.99))}
 const F=new Filt();for(let i=0;i<16;i++)fill(o,i*beat,.06,t=>{F.run(noise(),6000,1);return F.b*(i%4==2?.3:.12)*hit(t,.004,.014)})}],
gull:[.05,2,o=>{// one bird, one to four cries
 const n=one([1,2,3,4]),base=rand(820,1080),F=new Filt(),G=new Filt(),w=rich(9,.7);let a=0;for(let i=0;i<n;i++){const d=(i?.26:.42)*rand(.85,1.2),f=base*(1-.04*i);let p=0;fill(o,a,d,(t,q)=>{const up=q<.22?mix(.72,1.12,q/.22):mix(1.12,.8,pow((q-.22)/.78,1.3));p+=f*up*(1+.012*sin(TAU*31*t))/sr;const s=w(p%1)+noise()*.22;F.run(s,1750+500*sin(Math.PI*q),2.2);G.run(s,3300,3);return(F.b+.55*G.b)*swell(q,.12,.35)});a+=d+rand(.05,.12)}room(o,.17,.15)},7],
thunder:[.12,5,o=>{const F=new Filt(),G=new Filt();let e=0,z=0;fill(o,0,4.9,(t,q)=>{if(rand()<3.5/sr)z=rand(.4,1);z*=1-1.6/sr;e+=(z-e)*8/sr;return G.run(F.run(noise(),130+520*exp(-t*1.6),.7),900,.7)*(hit(t,.05,1.1)+1.1*e)*min(1,(1-q)*3)})},3]
};
const even=(o,to)=>{// set how loud it is, without letting any spike through
 const n=floor(.08*sr);let m=1e-9,top=1e-6;for(let i=0;i<o.length;i+=n){let s=0;for(let j=i;j<min(o.length,i+n);j++){s+=o[j]*o[j];top=max(top,abs(o[j]))}m=max(m,s/n)}const k=min(to/Math.sqrt(m),.85/top);for(let i=0;i<o.length;i++)o[i]*=k;return o};
const buffer=(...ch)=>{const b=ctx.createBuffer(ch.length,ch[0].length,sr);ch.forEach((c,i)=>b.copyToChannel(c,i));return b};
const kept={};
function effect(n){const[v,s,draw,many=1]=FX[n],k=kept[n]||(kept[n]=[]);if(k.length<many){const o=make(s);draw(o);k.push(buffer(even(o,v)));return k[k.length-1]}return one(k)}
// long, soft sounds are worked out at half the detail, which nobody can hear and an old computer notices
const half=f=>{const s=sr;sr=min(s,24000);try{return f()}finally{sr=s}};

/* ---------- the mixing desk ---------- */
const gain=(v,to)=>{const g=ctx.createGain();g.gain.value=v;if(to)g.connect(to);return g};
const guard=ctx.createDynamicsCompressor();guard.threshold.value=-9;guard.knee.value=6;guard.ratio.value=12;guard.attack.value=.003;guard.release.value=.2;guard.connect(ctx.destination);
const main=gain(0,guard),amb=gain(0,main),fx=gain(0,main);
const glide=(p,v,at,s)=>p.setTargetAtTime(v,at,s);
const now=at=>at==null?ctx.currentTime:at;
function levels(l,at){at=now(at);if(l.vol!=null)glide(main.gain,l.vol*l.vol*1.6,at,.25);if(l.amb!=null)glide(amb.gain,l.amb,at,.6);if(l.fx!=null)glide(fx.gain,l.fx,at,.08)}
function send(b,to,{at,vol=1,pan=0,rate=1}={}){const s=ctx.createBufferSource(),g=gain(vol);s.buffer=b;s.playbackRate.value=rate;s.connect(g);
 if(pan&&ctx.createStereoPanner){const p=ctx.createStereoPanner();p.pan.value=clamp(pan,-1,1);g.connect(p);p.connect(to)}else g.connect(to);s.onended=()=>g.disconnect();s.start(now(at));return{s,g}}
function cue(n,o={}){if(!FX[n])return;return send(effect(n),o.to||(n=='gull'||n=='thunder'?amb:fx),o)}

/* ---------- mumbling ----------
   A line is turned into nonsense with the same rhythm: one syllable for each group of vowels, coloured by the letters
   around it. A buzz stands in for the voice and three filters for the mouth, which never opens very far. */
const VOICES={jimmy:[112,1],dave:[104,.96],gary:[92,.93],giles:[128,.98],sandra:[205,1.16],brenda:[188,1.13],pinch:[330,1.5],other:[140,1.04]};
const MOUTH={a:[640,1180,2450],e:[480,1650,2450],i:[360,1950,2600],o:[470,860,2350],u:[370,960,2250],m:[250,1000,2200]};
const HISS=/[sfzxc]|sh|th|ch/,STOP=/[bpdtgkq]/;
function syllables(text){const out=[];for(const w of text.toLowerCase().replace(/[^a-z0-9'.,?! -]/g,' ').replace(/\d/g,'e').split(/\s+/)){const m=w.match(/[^aeiouy.,?!]*[aeiouy]+/g);
 if(m)for(const s of m){const v=s.match(/[aeiouy]+$/)[0],c=s.slice(0,-v.length);out.push({v:MOUTH[v[0]=='y'?'i':v[0]],to:v[1]&&MOUTH[v[1]]||null,hiss:HISS.test(c),stop:STOP.test(c),d:.115+.03*min(2,v.length-1)})}
 else if(/[a-z]/.test(w))out.push({v:MOUTH.m,d:.13});if(out.length){if(/[.!?]$/.test(w))out[out.length-1].gap=.2;else if(/,$/.test(w))out[out.length-1].gap=.1;else out[out.length-1].gap=.02}}return out}
const talking={};
function speak(who,text,o={}){
 text=String(text).replace(/[♪*]/g,'').trim();const shout=/!/.test(text),ask=/\?["']?$/.test(text);
 let sy=syllables(text);if(!sy.length)sy=/!/.test(text)?[{v:MOUTH.a,d:.3,up:1}]:/\?/.test(text)?[{v:MOUTH.m,d:.3,up:1}]:text.includes('.')?[{v:MOUTH.m,d:.42}]:[];if(!sy.length)return;
 let len=0;for(const s of sy){s.d*=rand(.85,1.2);len+=s.d+(s.gap||0)}const fit=min(1.15,(o.max||2.6)/len);
 const[f0,size]=VOICES[who]||VOICES.other,b=make(len*fit+.15),A=new Filt(),B=new Filt(),C=new Filt(),H=new Filt(),M=new Filt();
 let p=0,a=.02,F=[...sy[0].v],env=0;sy.forEach((s,i)=>{const d=s.d*fit,at=i/max(1,sy.length-1),accent=i%3==0?1.1:rand(.95,1.05),last=i==sy.length-1,loud=(shout?1.15:.85)*(accent>1.05?1:.8);
  if(s.hiss)fill(b,a-.03,.06,(t,q)=>{H.run(noise(),3600,1.2);return H.b*.06*swell(q,.3,.4)});
  fill(b,a,d+.03,(t,q)=>{const to=s.to&&q>.5?s.to:s.v,z=170/sr;for(let k=0;k<3;k++)F[k]+=(to[k]*size-F[k])*z;
   const line=(1.12-.24*at)*accent*(s.up?1+.45*q:1)*(ask&&last?1+.3*q:1)*(shout?1.22:1);p+=f0*line*(1+.012*sin(TAU*5.5*(a+t))+.02*noise())/sr;p-=floor(p);
   const want=q>.98?0:(s.stop&&t<.022?0:loud*min(1,(1-q)/.22+.25));env+=(want-env)*min(1,110/sr);
   const buzz=(p<.55?sin(Math.PI*p/.55)**2:0)-.27+noise()*.03;A.run(buzz,F[0],5);B.run(buzz,F[1],8);C.run(buzz,F[2],9);return M.run((A.b+.55*B.b+.22*C.b)*env,2700,.7)});
  a+=d+(s.gap||0)*fit});
 const was=talking[who];if(was)try{was.g.gain.setTargetAtTime(0,now(o.at),.02)}catch(e){}
 talking[who]=send(buffer(even(b,shout?.17:.12)),o.to||fx,o)}

/* ---------- the island itself ---------- */
const loops={};
function loop(n,s,draw){return half(()=>{// a long stretch whose end melts into its beginning
 const x=.6,L=[0,1].map(()=>{const o=make(s+x);draw(o);const n1=floor(s*sr),k=floor(x*sr),r=o.slice(0,n1);for(let i=0;i<k;i++){const q=i/k;r[i]=o[i]*Math.sqrt(q)+o[n1+i]*Math.sqrt(1-q)}return r});
 const g=gain(0,amb),src=ctx.createBufferSource();src.buffer=buffer(...L);src.loop=true;src.connect(g);src.start();return loops[n]={g,v:0}})}
const LOOPS={
sea:[13,o=>{const F=new Filt(),G=new Filt();let z=0;fill(o,0,99,t=>{z=z*.985+noise()*.12;return F.run(z,420,.6)*.30+G.run(noise(),1500,.5)*.012*(1+.5*sin(TAU*t/6.5))})}],
fire:[9,o=>{const F=new Filt();let z=0,w=0;fill(o,0,99,()=>{z=z*.99+noise()*.1;w+=(noise()-w)*.0004;return F.run(z,240,.7)*.16*(1+22*w)});
 for(let i=0;i<150;i++){const v=pow(rand(),3)*.5+.02,f=rand(1100,5200),G=new Filt(),d=rand(.002,.007);fill(o,rand(o.length/sr-.1),.05,t=>{G.run(noise(),f,2.5);return G.b*v*hit(t,.0004,d)})}}],
rain:[8,o=>{const F=new Filt(),G=new Filt();fill(o,0,99,()=>{F.run(noise(),900,.5);return G.run(F.h,6500,.6)*.085});
 for(let i=0;i<260;i++){const f=rand(900,2600),v=rand(.01,.07);tone(o,rand(o.length/sr-.1),.05,q=>f*(1+.4*q),pure,(q,t)=>v*hit(t,.001,.008))}}]};
function level(n,v,at,s){const q=loops[n];if(!q&&v<.01)return;const l=q||loop(n,...LOOPS[n]);if(abs(l.v-v)>.01){l.v=v;glide(l.g.gain,v,at,s)}}
let waves=null,waveAt=0,cryAt=0;
function wave(at,v){// one wave: gathers, breaks, and fizzes back down the sand
 if(!waves)waves=[];if(waves.length<4)half(()=>waves.push(buffer(...[0,1].map(()=>{const d=rand(6,8),o=make(d),F=new Filt(),G=new Filt(),top=rand(.3,.38);fill(o,0,d,(t,q)=>{const e=q<top?pow(q/top,2.4):exp(-(q-top)*5.2)*min(1,(1-q)*5),open=q<top?260+1500*pow(q/top,3):1760*exp(-(q-top)*3)+300;G.run(noise(),3400,.6);return F.run(noise(),open,.6)*e*.75+(q>top-.05?G.b*.16*min(1,(q-top+.05)*9)*exp(-(q-top)*4.4)*min(1,(1-q)*5):0)});return o}))));
 send(one(waves),amb,{at,vol:v,rate:rand(.85,1.12),pan:rand(-.5,.5)})}
// state: night 0..1, fire 0..1, rain 0..1, gulls: null or how far across the picture they are, -1..1
function island(st,at){at=now(at);level('sea',.42-.1*st.night,at,1.5);level('fire',st.fire*.7,at,.7);level('rain',st.rain*.9,at,.9);
 if(at>=waveAt){wave(at+.05,rand(.22,.42)*(1-.3*st.night)*(1-.35*st.rain));waveAt=at+rand(4.2,7.5)}
 if(st.gulls==null)cryAt=max(cryAt,at+rand(.3,1.2));else if(at>=cryAt){cue('gull',{at,pan:st.gulls*.8,vol:rand(.35,1),rate:rand(.92,1.08)});cryAt=at+rand(2.2,6)}}
return{cue,speak,island,levels,names:Object.keys(FX)}};
