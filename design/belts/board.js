// node board.js : the three sketches on phones, as board.png
const {chromium}=require('playwright'),d=__dirname+'/';(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']}),p=await b.newPage({viewport:{width:1380,height:1000},deviceScaleFactor:2});
await p.goto('file://'+d+'board.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(500);await p.screenshot({path:d+'board.png'});await b.close()})()
