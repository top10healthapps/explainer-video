import { readFileSync } from 'node:fs';

// Trusted project code executes in the same module as the original lighting and sea.
export function referenceScene({title, duration, setup = '', frame, chapters = []}) {
  if (!title || !(Number.isFinite(duration) && duration > 0) || !frame?.trim())
    throw new Error('A title, duration and deterministic frame function body are required');
  const source = readFileSync(new URL('../../spotlight-map-flyover/demo/index.html', import.meta.url), 'utf8');
  const a = source.indexOf('const stage =');
  const b = source.indexOf('const world =', a);
  const c = source.indexOf('stage.start(', b);
  if (!(a > 0 && b > a && c > b)) throw new Error('Review changes in the original demo');
  const metadata = JSON.stringify({id:'spotlight-map-flyover-wendover-productions-30min',
    title, duration, fps:30, chapters, events:[]}).replaceAll('<', '\\u003c');
  const preamble = source.slice(0,a).replace(/<title>.*?<\/title>/, '<title>Documentary scene</title>');
  return preamble + 'const stage = new ExplainerStage(' + metadata + ');\n' +
    source.slice(b,c) + `
    renderer.shadowMap.enabled = true;
    chart.visible = headland.visible = terminal.visible = false;
    daylight.visible = true;
    ${setup}
    stage.start((t, st) => {
      clock.value = t;
      sunlight(true, ship.position);
      ${frame}
      world.renderToStage({ctx:st.ctx,width:st.W,height:st.H}, {bgTop:'#68a1ca',bgBottom:'#fcf3dc'});
    });
    </script></body></html>`;
}
