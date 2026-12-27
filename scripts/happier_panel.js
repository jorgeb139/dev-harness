(() => {
  if(location.origin!=='http://happier.localhost'||self!==top)return;
  const endpoint='http://127.0.0.1:18796/team';
  let sid='',host=null,root=null,info=null,loading=false,busy=false,serial=0,unavailable=false,wrapper=null,files=[];
  const path=()=>location.pathname.match(/^\/session\/([A-Za-z0-9_-]{12,80})(?:\/|$)/)?.[1]||'';
  async function call(op,id,project='',value='',lead='local',attachments=[]){
    const r=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Happier-Team':'1'},
      body:JSON.stringify({op,id,project,value,lead,files:attachments}),credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(105000)});
    const data=await r.json();if(!r.ok)throw Error(data.error||'Conector no disponible');return data;
  }
  const composer=()=>document.querySelector('[data-happier-native]')||Array.from(document.querySelectorAll('textarea,[contenteditable="true"]')).find(e=>{
    const label=[e.getAttribute('placeholder'),e.getAttribute('aria-label'),e.getAttribute('data-placeholder')].join(' ');
    return /mensaje|message|prompt/i.test(label)&&e.getClientRects().length>0;
  });
  const q=s=>root.querySelector(s);
  function remove(){
    host?.remove();host=null;root=null;info=null;files=[];
    if(wrapper){wrapper.style.removeProperty('display');wrapper=null}
    document.querySelectorAll('[data-happier-native]').forEach(e=>{e.style.removeProperty('display');e.removeAttribute('data-happier-native')});
  }
  function mount(native){
    if(!host){
      host=document.createElement('div');host.id='happier-native-coordinator';
      host.style.cssText='display:block;width:100%;min-width:0;flex:1 1 100%;';
      root=host.attachShadow({mode:'open'});
      root.innerHTML=`<style>
      :host{font:14px/1.4 'Segoe UI',system-ui,sans-serif;color-scheme:light dark;color:CanvasText}
      *{box-sizing:border-box}section{border:1px solid #8885;border-radius:18px;padding:14px;background:Canvas}
      header,footer{display:flex;align-items:center;gap:9px;flex-wrap:wrap}header{margin-bottom:7px}
      select,button,textarea{font:inherit;color:CanvasText;background:Canvas;border:1px solid #8886;border-radius:8px;padding:7px 10px}
      textarea{width:100%;min-height:66px;resize:vertical;border:0;padding:10px 2px;outline:none}button{cursor:pointer;font-weight:600}
      button.primary{background:#6656d9;color:white;border:0}button:disabled{opacity:.5;cursor:default}
      #chips{display:flex;gap:6px;flex-wrap:wrap}#chips button{font-size:12px;border-radius:16px}
      #attach-file{border-radius:16px}footer .tools{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
      small{opacity:.75}footer{justify-content:space-between;margin-top:6px}label{display:flex;align-items:center;gap:5px}
      [hidden]{display:none!important}#error{color:#c55732;white-space:pre-wrap}
      </style><section><header><strong>Modelo</strong><select id="lead" aria-label="Quién coordina"></select>
      </header>
      <div id="compose" hidden><textarea id="message" aria-label="Mensaje al coordinador" placeholder="Escribe un mensaje…"></textarea>
      <div id="chips"></div><input id="file" type="file" multiple hidden
        accept=".png,.jpg,.jpeg,.webp,.pdf,.txt,.md,.csv,.json,.yaml,.yml,.py,.js,.ts,.tsx,.jsx,.sql,.html,.css,.log,.xml,.toml">
      <footer><div class="tools"><button id="attach-file" type="button">＋ Adjuntar</button>
        <small>Enter para enviar</small></div><button id="send" class="primary">Enviar</button></footer></div>
      <small id="status"></small><div id="recovery" hidden><button id="retry">Reintentar</button> <button id="cancel">Descartar turno</button></div><div id="error" role="alert"></div></section>`;
      q('#lead').onchange=()=>{if(info?.managed)action('lead',q('#lead').value)};
      q('#send').onclick=send;
      q('#attach-file').onclick=()=>q('#file').click();
      q('#file').onchange=()=>{addFiles(q('#file').files);q('#file').value=''};
      root.addEventListener('paste',e=>{
        const incoming=Array.from(e.clipboardData?.files||[]);
        if(incoming.length){e.preventDefault();addFiles(incoming)}
      });
      root.addEventListener('dragover',e=>{if(e.dataTransfer?.types.includes('Files'))e.preventDefault()});
      root.addEventListener('drop',e=>{if(e.dataTransfer?.files.length){e.preventDefault();addFiles(e.dataTransfer.files)}});
      q('#retry').onclick=()=>action('retry','');
      q('#cancel').onclick=()=>action('cancel','');
      q('#message').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send()}};
      root.addEventListener('keydown',e=>e.stopPropagation());
      root.addEventListener('click',e=>e.stopPropagation());
    }
    if(!host.isConnected){
      wrapper=native;
      for(let p=native.parentElement,i=0;p&&i<6;i++,p=p.parentElement){
        const box=p.getBoundingClientRect();
        if(box.height>320||box.width<100||p===document.body)break;
        if(p.querySelector('button,[role="button"]')){wrapper=p;break}
      }
      wrapper.before(host);
    }
    if(info?.managed){
      native.setAttribute('data-happier-native','1');
      wrapper.style.setProperty('display','none','important');
    }
  }
  function render(){
    if(!root||!info)return;
    const selected=info.chat?.lead||q('#lead').value||'local';
    const labels={local:'Ollama',gemma:'Ollama · Gemma 4 E4B',sonnet56:'Claude Sonnet 5.6',opus56:'Claude Opus 5.6',luna:'Codex Luna',sol:'Codex Sol'};
    q('#lead').replaceChildren(...Object.entries(info.profiles||{}).map(([k,p])=>{
      const o=new Option((labels[k]||k)+' · '+p.model,k);o.disabled=!!info.chat?.paused?.[p.provider];return o;
    }));q('#lead').value=selected;
    q('#compose').hidden=!info.managed;
    q('#recovery').hidden=!info.chat?.pending||!!info.busy||busy;
    q('#retry').hidden=info.chat?.pending_mode==='work';
    q('#retry').disabled=busy;q('#cancel').disabled=busy;
    q('#lead').disabled=busy||!!info.busy;q('#send').disabled=busy||!!info.busy||!!info.chat?.pending;
    q('#status').textContent=info.busy?'Coordinando…':info.chat?.pending?
      (info.chat.pending_mode==='work'?'Revisa la rama y el informe antes de descartar el turno.':'Turno pendiente. Puedes reintentarlo o descartarlo.'):'';
  }
  function error(e){if(root)q('#error').textContent=e.message||'No se pudo conectar'}
  function chips(){
    const box=q('#chips');box.replaceChildren();
    files.forEach((file,index)=>{
      const b=document.createElement('button');b.type='button';b.textContent=file.name+' ×';
      b.setAttribute('aria-label','Quitar '+file.name);
      b.onclick=()=>{files.splice(index,1);chips()};box.append(b);
    });
  }
  function addFiles(incoming){
    const next=[...files,...Array.from(incoming)];
    const valid=/\.(png|jpe?g|webp|pdf|txt|md|csv|json|ya?ml|py|js|ts|tsx|jsx|sql|html|css|log|xml|toml)$/i;
    if(next.length>3||next.reduce((n,f)=>n+f.size,0)>4194304||next.some(f=>!valid.test(f.name)||!f.size)){
      error(Error('Hasta 3 archivos compatibles, con un máximo total de 4 MB.'));return;
    }
    files=next;q('#error').textContent='';chips();
  }
  async function encode(file){
    const bytes=new Uint8Array(await file.arrayBuffer());let binary='';
    for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
    return {name:file.name,data:btoa(binary)};
  }
  async function action(op,value,attachments=[]){
    if(busy||!info?.managed)return;busy=true;q('#error').textContent='';render();
    const current=sid;
    try{await call(op,current,info.project,value,'local',attachments);
      if((op==='send'||op==='work')&&root&&q('#message').value.trim()===value)q('#message').value='';
      if(op==='send'&&root){files=[];chips()}
      await refresh(current)
    }catch(e){error(e)}
    finally{busy=false;render()}
  }
  async function send(){
    if(!root||busy||info?.busy)return;
    const value=q('#message').value.trim()||(files.length?'Analiza los archivos adjuntos.':'');if(!value)return;
    try{const encoded=await Promise.all(files.map(encode));await action('send',value,encoded)}
    catch(e){error(e)}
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


// Style Happier's mirrored notices in place. The native layout varies by release.
(() => {
  if(location.origin!=='http://happier.localhost'||self!==top)return;
  const labels={user:'Tú',local:'Qwen',gemma:'Gemma',assistant:'Asistente',luna:'Codex Luna',
    sol:'Codex Sol',sonnet:'Claude Sonnet',opus:'Claude Opus',
    sonnet56:'Claude Sonnet',opus56:'Claude Opus',director:'Coordinador',system:'Sistema'};
  const pattern=/^(user|local|gemma|assistant|luna|sol|sonnet56|opus56|sonnet|opus|director|system):\s*([\s\S]*)$/;
  function themeAt(element){
    for(let p=element;p;p=p.parentElement){
      const bg=getComputedStyle(p).backgroundColor;
      const channels=bg.match(/[\d.]+/g)?.map(Number);
      if(!channels||channels.length<3||(channels.length>3&&channels[3]<0.85))continue;
      const [r,g,b]=channels;
      return (0.2126*r+0.7152*g+0.0722*b)<145?'dark':'light';
    }
    return matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';
  }
  function style(){
    if(document.getElementById('happier-message-style'))return;
    const css=document.createElement('style');css.id='happier-message-style';
    css.textContent=`
      .happier-message{--hm-ink:#24252c;--hm-bubble:#ece9f8;--hm-muted:#57469c;
        --hm-local:#16634f;--hm-claude:#934624;--hm-codex:#5345a3;
        display:flex;flex-direction:column;align-items:flex-start;margin:8px 14px;
        padding:3px 0;max-width:94%;color:var(--hm-ink)!important;font:15px/1.55 system-ui,sans-serif}
      .happier-message[data-theme="dark"]{--hm-ink:#eeeef3;--hm-bubble:#303039;
        --hm-muted:#c7bcff;--hm-local:#82d9bd;--hm-claude:#ffb68f;--hm-codex:#c0b5ff}
      .happier-message .hm-author{font-size:12px;font-weight:650;color:var(--hm-color,var(--hm-muted))!important;margin-bottom:4px}
      .happier-message .hm-body{color:var(--hm-ink)!important;white-space:pre-wrap;overflow-wrap:anywhere}
      .happier-message.hm-user{align-items:flex-end;margin-left:auto;width:fit-content;max-width:78%;
        background:#91591d!important;border-radius:20px 20px 7px 20px;padding:11px 16px}
      .happier-message.hm-user .hm-body{color:#fff!important}
      .happier-message.hm-user .hm-author{display:none}
      .happier-message.hm-local{--hm-color:var(--hm-local)}
      .happier-message.hm-gemma{--hm-color:var(--hm-local)}
      .happier-message.hm-claude{--hm-color:var(--hm-claude)}
      .happier-message.hm-codex{--hm-color:var(--hm-codex)}
      .happier-message.hm-system{display:none}
    `;document.head.append(css);
  }
  function scan(){
    if(!/^\/session\/[A-Za-z0-9_-]{12,80}(?:\/|$)/.test(location.pathname)||!document.body)return;
    style();
    for(const card of document.querySelectorAll('.happier-message')){
      const theme=themeAt(card.parentElement);
      if(card.dataset.theme!==theme)card.dataset.theme=theme;
    }
    const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
    const matches=[];
    for(let n=walker.nextNode();n;n=walker.nextNode()){
      const el=n.parentElement;
      if(!el||el.closest('script,style,textarea,[contenteditable],.happier-message,[data-hm-original]'))continue;
      const match=n.textContent.trim().match(pattern);
      if(match)matches.push([el,match]);
    }
    for(const [el,m] of matches){
      let row=el;
      for(let i=0;i<5;i++){
        const p=row.parentElement;
        if(!p||p===document.body||p.matches('main,article,form')||
          p.querySelector('textarea,[contenteditable],#happier-native-coordinator')||
          p.textContent.trim()!==el.textContent.trim())break;
        row=p;
      }
      if(row.hasAttribute('data-hm-original'))continue;
      const role=m[1], card=document.createElement('div');
      card.className='happier-message hm-'+(role.startsWith('sonnet')||role.startsWith('opus')?'claude':role==='luna'||role==='sol'?'codex':role);
      card.dataset.theme=themeAt(row.parentElement);
      const author=document.createElement('div');author.className='hm-author';author.textContent=labels[role]||role;
      const body=document.createElement('div');body.className='hm-body';body.textContent=m[2];
      card.append(author,body);row.before(card);
      row.setAttribute('data-hm-original','1');row.style.setProperty('display','none','important');
    }
  }
  let scheduled=false;
  const queue=()=>{if(!scheduled){scheduled=true;requestAnimationFrame(()=>{scheduled=false;scan()})}};
  new MutationObserver(queue).observe(document.documentElement,{childList:true,subtree:true,characterData:true});
  new MutationObserver(queue).observe(document.documentElement,{attributes:true,attributeFilter:['class','style','data-theme']});
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change',queue);
  queue();
})();
