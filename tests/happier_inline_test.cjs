const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const script = fs.readFileSync(require('node:path').join(__dirname,'../scripts/happier_panel.js'),'utf8').split('// Present the managed session')[0];
const calls = [], nodes = new Map();
let interval;
const node = () => ({
  style:{setProperty(){},removeProperty(){}}, setAttribute(){},removeAttribute(){},
  getAttribute(){return 'message'},getClientRects(){return [1]},replaceChildren(){},
  addEventListener(){},remove(){},set innerHTML(v){this.html=v},
  querySelector(k){if(!nodes.has(k))nodes.set(k,node());return nodes.get(k)}
});
const native=node(), host=node();
native.parentNode={insertBefore(){}};
host.attachShadow=()=>node();
const info={available:true,managed:true,project:'auditorias',busy:false,
  profiles:{local:{model:'qwen',provider:'ollama'}},
  chat:{lead:'local',pending:'revisa',pending_mode:'chat',paused:{},log:[]}};
const context={location:{origin:'http://happier.localhost',pathname:'/session/cmy4nqurt00savczobh41pku6'},
  document:{querySelector:()=>null,querySelectorAll:s=>s.startsWith('textarea')?[native]:[],createElement:()=>host},
  self:1,top:1,Option:function(t,v){this.value=v},AbortSignal, setInterval:f=>{interval=f},
  fetch:async (_url,options)=>{
    const body=JSON.parse(options.body);calls.push(body.op);
    return {ok:true,json:async()=>body.op==='native'&&calls.length===1?{available:true,managed:false}:info};
  }};
vm.runInNewContext(script,context);
setTimeout(async()=>{
  assert.deepEqual(calls.slice(0,2),['native','attach']);
  assert.equal(nodes.get('#recovery').hidden,false);
  assert.equal(nodes.get('#retry').hidden,false);
  assert(!host.html?.includes('Equipo'));
  await interval();
  assert.equal(calls.filter(x=>x==='attach').length,1);
  console.log('PASS: autoactivación, recuperación y sesión única');
},20);
