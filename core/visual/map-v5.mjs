// All layers, including anchors, share one camera. Text stays in screen space.
export function mapV5({ctx:c,W,H,safe},t,s,img,attempt){
  const mode=s.mapMode, o=s.overlays, f=Math.max(0,Math.min(1,t/(s.end-s.start)));
  const zoom=1+(mode==='topographic' ? .145 : .055)*f*f*(3-2*f);
  const xy=([x,y])=>[W*(.5+zoom*(x-.5)),H*(.5+zoom*(y-.5))];
  const p=(s.routePoints || [s.locationPoint]).map(xy);

  const gold='#ffcf55', teal='#45efcc', white='#fff';
  const colors={existing:gold,proposed:'#ff90bf',rail:white,water:'#54dfff'};
  c.save();
  c.drawImage(img,...xy([0,0]),W*zoom,H*zoom);
  c.fillStyle=mode==='urban'?'#00102535':'#00102548';c.fillRect(0,0,W,H);
  function line(path,color,width=6,dash=[],fill=null){
    c.save();c.beginPath();c.moveTo(...path[0]);
    for(const pt of path.slice(1)) c.lineTo(...pt);
    if(fill){c.closePath();c.fillStyle=fill;c.fill()}
    c.strokeStyle=c.shadowColor=color;c.shadowBlur=width*2;c.lineJoin=c.lineCap='round';
    c.lineWidth=width;c.setLineDash(dash);c.stroke();c.restore();
  }
  function dot([x,y],r){
    c.save();c.shadowBlur=22;c.shadowColor=c.fillStyle=white;
    c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();c.restore();
  }
  const legend=[];
  if(o.boundary.length) line(o.boundary.map(xy),teal,5,[],'#00dc752c');
  if(mode==='comparison'){
    line(o.alternative.map(xy),teal,6,[14,10]);
    legend.push([teal,'Alternative'],[gold,'Main']);
  }
  if(p.length>1){
    const lens=p.slice(1).map(([x,y],i)=>Math.hypot(x-p[i][0],y-p[i][1]));
    const total=lens.reduce((a,b)=>a+b);
    if(!total) throw Error('Empty route');
    let dist=total*Math.min(1,Math.max(0,(f-.06)/.85)), pos=p[0];
    for(const [i,len] of lens.entries()){
      const k=s.sections?.[i], col=colors[k]||gold;
      const dash=k==='proposed'?[14,12]:k==='rail'?[3,10]:[];
      const times=s.routeTimes;
      const u=times?(t-times[i])/(times[i+1]-times[i]):dist/len;
      if(len && u>=0) pos=p[i].map((v,j)=>v+(p[i+1][j]-v)*Math.min(u,1));
      line([p[i],p[i+1]],col,6,dash);
      dist-=len;
    }
    if(s.sections) for(const k of new Set(s.sections)) legend.push([colors[k],k]);
    dot(pos,12);
  }
  const labels=[[p[0],p.length===1?s.spotlightTarget:s.origin]];
  if(p.length>1) labels.push([p.at(-1),s.destination]);
  for(const [pt,name] of o.sites) labels.push([xy(pt),name]);
  c.font=(attempt?'28':'34')+'px Arial';c.textAlign='center';c.textBaseline='middle';
  const boxes=[];
  const traces=[p,o.alternative.map(xy)];
  function intersects(a,b,w){
    return traces.some(path=>path.slice(1).some(([x,y],i)=>{
      const [u,v]=path[i];
      const steps=Math.ceil(Math.hypot(x-u,y-v)/12)||1;
      for(let j=0;j<=steps;j++){
        if(Math.abs(u+(x-u)*j/steps-a)<w+10 && Math.abs(v+(y-v)*j/steps-b)<44)return true;
      }
      return false;
    }));
  }
  c.fillStyle=white;
  for(const [[x,y],label] of labels){
    const w=c.measureText(label).width/2+22;
    const anchor=[[0,-94],[0,94],[w+52,0],[-w-52,0],[0,165],[0,-165]]
      .map(([dx,dy])=>[x+dx,y+dy]).find(([a,b])=>a-w>=safe.left&&a+w<=safe.right&&
        b-33>=safe.top&&b+33<=safe.bottom-62&&!intersects(a,b,w)&&!boxes.some(([u,v,r])=>Math.abs(u-a)<r+w+8&&Math.abs(v-b)<76));
    if(!anchor) throw Error('Reframe overlapping labels');
    const [a,b]=anchor;boxes.push([a,b,w]);line([[x,y],[a,b]],white,2);
    dot([x,y],p.length===1?10+2*Math.sin(t*3):9);
    c.beginPath();c.roundRect(a-w,b-33,w*2,66,16);
    c.fillStyle='#061728ed';c.fill();c.strokeStyle='#cddde5';c.stroke();
    c.fillStyle=white;c.fillText(label,a,b);
  }
  c.textAlign='left';c.font='24px Arial';
  let x=safe.left;
  for(const [col,label] of legend){
    line([[x,safe.bottom-28],[x+36,safe.bottom-28]],col);
    c.fillText(label,x+50,safe.bottom-28);x+=c.measureText(label).width+78;
  }
  if(p.length>1&&s.routeType!=='verified') c.fillText('Schematic route',safe.left,safe.bottom+6);
  c.restore();
}
