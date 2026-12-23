import fs from 'node:fs';
import {referenceScene} from '../../styles/spotlight-map-flyover-wendover-productions-30min/templates/reference-scene.mjs';

const literal = value => JSON.stringify(value).replaceAll('<','\\u003c');

function buildModel(spec, THREE, group, mesh, paint, daylight, sea, ship, freight, headland) {
  const {asset, materials}=spec;
  const nodes={base:group(daylight),spin:group(daylight),move:group(daylight)};
  const props={};
  for (const [key,[color,roughness,metalness]] of Object.entries(materials))
    props[key]=paint(color,{roughness,metalness});
  for(const [shape,mat,x,y,z,w,h,d,node,angle] of asset.parts){
    if(shape.startsWith('reference-'))continue;
    const geo=shape==='box'?new THREE.BoxGeometry(w,h,d):
      shape==='tower'?new THREE.CylinderGeometry(w*.33,w*.65,h,28):
      shape==='wheel'?new THREE.CylinderGeometry(w/2,w/2,d,24):
      new THREE.SphereGeometry(.5,36,24).scale(w,h,d);
    const obj=mesh(nodes[node],geo,props[mat]);
    obj.position.set(x,y,z);
    obj.rotation.z=angle;
    if(shape==='wheel')obj.rotation.x=Math.PI/2;
  }
  if(asset.name==='Energy'){
    // Layered fields and windbreaks behind the rotor, with a clear horizon.
    for(let i=0;i<18;i++){
      const ground=mesh(nodes.base,new THREE.BoxGeometry(44,.04,1.3),
        paint([0x576e34,0x819347,0xa99852,0x74874a][i%4]));
      ground.position.set(0,.01,-21+i*1.30);
    }
    for(let j=0;j<31;j++){
      const hill=mesh(nodes.base,new THREE.SphereGeometry(1,24,16),paint(j%2?0x3d684d:0x627756));
      hill.position.set(j*1.45-23,-.48,-11-Math.cos(j)*3);
      hill.scale.set(4,1.6+Math.cos(j*.71),4);
    }
  }
  // Add secondary detail without changing the dimensions of the moving subject.
  const part=(parent,key,x,y,z,w,h,d)=>{
    const obj=mesh(parent,new THREE.BoxGeometry(w,h,d),props[key]);
    obj.position.set(x,y,z);
    return obj;
  };
  const {base,move}=nodes;
  if(['Railway','Urban','Vehicles','Aviation'].includes(asset.name)){
    for(let j=-10;j<=10;j++){
      const y=1.1+Math.sin(13*j)*.63;
      part(base,j%3?'concrete':'steel',j*2,y/2,-9,1.94,y,2);
      part(base,'glass',j*2,y*.7,-7.96,1.72,.16,.1);
      if(asset.name==='Vehicles'||asset.name==='Railway'){
        part(base,'steel',j*1.7,.33,-1.56,.065,.66,.065);
        part(base,'steel',j*1.7,.52,-1.56,1.7,.12,.038);
      }
    }
  }
  if(asset.name==='Aviation'){
    for(let j=-8;j<=8;j++)for(const sign of [-1,1]){
      part(base,'plastic',j*1.6,.014,sign*3.9,1.6,.015,.07);
      part(base,'gold',j*1.6,.06,sign*4.07,.08,.095,.08);
    }
    part(base,'steel',-4,1.85,-7,.74,3.7,.74);
    part(base,'glass',-4,3.76,-7,1.37,.54,1.37);
    part(base,'plastic',-4,4.1,-7,1.64,.14,1.64);
    for(const side of [-1,1]){
      part(move,'red',-.22,1,side*3.16,1,.13,.13);
      const intake=mesh(move,new THREE.CylinderGeometry(.17,.17,.25,32),props.black);
      intake.rotation.z=Math.PI/2;
      intake.position.set(.86,.74,side*1.4);
    }
  }
  if(['Vehicles','Urban'].includes(asset.name)){
    for(const side of [-1,1]){
      part(move,'plastic',2.2,.79,side*.42,.06,.13,.23);
      part(move,'black',1.96,1.32,side*.674,.1,.19,.13);
      part(move,'red',-2.26,.57,side*.46,.055,.13,.17);
      for(const x of [-2.14,.79])part(move,'steel',x,1.26,side*.66,.042,1.4,.03);
    }
    part(move,'black',2.2,.93,0,.052,.19,.62);
    for(let j=-4;j<=4;j++)part(move,'steel',2.23,.93,j*.068,.02,.17,.022);
  }
  if(['Warehouse','Industrial'].includes(asset.name)){
    for(const z of [-1.21,1.21])
      for(let j=-6;j<=6;j++)part(base,'gold',j*.89,.015,z,.55,.014,.063);
    for(let j=-7;j<=7;j++){
      part(base,'steel',j*1.5,2.8,-6,.095,5.6,.095);
      part(base,'glass',j*1.5,3.86,-6.16,1.45,1.32,.08);
      part(base,'concrete',j*1.5,1.55,-6.16,1.5,3.12,.1);
      part(base,'steel',j*1.5,5.3,0,.11,.2,14);
    }
    for(let j=-1;j<=1;j++){
      part(move,'plastic',j*1.41-.28,1.37,.514,.33,.24,.009);
      for(let a=0;a<7;a++)part(move,'black',j*1.41-.4+a*.04,1.37,.522,.016,.134,.007);
    }
  }
  if(asset.name==='Infrastructure'){
    for(const x of [-12,12]){
      part(base,'concrete',x,1.31,0,4,2.58,2.05);
      for(let j=-6;j<=6;j++){
        const y=1.7+1.3*Math.sin(17*j);
        part(base,'steel',x,y/2,-4+j*2,3.1,y,1.88);
      }
    }
    for(const z of [-.89,.89])part(base,'steel',0,2.96,z,21,.13,.08);
  }
  nodes.spin.position.set(0,4,.55);
  const sailing=asset.name==='Maritime';
  ship.visible=freight.visible=sailing;
  sea.visible=asset.water;
  headland.visible=asset.name==='Natural-Terrain';
  if(!sailing){
    sea.material.uniforms.sailing.value=0;
    sea.material.uniforms.hull.value.set(800,800,0);
    sea.material.fragmentShader=sea.material.fragmentShader
      .replace('sea*=1.-.57*max(dock,barge)*(1.-sailing);',
        asset.name==='Infrastructure'?'sea*=.58+.42*smoothstep(.3,.75,max(abs(abs(q.x)-4.),abs(q.y)-1.1));':'')
      .replace('float haze=', 'sea=mix(sea,vec3(.042,.21,.28),.37);float haze=');
  }
  return nodes;
}

function physical(spec,attempt){
  const cfg={...spec,environmentFile:undefined,visualReference:undefined};
  let setup='const cfgV4='+literal(cfg)+';const geoV4=('+buildModel.toString()+')(cfgV4,THREE,group,mesh,paint,daylight,sea,ship,freight,headland);';
  if(spec.environmentFile){
    const data=fs.readFileSync(spec.environmentFile).toString('base64');
    setup+="const {RGBELoader}=await import('/node_modules/three/examples/jsm/loaders/RGBELoader.js'); const envV4=await new RGBELoader().loadAsync('data:application/octet-stream;base64,"+data+"');envV4.mapping=THREE.EquirectangularReflectionMapping;scene.environment=envV4;";
  }
  const frame=`
    const u=Math.min(1,t/${spec.end-spec.start}), q=u*u*(3-2*u);
    const [color,power,fill,exposure,fog]=cfgV4.lights[cfgV4.lighting];
    const name=cfgV4.model, mode=cfgV4.camera;
    const shift=(q-.5)*(name==='Industrial'||name==='Warehouse'?3:5);
    const centers={Energy:3.4,Infrastructure:2.7,Urban:1.55,'Natural-Terrain':1};
    const distances={Energy:13,Infrastructure:23,Urban:10,Aviation:12,Maritime:15,'Natural-Terrain':17};
    const center=V(mode==='track'?shift*.62:0,centers[name]??1,name==='Natural-Terrain'?-9:0);
    const distance=(distances[name]??10)*(st.isPortrait?1.46:1)*(mode==='approach'?1.24-.38*q:1)*${attempt?1.12:1};
    if(name==='Maritime')coastalShot(4.15*q,st,false);
    geoV4.move.position.x=shift;
    if(name==='Aviation' && /take.?off|lift.?off|cất cánh/i.test(cfgV4.text)){
      geoV4.move.rotation.z=.15*q;
      geoV4.move.position.y=q*q*1.7;
    }
    geoV4.spin.rotation.z=t*1.55;
    aim(st,center,mode==='orbit'?.91-1.34*q:.44-.41*q,mode==='overhead'?1.34-.21*q:name==='Energy'?.09+.14*q:.31+.16*q,distance,36);
    sun.color.set(color);sun.intensity=power;hemi.intensity=fill;
    renderer.toneMappingExposure=exposure;
    if(cfgV4.lighting!=='day')sun.position.set(cfgV4.lighting==='sunset'?-8:8,3,6);
    scene.fog.color.set(fog);
    if(cfgV4.weather==='fog'){scene.fog.near=distance*.64;scene.fog.far=distance*2.05;}
    if(cfgV4.weather==='rain')scene.fog.far=distance*1.7;
  `;
  // Render the actual WebGL buffer at 1.5x, not a magnified screenshot.
  const html=referenceScene({title:spec.model,duration:spec.end-spec.start,setup,frame});
  const call='world.renderToStage({ctx:st.ctx,width:st.W,height:st.H}';
  if(!html.includes(call))throw Error('Reference renderer changed');
  return html.replace(call,`
    const out=window.v4Canvas??=document.createElement('canvas');
    if(out.width!==st.W*1.5){out.width=st.W*1.5;out.height=st.H*1.5;}
    world.renderToStage({ctx:out.getContext('2d'),width:out.width,height:out.height}`)
    .replace(/\}\);\s*<\/script>/,`
      const ctx4=out.getContext('2d');
      if(cfgV4.lighting!=='day'){
        ctx4.fillStyle=cfgV4.lighting==='night'?'rgba(4,15,47,.55)':'rgba(247,133,69,.13)';
        ctx4.fillRect(0,0,out.width,out.height);
      }
      if(cfgV4.weather==='rain'){
        ctx4.strokeStyle='rgba(210,232,252,.29)';ctx4.beginPath();
        for(let j=0;j<850;j++){const x=(j*871+out.width-t*32)%out.width,y=(j*347+t*660)%out.height;ctx4.moveTo(x,y);ctx4.lineTo(x-2,y+24);}
        ctx4.stroke();
      }
      st.ctx.drawImage(out,0,0,st.W,st.H);
    });
    </script>`);
}

function mapFrame(st,t,spec,relief,drawCourse,attempt){
  const {ctx:c,W,H,safe}=st;
  const dur=spec.end-spec.start;
  if(relief.width<W||relief.height<H||Math.abs(relief.width/relief.height-W/H)>.005)
    throw Error('Terrain must match aspect and meet native resolution');
  if(spec.mapMode) return mapV5(st,t,spec,relief,attempt);
  c.drawImage(relief,0,0,W,H);
  const pts=spec.kind==='map'&&spec.mapPurpose==='location'?[spec.locationPoint]:spec.routePoints;
  const labels=pts.length===1?[spec.spotlightTarget]:[spec.origin,spec.destination];
  const pixel=pts.map(([x,y])=>[x*W,y*H]);
  let progress=Math.min(1,Math.max(0,(t/dur-.08)/.79));
  if(pts.length>1){
    const times=spec.routeTimes;
    if(times){
      const d=pixel.slice(1).map(([x,y],i)=>Math.hypot(x-pixel[i][0],y-pixel[i][1]));
      const traveled=d.reduce((v,length,i)=>v+length*Math.min(1,Math.max(0,(t-times[i])/(times[i+1]-times[i]))),0);
      progress=traveled/d.reduce((a,b)=>a+b);
    }
    drawCourse(c,spec,W,H,progress,Boolean(times));
  }else{
    const [x,y]=pixel[0];
    const r=65+14*Math.sin(t*3);
    const glow=c.createRadialGradient(x,y,0,x,y,2*r);
    glow.addColorStop(0,'#ffbb42');glow.addColorStop(1,'#ffbb4200');
    c.fillStyle=glow;c.fillRect(x-2*r,y-2*r,4*r,4*r);
    c.strokeStyle='#ffce47';c.lineWidth=5;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.stroke();
  }
  const rects=[];
  const samples=[];
  for(let j=1;j<pixel.length;j++)for(let step=0;step<=100;step++)
    samples.push(pixel[j].map((v,i)=>pixel[j-1][i]+(v-pixel[j-1][i])*step/100));
  c.font='900 '+(attempt?30:38)+'px Arial';c.textAlign='center';c.textBaseline='middle';
  for(const [i,label] of labels.entries()){
    const [x,y]=i?pixel.at(-1):pixel[0], w=c.measureText(label).width/2+20;
    const options=[[0,-87],[0,87],[w+50,0],[-w-50,0],[w+35,-84],[-w-35,84],[w+35,84],[-w-35,-84],[0,155],[0,-155]];
    const position=options.map(([dx,dy])=>[x+dx,y+dy]).find(([a,b])=>
      a-w>=safe.left&&a+w<=safe.right&&b-34>=safe.top&&b+34<=safe.bottom&&
      !rects.some(([l,m,n])=>Math.abs(a-l)<n+w+10&&Math.abs(b-m)<78)&&
      !samples.some(([u,v])=>Math.abs(a-u)<w+20&&Math.abs(b-v)<54));
    if(!position)throw Error('Reframe labels or shorten place names');
    const [a,b]=position;rects.push([a,b,w]);
    c.fillStyle='#071626';c.fillRect(a-w,b-34,2*w,68);c.fillStyle='#fff';c.fillText(label,a,b);
  }
  c.textAlign='left';c.font='bold 23px Arial';c.fillStyle='#ffdf88';
  c.fillText(pts.length===1?'LOCATION':'SCHEMATIC ROUTE',safe.left,H-40);
}

export function scene(spec,attempt){
  if(spec.kind==='simulation')return physical(spec,attempt);
  const img=fs.readFileSync(spec.terrainFile).toString('base64');
  const cfg={...spec,terrainFile:undefined,visualReference:undefined};
  return `<!doctype html><body><script type="module">
  import { ExplainerStage } from '/core/runtime/stage.js';
  import { mapV5 } from "/core/visual/map-v5.mjs";
  import { drawCourse } from '/styles/spotlight-map-flyover-wendover-productions-30min/templates/course.mjs';
  const relief=new Image();relief.src='data:image/png;base64,${img}';await relief.decode();
  const stage=new ExplainerStage({id:'visual-v4-map',title:'Route',duration:${spec.end-spec.start},fps:30,chapters:[],events:[]});
  stage.start((t,st)=>(${mapFrame.toString()})(st,t,${literal(cfg)},relief,drawCourse,${attempt}));
  </script></body>`;
}
