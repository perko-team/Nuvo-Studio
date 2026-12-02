const {chromium}=require('playwright');const fs=require('fs');const {execSync}=require('child_process');
const [,, html, out, dur] = process.argv;const D=parseFloat(dur),FPS=30;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
await p.goto('file://'+html);await p.waitForTimeout(800);
const dir=out+'_frames';fs.mkdirSync(dir,{recursive:true});
const N=Math.round(D*FPS);
for(let i=0;i<N;i++){await p.evaluate(t=>window.render(t),i/FPS);await p.screenshot({path:`${dir}/f${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:92});}
await b.close();
execSync(`ffmpeg -v error -y -framerate ${FPS} -i ${dir}/f%04d.jpg -c:v libx264 -pix_fmt yuv420p -crf 23 -preset slow -movflags +faststart ${out}.mp4`);
console.log('done',out,N);})()
