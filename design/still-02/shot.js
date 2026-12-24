// node shot.js : lays the words over the render, as still.png. The glow is the render's own hottest parts, blurred.
const {chromium}=require('playwright'),{execFileSync}=require('child_process'),d=__dirname+'/';(async()=>{
execFileSync('ffmpeg',['-v','error','-y','-i',d+'art/box.png','-filter_complex',"[0]format=gbrp,geq=r='max(0,r(X,Y)-max(150,g(X,Y)+45))*2.2':g='max(0,r(X,Y)-max(150,g(X,Y)+45))*0.72':b='max(0,r(X,Y)-max(150,g(X,Y)+45))*0.16',split[a][b];[a]gblur=14[c];[b]gblur=60[e];[c][e]blend=all_mode=screen",'-frames:v','1',d+'art/glow.png']);
const b=await chromium.launch({args:['--allow-file-access-from-files']}),p=await b.newPage({viewport:{width:393,height:852},deviceScaleFactor:3});
await p.goto('file://'+d+'still.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);await p.screenshot({path:d+'still.png'});await b.close()})()
