(() => {
  if (location.origin !== 'http://happier.localhost' || self !== top || document.getElementById('happier-team-panel')) return;
  const host = document.createElement('div');
  host.id = 'happier-team-panel';
  document.body.append(host);
  const root = host.attachShadow({mode: 'open'});
  root.innerHTML = `
  <style>
    :host{color-scheme:light dark;--bg:#fff;--ink:#22232d;--quiet:#646879;--edge:#dedfe7;--soft:#f4f5f9;--tint:#eeedff;--accent:#5046bf;--button:#564ac9;--good:#097761;--warn:#98500b;font:14px/1.5 'Segoe UI',system-ui,sans-serif;letter-spacing:normal;color:var(--ink)}
    @media(prefers-color-scheme:dark){:host{--bg:#19191e;--ink:#f0f0f5;--edge:#363640;--quiet:#b2b2c1;--soft:#222229;--tint:#302d50;--accent:#b9afff;--button:#675adc;--good:#75dfc1;--warn:#ffbf77}}
    *{box-sizing:border-box}button,select,input,textarea{font:inherit;color:inherit;min-width:0;border:1px solid var(--edge);border-radius:9px;background:var(--bg);padding:9px 12px}
    button,select{cursor:pointer}button:hover{background:var(--tint)}:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
    button:disabled,select:disabled{opacity:.48;cursor:default}
    button{font-weight:600}button.primary{background:var(--button);color:white;border-color:transparent}button.primary:hover{filter:brightness(1.12)}
    #launcher{max-width:min(300px,80vw);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;position:fixed;right:22px;bottom:87px;z-index:2147483000;box-shadow:0 3px 16px #14132625;border-radius:22px;padding:10px 18px}
    dialog{background:var(--bg);border:1px solid var(--edge);border-radius:18px;padding:0;color:var(--ink);width:min(1100px,96vw);height:min(810px,94dvh);overflow:hidden;box-shadow:0 20px 60px #0004}
    dialog::backdrop{background:#10102177;backdrop-filter:blur(4px)}
    dialog[open]{display:flex;flex-direction:column}
    header,footer,.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
    header{padding:13px 19px;border-bottom:1px solid var(--edge)}h2,h3,p{margin:0}h2{font-size:17px}h3{font-size:14px}
    header select{max-width:32%}#project{font-weight:650;color:var(--accent)}#list{flex:1}header #start{margin-left:auto}header strong{color:var(--accent)}
    main{flex:1;display:grid;grid-template-columns:minmax(0,1fr) 298px;min-height:0}
    article,aside{min-height:0;overflow:auto;padding:20px}article{scrollbar-gutter:stable}
    aside{background:var(--soft);border-left:1px solid var(--edge);font-size:13px}aside section{margin-bottom:20px}
    aside button{padding:6px 9px;font-size:12px}
    aside select,aside input[type=text]{width:100%;margin:8px 0}
    small,.sub,.sys{color:var(--quiet);font-size:12px}
    .sys{margin:10px 0;white-space:pre-wrap;overflow-wrap:anywhere}
    .msg{border-bottom:1px solid var(--edge);padding:13px 0}
    .msg b{color:var(--accent)}.msg p{margin-top:5px;white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px;line-height:1.65}
    .mine{background:var(--tint);padding:12px 16px;border-radius:14px;margin:10px 0 8px 10%;border:0}
    .tile{padding:10px 0;border-top:1px solid var(--edge);overflow-wrap:anywhere}
    .tile .row{margin-top:5px}.ok{color:var(--good)}.warn{color:var(--warn)}
    footer{padding:12px 17px;border-top:1px solid var(--edge)}
    footer textarea{flex:1;resize:vertical;min-height:46px;max-height:140px}
    #new{padding:26px;overflow:auto;width:min(520px,100%);margin:auto}
    #new label{display:block;font-weight:600;margin:20px 0 6px}#new input,#new select{width:100%}
    #new p{color:var(--quiet);margin:6px 0 20px}
    #status{color:var(--warn);padding:0 19px;overflow-wrap:anywhere}#status:not(:empty){padding:10px 19px}
    #title{font-weight:650}.muted{color:var(--quiet)}
    [hidden]{display:none!important}a{color:var(--accent)}.split{justify-content:space-between}
    @media(max-width:700px){main{display:flex;flex-direction:column}aside{max-height:38%;border:none;border-top:1px solid var(--edge)}article{flex:1}header{gap:5px;padding:9px}header select{order:4;max-width:100%;width:100%}header button{margin-left:auto}h2{font-size:15px}#launcher{bottom:76px;right:12px}dialog{width:100%;height:100dvh;max-width:none;max-height:none;border-radius:0}footer{padding:8px}}
  </style>
  <button id="launcher" class="primary" type="button">Equipo</button>
  <dialog aria-label="Equipo de proyecto">
    <header><h2>Equipo</h2>
      <select id="project" aria-label="Proyecto"></select>
      <select id="list" aria-label="Conversación"></select>
      <button id="start">+ Nuevo chat</button><button id="close" aria-label="Cerrar panel">Cerrar</button>
    </header>
    <div id="status" role="alert"></div>
    <form id="new" hidden>
      <h2>Nueva conversación de equipo</h2>
      <p>Elige quién dirige este chat. Puedes cambiarlo después.</p>
      <label for="subject">Nombre del chat</label><input id="subject" maxlength="60" required placeholder="Ej. Liquidación de apuestas">
      <label for="initial">Coordinador inicial</label><select id="initial"></select>
      <p class="sub">Opus y Sonnet 5.6 solicitan esa versión exacta. Los perfiles automáticos usan la versión que elija Claude Code. Si caducó la sesión, ejecuta claude auth login en tu terminal.</p>
      <p>El historial y las tareas se guardan en esta PC. Al elegir un proveedor externo se le envía el contexto reciente y las tareas.</p>
      <button class="primary" id="create">Crear chat</button>
    </form>
    <main hidden>
      <article aria-label="Historial" tabindex="0"><div id="log"></div></article>
      <aside>
        <section><h3><label for="lead">Quién coordina</label></h3>
          <select id="lead"></select><div id="model" class="sub"></div>
          <div id="claudeHelp" hidden class="sub">Claude Code requiere una sesión activa. Si caduca, ejecuta claude auth login en tu terminal y reintenta.</div>
          <p><label><input type="checkbox" id="auto"> Pasar a Ollama si se agota la cuota</label></p>
          <div id="providers"></div>
          <p class="sub">La pausa afecta a todos los modelos de ese proveedor en este chat. Reactívalo cuando vuelva la cuota.</p>
          <details><summary>Ollama en esta PC</summary><p class="sub" id="ps"></p><button id="inspect">Ver modelo cargado</button></details>
        </section>
        <section><h3 id="count">Tareas</h3>
          <div id="tasks"></div>
          <form id="task"><input id="item" type="text" maxlength="330" placeholder="Añadir tarea de análisis" aria-label="Nueva tarea" required><button>Añadir tarea</button></form>
        </section>
        <details><summary>Repartir análisis</summary><p class="sub">Ejemplo: Reparto: luna=revisa duplicados; sol=propón pruebas; local=busca casos límite. Solo los participantes indicados reciben su encargo.</p></details>
        <div id="relay" class="sub"></div>
        <div id="again"></div>
        <p class="sub">Escribe aquí para mantener la coordinación. El chat nativo usa su agente propio.</p>
      </aside>
    </main>
    <footer hidden><textarea id="text" aria-label="Mensaje al coordinador" rows="2" maxlength="1500" placeholder="Mensaje al coordinador · Enter para enviar"></textarea><button id="send" class="primary">Enviar</button><p class="sub">Modo automático · El coordinador decide cuándo analizar o trabajar en código.</p></footer>
  </dialog>`;
  const $ = sel => root.querySelector(sel);
  const dialog = $('dialog');
  const labels = {opus56:'Claude Opus 5.6',sonnet56:'Claude Sonnet 5.6',director:'Dirección del proyecto',local:'Ollama',sonnet:'Sonnet · automático',opus:'Opus · automático',luna:'Codex Luna',sol:'Codex Sol',user:'Tú'};
  const provider = {claude:'Claude',codex:'Codex',ollama:'Ollama'};
  const name = a => labels[a] || a;
  const text = (sel, value) => $(sel).textContent = value;
  const el = (tag, value, cls) => {
    const node=document.createElement(tag); node.textContent=value; if(cls)node.className=cls;return node;
  };
  const button = (label,op,value,disabled=false) => {
    const b=el('button',label);b.type='button';b.disabled=disabled;b.onclick=()=>change(op,value);return b;
  };
  let project='', id='', state, waiting=false, newChat=false, signature='', serial=0;
  const drafts=new Map();
  const initialPath=()=>location.pathname.split('/session/')[1]?.split('/')[0];
  async function rpc(op,value='',lead='local',key=id,projectKey=project){
    const res=await fetch('http://127.0.0.1:18796/team',{
      method:'POST',headers:{'Content-Type':'application/json','X-Happier-Team':'1'},
      body:JSON.stringify({op,id:key,value,lead,project:projectKey}),signal:AbortSignal.timeout(105000),credentials:'omit',cache:'no-store'});
    const data=await res.json();
    if(!res.ok)throw Error(data.error||'Conector no disponible');
    return data;
  }
  function options(target, pairs, selected){
    const items=pairs.map(([val,label,blocked])=>{const option=new Option(label,val);option.disabled=!!blocked;return option});
    target.replaceChildren(...items);target.value=selected;
  }
  function render(s){
    state=s;
    project=s.project;
    options($('#project'),s.projects.map(p=>[p.id,p.name]),project);
    $('#project').disabled=waiting;
    try{sessionStorage.setItem('happier.team.project',project)}catch{}
    const c=s.chat, b=s.busy;
    $('#list').disabled=waiting;
    if(c&&!newChat){try{sessionStorage.setItem('happier.team.chat.'+project,c.id)}catch{}}
    const all=Object.entries(s.profiles).map(([k,p])=>[k,name(k)+' · '+p.model]);
    const chats=s.chats.sort((a,b)=>b.updated-a.updated);
    $('#list').hidden=!chats.length;
    options($('#list'),chats.map(x=>[x.id,x.title]),id);
    $('#new').hidden=!newChat;
    text('#launcher','Equipo · '+s.projects.find(x=>x.id===project).name);
    $('main').hidden=$('footer').hidden=newChat||!c;
    if(newChat){options($('#initial'),all,$('#initial').value||'local');return}
    if(!c)return;
    options($('#lead'),all.map(([k,v])=>[k,v,!!c.paused[s.profiles[k].provider]]),c.lead);
    $('#lead').disabled=b;
    const disabled=!!c.paused[s.profiles[c.lead].provider];
    const p=s.profiles[c.lead];
    $('#claudeHelp').hidden=p.provider!=='claude';
    text('#model',p.model+' · '+({medium:'medio',high:'alto',low:'bajo'}[p.effort]||'local')+(b?' · Respondiendo…':''));
    $('#auto').checked=c.automatic;$('#auto').disabled=b;
    const ps=$('#providers');ps.replaceChildren();
    for(let [kind,alias] of [['claude','sonnet'],['codex','sol'],['ollama','local']]){
      const row=el('div','','row split');row.style.margin='7px 0';
      alias=Object.keys(s.profiles).find(key=>s.profiles[key].provider===kind);
      if(!alias)continue;
      const off=c.paused[kind];
      row.append(el('span',provider[kind]+(off?' · en pausa':''),off?'warn':''),
        button(off?'Reactivar':'Pausar',off?'resume':'pause',off?kind:alias,b));
      ps.append(row);if(off)ps.append(el('div',off,'sub'));
    }
    text('#count','Tareas · '+c.tasks.filter(t=>t.status==='done').length+' de '+c.tasks.length+' terminadas');
    const tasks=$('#tasks');tasks.replaceChildren();
    for(const t of c.tasks){
      const card=el('div','','tile');const row=el('div','','row');
      const done=t.status==='done';
      card.append(el('b',t.id+' · '+({running:'En curso',pending:'Pendiente',done:'Terminada',interrupted:'Interrumpida'}[t.status]),done?'ok':'muted'),el('p',t.text));
      if(!done)row.append(button('Resolver '+t.id,'do',t.id,b||!!c.pending||disabled));
      row.append(button(done?'Reabrir':'Marcar terminada',done?'open':'done',t.id,b||!!c.pending));card.append(row);tasks.append(card);
    }
    $('#task button').disabled=b;
    text('#relay','Historial en Happier: '+c.sync);
    $('#again').replaceChildren();
    if(c.sync!=='al día')$('#again').append(button('Sincronizar','sync','',b));
    const box=$('article'), log=$('#log'),end=box.scrollHeight-box.clientHeight-box.scrollTop<100;
    const fresh=log.dataset.key!==id;
    if(fresh||log.childElementCount!==c.log.length){
      log.dataset.key=id;log.replaceChildren();
      for(const line of c.log){
        if(line.role==='system'){log.append(el('div',line.text,'sys'));continue}
        const row=el('div','',line.role==='user'?'msg mine':'msg');
        row.append(el('b',name(line.role)),el('small','  '+(line.models||[]).join(' · ')),el('p',line.text));log.append(row);
      }
      if(fresh||end)box.scrollTop=box.scrollHeight;
    }
    $('#send').disabled=b||!!c.pending||disabled;
    $('#text').disabled=!!c.pending&&!b;
    $('#text').placeholder=b?'Coordinando…':disabled?'Cambia de coordinador':'Escribe aquí · Enter para enviar';
    if(c.pending&&!b){
      if(c.pending_mode==='work')$('#again').append(el('p','Revisa el informe y las copias antes de repetir el trabajo.','warn'));
      else $('#again').append(button('Reintentar turno','retry','',disabled));
      $('#again').append(button('Descartar turno','cancel',''));
    }
  }
  function problem(err){text('#status',err.message==='Failed to fetch'?'El conector de equipos no responde. Comprueba que la PC esté encendida.':err.message)}
  async function openChat(next){
    if(waiting)return;
    const token=++serial;
    text('#status','');
    try{
      let chosen=project;
      if(!chosen&&!initialPath()){
        try{chosen=sessionStorage.getItem('happier.team.project')||''}catch{}
      }
      let data;
      try{data=await rpc('state','','local',!chosen&&initialPath()?initialPath():next,chosen)}
      catch(err){if(!next&&!id&&!state&&chosen)data=await rpc('state','','local','','');else throw err}
      if(token!==serial)return;
      project=data.project;
      let last='';
      try{last=sessionStorage.getItem('happier.team.chat.'+project)}catch{}
      const key=next||data.chats.find(x=>x.id===initialPath())?.id||data.chats.find(x=>x.id===last)?.id||data.chats.sort((a,b)=>b.updated-a.updated)[0]?.id;
      if(!next&&key)return openChat(key);
      drafts.set(project+'-'+id,$('#text').value);
      id=key||'';newChat=!id;signature='';$('#text').value=drafts.get(project+'-'+id)||'';$('#item').value='';
      render(data);
    }catch(e){problem(e)}
  }
  async function change(op,value='',lead='local'){
    if(waiting)return;
    waiting=true;serial++;$('#list').disabled=true;
    text('#status','');
    $('#project').disabled=true;$('#create').disabled=true;$('#send').disabled=true;
    if(op==='create')text('#status','Abriendo sesión en Happier…');
    try{
      const data=await rpc(op,value,lead);
      if((op==='send'||op==='work')&&$('#text').value===value)$('#text').value='';
      if(op==='task')$('#item').value='';
      if(op==='create'){drafts.set(project+'-'+id,$('#text').value);id=data.chat.id;newChat=false;$('#text').value='';$('#item').value='';$('#subject').value='';text('#status','')}
      render(data);signature='';
    }catch(e){if(state)render(state);problem(e)}
    finally{waiting=false;$('#project').disabled=false;$('#create').disabled=false;$('#list').disabled=false}
  }
  function launch(){if(!dialog.open)dialog.showModal();openChat(initialPath()?'':(id||''))}
  $('#launcher').onclick=launch;
  if(location.hash==='#equipo')launch();
  $('#close').onclick=()=>dialog.close();
  $('#start').onclick=()=>{if(!waiting&&state){newChat=true;render(state);$('#subject').focus()}};
  $('#project').onchange=async e=>{
    if(waiting)return;
    const old=project, prior=id;
    drafts.set(project+'-'+id,$('#text').value);
    const next=e.target.value;
    $('#text').value='';$('#item').value='';$('#subject').value='';
    $('main').hidden=$('footer').hidden=$('#new').hidden=true;
    newChat=false;id='';project=next;
    await openChat('');
    if(!id&&state?.project!==next&&project===next){
      project=old;id=prior;render(state);$('#text').value=drafts.get(project+'-'+id)||'';
    }
  };
  $('#list').onchange=e=>openChat(e.target.value);
  $('#lead').onchange=e=>change('lead',e.target.value);
  $('#auto').onchange=e=>change('auto',e.target.checked?'yes':'no');
  $('#new').onsubmit=e=>{e.preventDefault();change('create',$('#subject').value.trim(),$('#initial').value)};
  $('#task').onsubmit=e=>{e.preventDefault();change('task',$('#item').value)};
  $('#send').onclick=()=>change('send',$('#text').value);
  $('#text').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('#send').click()}};
  $('#inspect').onclick=async()=>{try{const d=await rpc('models');text('#ps','Ollama '+d.version+' · '+(d.loaded.join(', ')||'En reposo'))}catch(e){problem(e)}};
  dialog.addEventListener('keydown',e=>e.stopPropagation());
  setInterval(async()=>{
    if(!dialog.open||waiting||newChat||!id||document.hidden)return;
    const stamp=serial;
    try{
      const data=await rpc('state');
      if(stamp!==serial||newChat||waiting)return;
      const next=[data.chat.updated,data.busy,data.chat.log.length,data.projects.map(p=>p.id+p.name).join('/')].join('-');
      if(next!==signature){render(data);signature=next}
    }catch(e){problem(e)}
  },2300);
})();

(() => {
  if(location.origin!=='http://happier.localhost'||self!==top)return;
  const endpoint='http://127.0.0.1:18796/team';
  let sid='',host=null,root=null,info=null,loading=false,busy=false,serial=0,unavailable=false;
  const path=()=>location.pathname.match(/^\/session\/([A-Za-z0-9_-]{12,80})(?:\/|$)/)?.[1]||'';
  async function call(op,id,project='',value='',lead='local'){
    const r=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Happier-Team':'1'},
      body:JSON.stringify({op,id,project,value,lead}),credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(105000)});
    const data=await r.json();if(!r.ok)throw Error(data.error||'Conector no disponible');return data;
  }
  const composer=()=>document.querySelector('[data-happier-native]')||Array.from(document.querySelectorAll('textarea,[contenteditable="true"]')).find(e=>{
    const label=[e.getAttribute('placeholder'),e.getAttribute('aria-label'),e.getAttribute('data-placeholder')].join(' ');
    return /mensaje|message|prompt/i.test(label)&&e.getClientRects().length>0;
  });
  const q=s=>root.querySelector(s);
  function remove(){
    host?.remove();host=null;root=null;info=null;
    document.querySelectorAll('[data-happier-native]').forEach(e=>{e.style.removeProperty('display');e.removeAttribute('data-happier-native')});
  }
  function mount(native){
    if(!host){
      host=document.createElement('div');host.id='happier-native-coordinator';
      host.style.cssText='display:block;width:100%;min-width:0;flex:1 1 100%;';
      root=host.attachShadow({mode:'open'});
      root.innerHTML=`<style>
      :host{font:14px/1.4 'Segoe UI',system-ui,sans-serif;color-scheme:light dark;color:CanvasText}
      *{box-sizing:border-box}section{border:1px solid #8885;border-radius:12px;padding:10px;background:Canvas}
      header,footer{display:flex;align-items:center;gap:9px;flex-wrap:wrap}header{margin-bottom:7px}
      select,button,textarea{font:inherit;color:CanvasText;background:Canvas;border:1px solid #8886;border-radius:8px;padding:7px 10px}
      textarea{width:100%;min-height:54px;resize:vertical}button{cursor:pointer;font-weight:600}
      button.primary{background:#6656d9;color:white;border:0}button:disabled{opacity:.5;cursor:default}
      small{opacity:.75}footer{justify-content:space-between;margin-top:6px}label{display:flex;align-items:center;gap:5px}
      [hidden]{display:none!important}#error{color:#c55732;white-space:pre-wrap}
      </style><section><header><strong>Coordinación</strong><select id="lead" aria-label="Quién coordina"></select>
      <button id="attach" class="primary">Activar en este chat</button></header>
      <div id="compose" hidden><textarea id="message" aria-label="Mensaje al coordinador" placeholder="Escribe al coordinador · Enter para enviar"></textarea>
      <footer><small>Modo automático</small><button id="send" class="primary">Enviar</button></footer></div>
      <small id="status"></small><div id="error" role="alert"></div></section>`;
      q('#attach').onclick=attach;
      q('#lead').onchange=()=>{if(info?.managed)action('lead',q('#lead').value)};
      q('#send').onclick=send;
      q('#message').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send()}};
      root.addEventListener('keydown',e=>e.stopPropagation());
      root.addEventListener('click',e=>e.stopPropagation());
    }
    if(!host.isConnected)native.parentNode.insertBefore(host,native);
    if(info?.managed){native.setAttribute('data-happier-native','1');native.style.setProperty('display','none','important')}
  }
  function render(){
    if(!root||!info)return;
    const selected=info.chat?.lead||q('#lead').value||'local';
    const labels={local:'Ollama',sonnet56:'Claude Sonnet 5.6',opus56:'Claude Opus 5.6',luna:'Codex Luna',sol:'Codex Sol'};
    q('#lead').replaceChildren(...Object.entries(info.profiles||{}).map(([k,p])=>{
      const o=new Option((labels[k]||k)+' · '+p.model,k);o.disabled=!!info.chat?.paused?.[p.provider];return o;
    }));q('#lead').value=selected;
    q('#attach').hidden=!!info.managed;q('#compose').hidden=!info.managed;
    q('#lead').disabled=busy||!!info.busy;q('#send').disabled=busy||!!info.busy||!!info.chat?.pending;
    q('#status').textContent=info.managed?(info.busy?'Coordinando…':info.chat?.pending?'Turno pendiente. Revisa Equipo para recuperarlo.':'Coordinación activa en esta conversación.'):
      'Actívalo para delegar desde esta conversación. Se conservarán los mensajes recientes.';
  }
  function error(e){if(root)q('#error').textContent=e.message||'No se pudo conectar'}
  async function attach(){
    if(busy)return;busy=true;q('#error').textContent='';q('#attach').disabled=true;
    try{const data=await call('attach',sid,'','',q('#lead').value);if(path()!==sid)return;info=data;render();const n=composer();if(n)mount(n)}
    catch(e){error(e)}finally{busy=false;if(root)q('#attach').disabled=false}
  }
  async function action(op,value){
    if(busy||!info?.managed)return;busy=true;q('#error').textContent='';render();
    const current=sid;
    try{await call(op,current,info.project,value);
      if((op==='send'||op==='work')&&root&&q('#message').value.trim()===value)q('#message').value='';
      await refresh(current)
    }catch(e){error(e)}
    finally{busy=false;render()}
  }
  async function send(){
    if(!root||busy||info?.busy)return;
    const value=q('#message').value.trim();if(!value)return;
    await action('send',value);
  }
  async function refresh(current){
    const data=await call('native',current);
    if(current!==sid||!data.available)return;
    info=data;render();
    if(root&&info.managed&&info.chat?.pending){
      const last=info.chat.log.filter(x=>x.role==='user').at(-1)?.text;
      if(q('#message').value.trim()===last)q('#message').value='';
    }
  }
  async function tick(){
    const current=path();
    if(current!==sid){sid=current;serial++;remove();loading=false;unavailable=false}
    if(!current||unavailable)return;
    const native=composer();if(!native)return;
    if(info){mount(native);if(info.managed&&!busy&&!loading){loading=true;try{await refresh(current)}catch{}finally{loading=false}}return}
    if(loading)return;loading=true;const stamp=serial;
    try{const data=await call('native',current);if(stamp!==serial)return;
      if(!data.available){unavailable=true;return}
      info=data;mount(native);render();if(info.managed)mount(native);
    }catch{}finally{if(stamp===serial)loading=false}
  }
  setInterval(tick,1800);tick();
})();

// Present the managed session as a conversation in the native chat viewport.
(() => {
  if (location.origin !== 'http://happier.localhost' || self !== top) return;
  const names = {user:'Tú',local:'Ollama',assistant:'Asistente',luna:'Codex Luna',
    sol:'Codex Sol',sonnet:'Claude Sonnet',opus:'Claude Opus',
    sonnet56:'Claude Sonnet',opus56:'Claude Opus',director:'Coordinador'};
  let session = '', viewport = null, panel = null, signature = '', pending = false;
  const make = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  function reset() {
    panel?.remove();
    if (viewport) viewport.style.removeProperty('display');
    viewport = panel = null;
    signature = '';
  }
  function findViewport(log) {
    const composer = document.querySelector('[data-happier-native]');
    if (!composer) return null;
    const samples = log.filter(x => x.role !== 'system' && x.text?.trim())
      .slice(-8).map(x => x.text.trim().slice(0, 35));
    if (!samples.length) return null;
    for (let parent = composer.parentElement, i = 0;
      parent && parent !== document.body && i < 9; parent = parent.parentElement, i++) {
      for (const candidate of parent.querySelectorAll('div,main,section,article')) {
        if (candidate.contains(composer) || candidate.id === 'managed-conversation') continue;
        const style = getComputedStyle(candidate);
        if (!/(auto|scroll)/.test(style.overflowY) || !candidate.getClientRects().length) continue;
        const text = candidate.textContent || '';
        if (samples.some(s => text.includes(s))) return candidate;
      }
    }
    return null;
  }
  function mount(target) {
    viewport = target;
    panel = make('div');
    panel.id = 'managed-conversation';
    panel.style.cssText = 'display:flex;flex:1 1 auto;min-height:0;min-width:0;width:100%;height:' +
      Math.max(target.clientHeight, 120) + 'px;';
    const shadow = panel.attachShadow({mode:'open'});
    shadow.innerHTML = `<style>
      :host{color-scheme:light dark;font:15px/1.55 system-ui,Segoe UI,sans-serif;color:CanvasText}
      *{box-sizing:border-box}
      .scroll{overflow:auto;flex:1;min-height:0;padding:18px clamp(12px,3vw,36px);scrollbar-gutter:stable}
      .thread{max-width:900px;margin:auto;display:flex;flex-direction:column;gap:18px}
      .message{max-width:90%;align-self:flex-start;min-width:0}
      .author{font-size:12px;font-weight:650;margin:0 0 5px;color:var(--agent)}
      .body{white-space:pre-wrap;overflow-wrap:anywhere}
      .mine{align-self:flex-end;max-width:78%;background:light-dark(#e9e7fa,#343143);
        padding:10px 15px;border-radius:18px 18px 4px 18px;--agent:light-dark(#5144a8,#c7baff)}
      .mine .author{text-align:right}
      .local{--agent:light-dark(#147660,#73d6bb)}
      .claude{--agent:light-dark(#a55229,#ffb38a)}
      .codex{--agent:light-dark(#5345b6,#bdb1ff)}
      .other{--agent:light-dark(#4c637b,#adc4df)}
      details{font-size:12px;color:light-dark(#62656c,#a5a6b0);overflow-wrap:anywhere}
      summary{cursor:pointer}details p{white-space:pre-wrap;margin:5px 0}
    </style><div class="scroll" role="log" aria-label="Conversación"><div class="thread"></div></div>`;
    target.before(panel);
    target.style.setProperty('display','none','important');
  }
  function render(chat, busy) {
    const log = chat.log || [];
    if (!panel?.isConnected || !viewport?.isConnected) {
      reset();
      const target = findViewport(log);
      if (!target) return;
      mount(target);
    }
    const next = JSON.stringify([log.map(x => [x.id,x.text]),busy]);
    if (next === signature) return;
    signature = next;
    const scroll = panel.shadowRoot.querySelector('.scroll');
    const thread = panel.shadowRoot.querySelector('.thread');
    const atEnd = scroll.scrollHeight - scroll.clientHeight - scroll.scrollTop < 100;
    thread.replaceChildren();
    for (const item of log) {
      if (item.role === 'system') {
        const detail = make('details');
        detail.append(make('summary','Detalles de la sesión'),make('p',item.text));
        thread.append(detail);
        continue;
      }
      const role = item.role;
      const provider = role === 'user' ? 'mine' : role === 'local' ? 'local' :
        /^(opus|sonnet)/.test(role) ? 'claude' : /^(luna|sol)$/.test(role) ? 'codex' : 'other';
      const row = make('div',null,'message ' + provider);
      row.append(make('div',names[role] || role,'author'),make('div',item.text,'body'));
      if (item.models?.length && role !== 'user') {
        const detail = make('details');
        detail.append(make('summary','Modelo utilizado'),make('p',item.models.join(' · ')));
        row.append(detail);
      }
      thread.append(row);
    }
    if (busy) thread.append(make('div','Respondiendo…','other'));
    if (atEnd || thread.childElementCount < 3) scroll.scrollTop = scroll.scrollHeight;
  }
  async function tick() {
    const sid = location.pathname.match(/^\/session\/([A-Za-z0-9_-]{12,80})(?:\/|$)/)?.[1] || '';
    if (sid !== session) { reset(); session = sid; }
    if (!sid || pending || document.hidden) return;
    pending = true;
    try {
      const res = await fetch('http://127.0.0.1:18796/team', {method:'POST',
        headers:{'Content-Type':'application/json','X-Happier-Team':'1'},
        body:JSON.stringify({op:'native',id:sid}),credentials:'omit',cache:'no-store'});
      const data = await res.json();
      if (sid !== session) return;
      if (data.managed && data.chat) render(data.chat, data.busy);
      else reset();
    } catch {} finally { pending = false; }
  }
  setInterval(tick,2200);
  tick();
})();
