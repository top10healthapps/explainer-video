import fs from 'node:fs';
import path from 'node:path';

const catalog=JSON.parse(fs.readFileSync(new URL('catalog.json',import.meta.url)));
const root=process.argv[2];
function store(dir,file,data){
  const at=path.join(root,dir);
  fs.mkdirSync(at,{recursive:true});
  const target=path.join(at,file);
  if(!fs.existsSync(target))fs.writeFileSync(target,JSON.stringify(data,null,2),{flag:'wx'});
}
store('Lighting','presets-v4.json',{
  day:[0xffefda,3.32,1.12,1.055,0xd5e6ef],dawn:[0xffbe91,2.6,1.0,1,0xf1d9cd],
  sunset:[0xff9d56,2.75,.81,.93,0xefbea0],night:[0xbad5ff,.65,.45,.54,0x142137]
});
store('Materials','presets-v4.json',{
  steel:[0x778798,.36,.68],concrete:[0xb2b5af,.87,0],wood:[0xa77448,.86,0],
  glass:[0x245371,.16,.35],asphalt:[0x384251,.93,0],plastic:[0xe6edf2,.42,.03],
  red:[0xca392b,.54,.24],gold:[0xffae19,.47,.23],green:[0x46816a,.85,0],
  black:[0x122031,.82,.04],ocean:[0x00758e,.18,.1],river:[0x2e7480,.29,.05],lake:[0x34897f,.22,.05]
});
for(const [name,[style,pattern,material]] of Object.entries(catalog)){
  const parts=[];
  function box(mat,x,y,z,w,h,d,group='base',angle=0){
    parts.push(['box',mat,x,y,z,w,h,d,group,angle]);
  }
  function round(mat,x,y,z,w,h,d,group='base',type='sphere'){
    parts.push([type,mat,x,y,z,w,h,d,group,0]);
  }
  const floor=(mat='concrete')=>box(mat,0,-.12,0,46,.24,40);
  const water=['Maritime','Infrastructure','Natural-Terrain'].includes(name);
  if(!water)floor(['Aviation','Urban','Vehicles'].includes(name)?'asphalt':'concrete');
  if(name==='Maritime')parts.push(['reference-ship']);
  if(name==='Vehicles'||name==='Urban'){
    for(let x=-12;x<=12;x+=1.1)box('plastic',x,.014,.7,.56,.02,.04);
    box('steel',0,.48,0,4.5,.2,1.15,'move');
    box('gold',-.68,1.25,0,3.12,1.4,1.23,'move');
    for(let j=-14;j<=14;j++)box('gold',-.68+j*.10,1.25,0,.041,1.34,1.27,'move');
    box('plastic',1.62,1,0,1.17,1.2,1.18,'move');
    box('glass',1.78,1.28,0,.9,.44,1.2,'move');
    box('steel',2.25,.54,0,.13,.19,1.22,'move');
    for(const x of [-1.89,-1.14,.86,1.85])for(const z of [-.56,.56]){
      round('black',x,.33,z,.66,.66,.22,'move','wheel');
      round('steel',x,.33,z,.34,.34,.24,'move','wheel');
    }
    if(name==='Urban')for(let j=-4;j<=4;j++){
      const h=3+(j+4)%4;
      box(j%2?'wood':'concrete',j*2.5,h/2,-3.55,2.48,h,2.9);
      for(let k=.6;k<h;k+=.95)for(const x of [-.7,0,.7])
        box('glass',j*2.5+x,k,-2.08,.44,.62,.09);
    }
  }
  if(name==='Aviation'){
    for(let j=-12;j<13;j+=2)box('plastic',j,.016,0,.94,.018,.12);
    round('plastic',0,1,0,6.4,.82,.82,'move');
    round('glass',2.48,1.13,0,.72,.4,.65,'move');
    box('plastic',-.22,1,0,1,.105,6.4,'move');
    box('plastic',-2.46,1.16,0,.63,.09,2.4,'move');
    box('red',-2.5,1.51,0,.73,1.15,.1,'move',.28);
    for(const z of [-1.4,1.4])round('steel',.3,.74,z,1.26,.5,.5,'move');
    for(let j=-7;j<8;j++)for(const z of [-.39,.39])round('glass',j*.21,1.05,z,.1,.13,.075,'move');
    for(const x of [-.58,1.98]){box('steel',x,.46,0,.06,.54,.08,'move');round('black',x,.16,0,.32,.32,.35,'move','wheel');}
  }
  if(name==='Railway'){
    for(let j=-32;j<=32;j++)box('wood',j*.33,.06,0,.17,.12,1.65);
    for(const z of [-.52,.52])box('steel',0,.17,z,22,.1,.07);
    for(let j=-2;j<=2;j++){
      const x=j*3.52;
      box('black',x,.6,0,3.46,.15,1.28,'move');
      box(j%2?'red':'plastic',x,1.3,0,3.29,1.22,1.29,'move');
      for(let k=-7;k<=7;k++)box('steel',x+k*.212,1.3,0,.034,1.21,1.32,'move');
      for(const u of [-1.4,-.92,.92,1.4])round('steel',x+u,.4,0,.38,.38,1.16,'move','wheel');
    }
  }
  if(name==='Energy'){
    round('plastic',0,2,0,.32,4,.32,'base','tower');
    box('steel',0,4,0,.48,.46,.95);
    round('red',0,0,0,.48,.48,.43,'spin');
    for(let i=0;i<3;i++){
      const a=i*Math.PI*2/3;
      box('plastic',1.39*Math.cos(a),1.39*Math.sin(a),0,2.65,.17,.095,'spin',a);
      box('red',2.67*Math.cos(a),2.67*Math.sin(a),0,.22,.17,.1,'spin',a);
    }
  }
  if(name==='Industrial'||name==='Warehouse'){
    for(const z of [-.64,.64]){
      box('steel',0,.86,z,8,.17,.13);
      for(let x=-3;x<=3;x+=2)box('steel',x,.4,z,.13,.8,.14);
    }
    for(let j=-16;j<=16;j++)round('steel',j*.245,.87,0,.21,.21,1.22,'base','wheel');
    for(let j=-1;j<=1;j++){
      box('wood',1.41*j,1.4,0,1.02,.84,1.02,'move');
      box('gold',1.41*j,1.405,0,.1,.855,1.03,'move');
    }
    if(name==='Industrial'){
      for(const z of [-.84,.84])box('red',0,1.28,z,.37,2.56,.25);
      box('red',0,2.53,0,.55,.24,1.84);box('black',0,2.31,0,.3,.2,.46);
    }else for(let j=-3;j<=3;j++){
      box('steel',j*1.5,1.85,-2.2,.12,3.7,.14);
      if(j<3)for(let k=0;k<3;k++){
        box('gold',j*1.5+.75,k*1.2+.16,-2.5,1.5,.13,1.1);
        box('wood',j*1.5+.75,k*1.2+.65,-2.5,1.21,.86,.91);
      }
    }
  }
  if(name==='Infrastructure'){
    box('asphalt',0,2.7,0,21,.3,1.9);
    for(let j=-9;j<=9;j++)box('plastic',j,2.86,0,.44,.02,.04);
    for(const x of [-4,4]){
      box('concrete',x,1.23,0,.68,3,2.63);
      for(const z of [-.86,.86])box('red',x,3.65,z,.24,4.6,.24);
      box('red',x,5.69,0,.22,.24,1.84);
      for(let j=-4;j<=4;j++)if(j)for(const z of [-.86,.86]){
        const dx=j*.84;
        box('steel',x+dx/2,4.22,z,Math.hypot(dx,2.82),.046,.046,'base',Math.atan2(-2.82,dx));
      }
    }
  }
  if(name==='Natural-Terrain')parts.push(['reference-terrain']);
  store(name,'model-v4.json',{name,style,pattern,material,water,parts});
}
store('','catalog-v4.json',catalog);
