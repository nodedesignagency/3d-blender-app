// node render.js [seconds ...] : pictures of those moments, or the whole video as build/billet.mp4
const {chromium}=require('playwright'),{execFileSync}=require('child_process'),fs=require('fs'),root=__dirname+'/../../';(async()=>{
const at=process.argv.slice(2).map(Number),b=await chromium.launch({args:['--allow-file-access-from-files']}),out=root+'build/shots/';fs.rmSync(out,{recursive:true,force:true});fs.mkdirSync(out,{recursive:true});
const open=async()=>{const p=await b.newPage({viewport:{width:393,height:852},deviceScaleFactor:2});await p.goto('file://'+__dirname+'/preview.html');await p.evaluate(()=>document.fonts.ready);return p};
const p=await open(),n=await p.evaluate(()=>FRAMES.length);
if(at.length){for(const t of at){await p.evaluate(i=>show(i),Math.min(n-1,Math.round(t*60)));await p.screenshot({path:`${out}at-${t}.png`})}}
else{const k=4;await Promise.all([...Array(k)].map(async(_,w)=>{const q=w?await open():p;for(let i=w;i<n;i+=k){await q.evaluate(i=>show(i),i);await q.screenshot({path:out+String(i).padStart(5,'0')+'.jpg',type:'jpeg',quality:94})}}));
execFileSync('ffmpeg',['-v','error','-y','-framerate','60','-i',out+'%05d.jpg','-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',root+'build/billet.mp4']);console.log(n,'frames, build/billet.mp4')}
await b.close()})()
