// node board.js : the sketches on phones, as board.png and board-2.png
const {chromium}=require('playwright'),d=__dirname+'/';(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});
for(const [q,h,f] of [['',1000,'board.png'],['?2',1960,'board-2.png']]){const p=await b.newPage({viewport:{width:1380,height:h},deviceScaleFactor:q?1.5:2});
await p.goto('file://'+d+'board.html'+q);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(500);await p.screenshot({path:d+f})}await b.close()})()
