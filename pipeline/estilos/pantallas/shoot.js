const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1000}});
const go=async(u,f)=>{await p.goto('file://'+process.cwd()+'/'+u);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:f,omitBackground:true})};
for(let i=0;i<=20;i++)await go(`chat.html?n=${Math.min(1,i/12)}&r=${Math.max(0,(i-12)/8)}`,`chat_${String(i).padStart(2,'0')}.png`);
await go('code.html','code.png');
for(let i=0;i<=10;i++)await go(`landing.html?y=${Math.round(i*31)}`,`land_${String(i).padStart(2,'0')}.png`);
await b.close()})();
