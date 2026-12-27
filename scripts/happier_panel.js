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
      </header>
      <div id="compose" hidden><textarea id="message" aria-label="Mensaje al coordinador" placeholder="Escribe al coordinador · Enter para enviar"></textarea>
      <footer><small>Modo automático</small><button id="send" class="primary">Enviar</button></footer></div>
      <small id="status"></small><div id="recovery" hidden><button id="retry">Reintentar</button> <button id="cancel">Descartar turno</button></div><div id="error" role="alert"></div></section>`;
      q('#lead').onchange=()=>{if(info?.managed)action('lead',q('#lead').value)};
      q('#send').onclick=send;
      q('#retry').onclick=()=>action('retry','');
      q('#cancel').onclick=()=>action('cancel','');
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
    q('#compose').hidden=!info.managed;
    q('#recovery').hidden=!info.chat?.pending||!!info.busy||busy;
    q('#retry').hidden=info.chat?.pending_mode==='work';
    q('#retry').disabled=busy;q('#cancel').disabled=busy;
    q('#lead').disabled=busy||!!info.busy;q('#send').disabled=busy||!!info.busy||!!info.chat?.pending;
    q('#status').textContent=info.busy?'Coordinando…':info.chat?.pending?
      (info.chat.pending_mode==='work'?'Revisa la rama y el informe antes de descartar el turno.':'Turno pendiente. Puedes reintentarlo o descartarlo.'):'Modo automático';
  }
  function error(e){if(root)q('#error').textContent=e.message||'No se pudo conectar'}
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
      const attached=data.managed ? data : await call('attach',current,'','','local');
      if(stamp!==serial)return;
      info=attached;mount(native);render();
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
