// node shot.js : lays the words over art/press.png, as still.png. The haze round the name is its own light, blurred.
const {chromium}=require('playwright'),{execFileSync}=require('child_process'),d=__dirname+'/';(async()=>{
execFileSync('ffmpeg',['-v','error','-y','-i',d+'art/press.png','-filter_complex',"[0]scale=1179:2556,format=gbrp,geq=r='clip(r(X,Y)-b(X,Y)*1.25-70,0,255)':g='clip(r(X,Y)-b(X,Y)*1.25-70,0,255)*0.34':b='clip(r(X,Y)-b(X,Y)*1.25-70,0,255)*0.05',split[a][b];[a]gblur=16[c];[b]gblur=80[e];[c]colorlevels=romax=0.42:gomax=0.42:bomax=0.42[c2];[c2][e]blend=all_mode=screen",'-frames:v','1',d+'art/glow.png']);
const b=await chromium.launch({args:['--allow-file-access-from-files']}),p=await b.newPage({viewport:{width:393,height:852},deviceScaleFactor:3});
await p.goto('file://'+d+'still.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);await p.screenshot({path:d+'still.png'});await b.close()})()
