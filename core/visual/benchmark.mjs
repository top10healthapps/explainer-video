// Sample the installed reference with the same browser used for production.
import fs from 'node:fs';
import {launchHeadlessBrowser} from '../render/browser.mjs';
import {startStaticServer} from '../render/server.mjs';

const [target,aspect]=process.argv.slice(2);
const server=await startStaticServer();
let browser;
try{
  browser=await launchHeadlessBrowser();
  const page=await browser.newPage();
  await page.goto(server.baseUrl+'/styles/spotlight-map-flyover/demo/index.html?capture=1&aspect='+aspect);
  await page.waitForFunction(()=>window.READY===true);
  const image=await page.evaluate(()=>{
    window.seekTo(2.15);
    return window.STAGE.canvas.toDataURL('image/png').split(',')[1];
  });
  const temp=target+'.'+process.pid;
  fs.writeFileSync(temp,Buffer.from(image,'base64'));
  fs.renameSync(temp,target);
}finally{
  if(browser)await browser.close();
  await server.close();
}
