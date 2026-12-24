// node film.js <folder of frames> <out.mp4> [fps] : lays the words over move.py's frames
const {chromium}=require('playwright'),{execFileSync:run}=require('child_process'),fs=require('fs'),d=__dirname+'/',[dir,out,fps=30]=process.argv.slice(2);(async()=>{
const g=dir+'/glow',s=dir+'/shots';for(const x of [g,s]){fs.rmSync(x,{recursive:true,force:true});fs.mkdirSync(x)}
run('ffmpeg',['-v','error','-y','-i',dir+'/%04d.png','-filter_complex',"[0]format=gbrp,geq=r='clip(r(X,Y)-b(X,Y)*1.25-70,0,255)':g='clip(r(X,Y)-b(X,Y)*1.25-70,0,255)*0.34':b='clip(r(X,Y)-b(X,Y)*1.25-70,0,255)*0.05',split[a][b];[a]gblur=5.3[c];[b]gblur=26[e];[c]colorlevels=romax=0.42:gomax=0.42:bomax=0.42[c2];[c2][e]blend=all_mode=screen",'-start_number','0',g+'/%04d.png']);
const n=fs.readdirSync(dir).filter(x=>/^\d+\.png$/.test(x)).length,b=await chromium.launch({args:['--allow-file-access-from-files']}),k=4;
await Promise.all([...Array(k)].map(async(_,w)=>{const p=await b.newPage({viewport:{width:393,height:852},deviceScaleFactor:2});await p.goto('file://'+d+'move.html');await p.evaluate(()=>document.fonts.ready);
for(let i=w;i<n;i+=k){const f=String(i).padStart(4,'0')+'.png';await p.evaluate(([t,a,c])=>show(t,a,c),[i/fps,'file://'+dir+'/'+f,'file://'+g+'/'+f]);await p.screenshot({path:s+'/'+f})}}));await b.close();
run('ffmpeg',['-v','error','-y','-framerate',''+fps,'-i',s+'/%04d.png','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',out]);console.log(n,'frames',out)})()
