import fs from 'node:fs';
import path from 'node:path';
import {spawn,spawnSync} from 'node:child_process';
import {once} from 'node:events';
import {startStaticServer} from '../render/server.mjs';
import {launchHeadlessBrowser} from '../render/browser.mjs';
import {scene} from './scenes.mjs';

const base=path.resolve(process.argv[2]),spec=JSON.parse(fs.readFileSync(base+'.json'));
const duration=spec.end-spec.start, frames=Math.round(spec.end*30)-Math.round(spec.start*30);
const width=spec.portrait?1080:1920,height=spec.portrait?1920:1080;
const html=base+'.html',tmp=base+'.partial.mp4',physical=spec.kind==='simulation';
const server=await startStaticServer({extraMount:path.dirname(base)});
let browser;

function sample(file,time){
  const proc=spawnSync('ffmpeg',['-v','error',...(time===undefined?[]:['-ss',String(time)]),'-i',file,
    '-frames:v','1','-vf','scale=160:90:flags=area,format=gray','-f','rawvideo','-']);
  if(proc.status!==0||proc.stdout.length!==14400)throw Error('Failed QA decode: '+file);
  return proc.stdout;
}
function delta(a,b){return a.reduce((n,x,i)=>n+Math.abs(x-b[i]),0)/a.length}
function detail(a){
  let total=0;
  for(let i=161;i<a.length;i++)total+=Math.abs(a[i]-a[i-1])+Math.abs(a[i]-a[i-160]);
  return total/(2*a.length);
}
async function render(attempt){
  fs.writeFileSync(html,scene(spec,attempt));
  const page=await browser.newPage({viewport:{width,height}});
  const errors=[];page.on('pageerror',e=>{errors.push(e.message);console.warn(e.message)});
  let ff,closed;
  try{
    await page.goto(server.baseUrl+'/external/'+path.basename(html)+'?capture=1&aspect='+(spec.portrait?'9:16':'16:9'));
    if(errors.length)throw Error(errors[0]);
    await page.waitForFunction(()=>window.READY===true,null,{timeout:30000});
    if(errors.length)throw Error(errors[0]);
    const marks=[.1,.5,.9].map(p=>Math.floor(p*frames));
    const src=[];
    ff=spawn('ffmpeg',['-y','-v','error','-framerate','30','-f','image2pipe','-i','-',
      '-vf','scale='+width+':'+height+':flags=lanczos,setsar=1','-c:v','libx264','-preset','veryfast',
      '-crf',attempt?'14':'17','-pix_fmt','yuv420p',tmp],{stdio:['pipe','ignore','inherit']});
    closed=once(ff,'close');
    ff.stdin.on('error',e=>errors.push(e.message));
    for(let n=0;n<frames;n++){
      const data=await page.evaluate(({t,physical})=>{
        window.seekTo(t);
        const canvas=physical?window.v4Canvas:window.STAGE.canvas;
        if(!canvas||canvas.width!==window.STAGE.W*(physical?1.5:1))throw Error('Raster size mismatch');
        return canvas.toDataURL('image/jpeg',.97).split(',')[1];
      },{t:n*duration/frames,physical});
      if(errors.length)throw Error(errors[0]);
      const buf=Buffer.from(data,'base64');
      if(marks.includes(n)){
        const file=base+'.'+n+'.jpg';fs.writeFileSync(file,buf);src.push(sample(file));
      }
      if(!ff.stdin.write(buf))await Promise.race([once(ff.stdin,'drain'),closed.then(()=>{throw Error('Encoder closed')})]);
    }
    ff.stdin.end();
    if((await closed)[0]!==0)throw Error('Encoding failed');
    const decoded=marks.map(k=>sample(tmp,k/30));
    const sharpness=decoded.map(detail);
    const compressionError=decoded.map((b,i)=>delta(b,src[i]));
    const motion=Math.max(delta(decoded[0],decoded[1]),delta(decoded[1],decoded[2]));
    const referenceError=spec.visualReference?delta(decoded[1],sample(spec.visualReference)):null;
    // Scene layouts differ. Compare detail to the original and pixel error only
    // to a shot-specific reference, never to a different subject.
    const demoDetail=spec.demoFrame?detail(sample(spec.demoFrame)):null;
    const relativeDetail=demoDetail?sharpness[1]/demoDetail:null;
    const retention=sharpness.map((v,i)=>v/Math.max(.001,detail(src[i])));
    if((physical && (!demoDetail || (spec.model==='Maritime' && relativeDetail<.15)))||
        Math.min(...retention)<.82||Math.min(...sharpness)<.8||Math.max(...compressionError)>10||motion<.025||referenceError>45)
      throw Error('Review sharpness, reference or motion '+JSON.stringify({sharpness,motion,compressionError,referenceError}));
    fs.renameSync(tmp,base+'.mp4');
    fs.writeFileSync(base+'.qa.json',JSON.stringify({frames,attempts:attempt+1,demoDetail,relativeDetail,retention,sharpness,motion,compressionError,referenceError,
      course:!physical&&spec.mapPurpose!=='location',width,height},null,2));
  }finally{
    if(ff&&ff.exitCode===null)ff.kill();
    await page.close();
  }
}
try{
  if(frames<4)throw Error('Visual shot needs at least four frames');
  browser=await launchHeadlessBrowser();
  for(let attempt=0;attempt<2;attempt++){
    try{await render(attempt);break}
    catch(e){if(attempt)throw e;console.warn('Revising shot:',e.message)}
  }
}finally{
  if(browser)await browser.close();
  await server.close();
  fs.rmSync(tmp,{force:true});
}
