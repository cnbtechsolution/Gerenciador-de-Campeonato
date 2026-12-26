'use strict';
// CNBTV Campeonatos V3.4 HUD — preserva rotas, registros e estrutura V2.
const APP=document.getElementById('app'),MODAL=document.getElementById('modal-root');
const CATALOG={equipes:'Equipes',jogadores:'Jogadores',grupos:'Grupos',fases:'Fases',arbitragem:'Arbitragem',locais:'Locais de jogo',criterios:'Critério de classificação',inscricoes:'Editar inscrições',ranking:'Ranking de jogadores',resultado:'Resultado do campeonato',patrocinadores:'Apoios e Patrocinadores',enquetes:'Enquetes',nomes_datas:'Exibição de nomes e datas',moderadores:'Moderadores',seguidores:'Seguidores',visualizacoes:'Visualizações',contatos:'Contatos',cores:'Cor',regras:'Regras do campeonato',premiacoes:'Premiações',anexos:'Anexos',localizacao:'Definir localização',relatorio_equipes:'Equipes',relatorio_jogadores:'Jogadores',carteirinhas:'Carteirinhas',sumula:'Súmula',partidas:'Partidas',classificacao:'Classificação',relatorio_ranking:'Ranking de jogadores',html:'HTML de incorporação',api:'API JSON',mensagens:'Mensagens',equipe_tecnica:'Equipe Técnica',formulario_equipes:'Formulário das equipes',formulario_jogadores:'Formulário dos jogadores',midias:'Fotos, vídeos e notícias',votacoes:'Rankings e votações'};

// V4.1: histórico controlado para que a seta Voltar mantenha o campeonato aberto.
let NAV_LAST = '', NAV_READY = false, NAV_RESTORING = false;
function navigationState(){
 return {cnbNav:true,page,cid,mod,modCid,modContext,moduleOrigin};
}
function navigationKey(){return JSON.stringify([page,cid,mod,modCid,modContext,moduleOrigin]);}
function saveNavigationState(){
 if(location.pathname==='/admin')return;
 const key=navigationKey();
 if(NAV_LAST===key)return;
 NAV_LAST=key;
 if(NAV_RESTORING)return;
 const state=navigationState();
 const url=location.pathname+(cid!==null?'#campeonato='+encodeURIComponent(cid):'');
 if(!NAV_READY){history.replaceState(state,'',url);NAV_READY=true;}
 else history.pushState(state,'',url);
}
window.addEventListener('popstate', async function(e){
 // Entrou na gestão de um campeonato? Voltar SEMPRE retorna ao Início dele.
 if(cid!==null && ['champ','classification','rankings','settings','media','module'].includes(page)){
  try{if(typeof v38StopClock==='function')v38StopClock();}catch(_){}
  try{if(typeof V38_GAME!=='undefined')V38_GAME=null;}catch(_){}
  mod=null;page='champ';
  NAV_LAST=navigationKey();
  history.pushState(navigationState(),'',location.pathname+'#campeonato='+encodeURIComponent(cid));
  await loadCams();render();
  return;
 }
 if(e.state?.cnbNav){
  NAV_RESTORING=true;
  try{
   ({page,cid,mod,modCid,modContext,moduleOrigin}=e.state);
   await loadCams();NAV_LAST=navigationKey();render();
  }finally{NAV_RESTORING=false;}
 }else{
  NAV_RESTORING=true;
  try{page='landing';cid=null;cam=null;NAV_LAST=navigationKey();render();}
  finally{NAV_RESTORING=false;}
 }
});

// Escolha da modalidade ANTES de criar um campeonato único.
const MODALIDADES=[
 ['futebol','Futebol','⚽'],['futsal','Futsal','⚽'],['handebol','Handebol','🤾'],
 ['basquete','Basquete','🏀'],['volei','Vôlei','🏐'],['volei_praia','Vôlei de praia','🏐'],
 ['futevolei','Futevôlei','⚽'],['tenis','Tênis','🎾'],['beach_tenis','Beach tênis','🎾'],
 ['xadrez','Xadrez','♟️'],['bocha','Bocha','🎯'],['hoquei','Hóquei','🏑'],
 ['atletismo','Atletismo','🏃'],['videogame','Videogame / eSports','🎮']
];
const nomeModalidade=id=>MODALIDADES.find(x=>x[0]===id)?.[1]||'Futebol';
let modalidadeNova='';
const ICONS={trophy:'<path d="M8 21h8M12 17v4M7 4h10v7a5 5 0 0 1-10 0V4ZM7 6H4v3a4 4 0 0 0 4 4M17 6h3v3a4 4 0 0 1-4 4"/>',teams:'<path d="M3 10h18M4 10V5h16v5M5 11v9h14v-9M11 11v9M3 20h18"/>',users:'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2M17 12a4 4 0 0 1 4 4v4M16 5a3 3 0 0 1 0 6"/>',person:'<circle cx="12" cy="7" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>',handshake:'<path d="M2 10l5-5 5 2 3-2 7 6-8 9-4-3-3 2-5-6V10ZM8 10l4 4M11 7l5 5"/>',pin:'<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2"/>',form:'<path d="M4 5h16M4 10h16M4 15h16M4 20h16"/>',store:'<path d="M3 10h18l-2-7H5L3 10ZM4 10v11h16V10M9 21v-7h6v7"/>',screen:'<rect x="3" y="4" width="18" height="15" rx="2"/><path d="M8 22h8M12 19v3"/>',home:'<path d="m2 11 10-9 10 9M5 9v12h14V9M9 21v-7h6v7"/>',chart:'<path d="M3 21h18M6 18V8h3v10M11 18V4h3v14M16 18v-7h3v7"/>',video:'<rect x="2" y="4" width="20" height="16" rx="4"/><path d="m10 8 6 4-6 4V8Z"/>',gear:'<circle cx="12" cy="12" r="3"/><path d="M10 2h4l1 3 3 1 3-1 2 4-2 3 2 3-2 4-3-1-3 1-1 3h-4l-1-3-3-1-3 1-2-4 2-3-2-3 2-4 3 1 3-1 1-3"/>',calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18"/>',share:'<circle cx="18" cy="5" r="2"/><circle cx="6" cy="12" r="2"/><circle cx="18" cy="19" r="2"/><path d="m8 11 8-5M8 13l8 5"/>',copy:'<rect x="8" y="8" width="13" height="13" rx="1"/><path d="M16 8V3H3v13h5"/>',back:'<path d="M19 12H5M12 5l-7 7 7 7"/>',plus:'<path d="M12 4v16M4 12h16"/>',trash:'<path d="M4 7h16M7 7l1 14h8l1-14M9 4h6"/>',printer:'<path d="M6 9V3h12v6M6 17H4a2 2 0 0 1-2-2v-5h20v5a2 2 0 0 1-2 2h-2M6 14h12v7H6v-7Z"/>',upload:'<path d="M12 16V3M7 8l5-5 5 5M3 17v4h18v-4"/>',menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',flag:'<path d="M4 21V3M4 4c7-4 9 4 16 0v10c-7 4-9-4-16 0"/>',layers:'<path d="m12 2 10 6-10 6L2 8l10-6Zm-10 11 10 6 10-6M2 18l10 5 10-5"/>',help:'<circle cx="12" cy="12" r="10"/><path d="M9 9a3 3 0 1 1 5 2c-2 1-2 2-2 4M12 19h.01"/>'};
const ico=(k)=>`<span class="ic"><svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[k]||ICONS.menu}</svg></span>`;
const esc=(v)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// A marca customizada é global; o escudo próprio de cada campeonato continua independente.
const logo=(size=24)=>VISUAL.logo?`<img class="brand-inline" style="--brand-size:${Math.max(20,size)*1.5}px" src="${esc(VISUAL.logo)}" alt="${esc(VISUAL.nome)}">`:`<span class="logo-text" style="font-size:${size}px">CNB<span> tv</span></span>`;
const $=(id)=>document.getElementById(id);
const val=(id)=>$(id)?.value||'';
const cap=(v)=>String(v||'').replace(/\b\w/g,c=>c.toUpperCase());
let page='landing',cid=null,cam=null,cams=[],mod=null,modCid=0,modContext='global',currentRows=[],selectedRecord=null,groupBy=false,phase='1ª Fase',modReturn='settings',moduleOrigin='settings',openMenu=false;
const VISUAL_DEFAULT={preset:'hud',nome:'CNBTV Campeonatos',slogan:'A TV que tem a sua cara!',logo:'',fundo:'',primary:'#112e57',accent:'#37daf5',surface:'#eef4fc',glass:82,radius:22,glow:true,ambient:true,typography:'moderna'};
const VISUAL_PRESETS={
 hud:{label:'HUD Ciano 2026',primary:'#112e57',accent:'#37daf5',surface:'#eef4fc'},
 aurora:{label:'Aurora 2026',primary:'#182b62',accent:'#36c6ff',surface:'#eef4fc'},
 classic:{label:'CNB Clássico',primary:'#152959',accent:'#e92a45',surface:'#eef2f7'},
 carbon:{label:'Carbon Pro',primary:'#131a30',accent:'#6d82ff',surface:'#eaeef6'},
 ice:{label:'Crystal Ice',primary:'#164567',accent:'#2acbbd',surface:'#f2f9fc'},
 broadcast:{label:'Broadcast Red',primary:'#20284c',accent:'#fc4256',surface:'#f3f4f9'}
};
let VISUAL={...VISUAL_DEFAULT},VISUAL_SAVED={...VISUAL_DEFAULT},VISUAL_RETURN='home';
let PROFILE={};try{PROFILE=JSON.parse(localStorage.getItem('cnbtv_profile')||'{}')}catch{}
async function api(u){const r=await fetch(u);const j=await r.json();if(!r.ok)throw Error(j.erro||'Falha');return j}
async function post(u,data){const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.erro||'Falha');return j}
async function loadCams(){cams=await api('/api/campeonatos');if(cid!==null)cam=cams.find(c=>c.id===cid)||null}
function notify(t){const el=$('toast');el.textContent=t;el.classList.add('show');setTimeout(()=>el.classList.remove('show'),3400)}
async function safe(fn){try{await fn()}catch(e){console.error(e);notify('Erro: '+e.message)}}
function imgLogo(c,style=''){return c?.logo?`<img style="${style}" src="${esc(c.logo)}" alt="Escudo">`:logo(28)}
function defaultCover(c){return c?.capa||'/assets/capa_referencia.jpg'}
function f(id,label,v='',type='text',extra=''){return `<label class="field"><span>${esc(label)}</span><input id="${id}" type="${type}" value="${esc(v)}" ${extra}></label>`}
function ta(id,label,v=''){return `<label class="field"><span>${esc(label)}</span><textarea id="${id}">${esc(v)}</textarea></label>`}
function sel(id,options,current=''){return `<select id="${id}">${options.map(x=>`<option value="${esc(x)}" ${String(x)===String(current)?'selected':''}>${esc(x)}</option>`).join('')}</select>`}
function btn(text,fn,cls='navy'){return `<button class="btn ${cls}" onclick="${fn}">${text}</button>`}
function switcher(id,checked,label){return `<label class="switch" aria-label="${esc(label||id)}"><input id="${id}" type="checkbox" ${checked?'checked':''}><span class="track"></span></label>`}
function line(title,key,action='Editar',icon='form',other=''){return `<div class="settingline">${ico(icon)}<span class="grow">${esc(title)}</span><button onclick="${other||`openModule('${key}','settings')`}">${esc(action)}</button></div>`}
function modal(title,body,foot='',size=''){MODAL.innerHTML=`<div class="modal-overlay" onclick="if(event.target===this)closeModal()"><div class="modal ${size}"><div class="modal-top"><h2>${esc(title)}</h2><button aria-label="Fechar" onclick="closeModal()">×</button></div><div class="modal-body">${body}</div>${foot?`<div class="modal-foot">${foot}</div>`:''}</div></div>`}
function closeModal(){MODAL.innerHTML=''}
function openPopup(items){MODAL.innerHTML=`<div class="modal-overlay" onclick="if(event.target===this)closeModal()"><div class="popup-menu">${items.map(o=>`<button onclick="closeModal();${o.fn}">${ico(o.icon||'menu')}${esc(o.title)}</button>`).join('')}</div></div>`}
function begin(){page='landing';cid=null;cam=null;render()}
async function enter(){await safe(async()=>{await loadCams();page='home';render()})}
function mainMenu(){let groups=[['Organizar campeonatos',[['home','Meus campeonatos','trophy'],['equipes','Cadastro de equipes','teams'],['jogadores','Cadastro de jogadores','users'],['arbitragem','Arbitragem','person'],['patrocinadores','Apoios e Patrocinadores','handshake'],['locais','Locais de jogo','pin'],['inscricoes','Formulário','form']]],['Organizador',[['organizer','Página do organizador','store'],['plans','Planos de assinatura','screen'],['brandadmin','Admin • Personalizar CNBTV','gear']]],['Usuário',[['profile','Meu usuário','person'],['follows','Campeonatos que sigo','trophy'],['updates','Receber atualizações','form'],['conversations','Conversas','users'],['tutorial','Tutorial','help']]]];return groups.map(([t,items],i)=>`<div class="${i===0?'side-title':'side-section'}">${t}</div>${items.map(([k,n,ic])=>`<button class="sidebar-item ${page==='home'&&k==='home'||page==='global-module'&&mod===k||page===k?'active':''}" onclick="navGeneral('${k}')">${ico(ic)}<span>${n}</span></button>`).join('')}`).join('')+`<button class="sidebar-item" onclick="begin()">${ico('back')}Sair</button>`}
function workspace(inner){return `<div class="body-ribbon"></div><div class="workspace"><aside class="workspace-side">${mainMenu()}</aside><main class="workspace-main">${inner}</main></div>`}
function champMenu(){return `<aside class="champ-side"><div class="champ-heading">${logo(16)}<h2>${esc(cam?.titulo||'Campeonato')}</h2></div>${[['champ','Início','home'],['classification','Classificação','chart'],['rankings','Rankings e votações','chart'],['media','Fotos, Vídeos e notícias','video'],['settings','Configurações','gear']].map(([k,t,i])=>`<button class="champ-nav ${page===k?'active':''}" onclick="navChamp('${k}')">${ico(i)}<span>${t}</span></button>`).join('')}<div class="champ-bottom"><small>◉ nacional.barcarena</small><button onclick="openVisualAdmin()">Personalizar CNBTV</button><button onclick="begin()">Sair</button></div></aside>`}
function crumb(title){return `<div class="crumbbar"><button class="linkbtn muted" onclick="enter()">Meus campeonatos</button><span>/</span><span class="muted">${esc(cam?.titulo||'Campeonato').slice(0,47)}...</span><span>/</span><strong>${esc(title)}</strong><div class="actions"><button class="btn sm icon-btn" onclick="shareChamp()">${ico('share')}</button><button class="following" onclick="notify('Seguindo o campeonato na prévia local')">✓ Seguindo</button></div></div>`}
function champLayout(content,title){return `<div class="champ-layout">${champMenu()}<main class="champ-main">${crumb(title)}<div class="champ-page">${content}</div></main></div>`}
function fullPage(title,content){return `<div class="full-editor"><header class="full-top"><button onclick="back()" aria-label="Voltar">${ico('back')}</button><h1>${esc(title)}</h1><button aria-label="Ajuda" onclick="notify('Ajuda e manual: veja LEIA-ME.txt')">${ico('help')}</button></header><main class="editor-main">${content}</main></div>`}
function render(){saveNavigationState();closeModal();document.title='CNBTV Campeonatos • '+(page==='home'?'Meus campeonatos':page);window.scrollTo(0,0);if(page==='brandadmin')return renderVisualAdmin();if(page==='landing')return renderLanding();if(page==='home')return renderHome();if(page==='global-module'||page==='module')return renderModule();if(page==='organizer')return renderOrganizer();if(['profile','plans','follows','updates','conversations','tutorial'].includes(page))return renderMisc();if(page==='champ')return renderChamp();if(page==='classification')return renderClassification();if(page==='settings')return renderSettings();if(page==='rankings'||page==='media')return renderChampExtra();}
function renderLanding(){APP.innerHTML=`<div class="landing"><div class="land-head"><div>${logo(32)} <strong style="color:#152959;font-size:22px">CAMPEONATOS</strong></div><nav><button onclick="document.getElementById('recursos').scrollIntoView()">Recursos</button><button onclick="document.getElementById('recursos').scrollIntoView()">Como funciona</button><button onclick="document.getElementById('recursos').scrollIntoView()">Planos</button><button onclick="notify('Suporte CNBTV em preparação')">Ajuda</button></nav><button class="btn flat" onclick="openLogin()">Entrar</button>${btn('Criar campeonato grátis','openLogin()','green')}</div><div class="land-hero"><div><div class="eyebrow">— SEU CAMPEONATO COMEÇA AQUI</div><h1>O JEITO MAIS <em>PROFISSIONAL</em> DE ORGANIZAR SEU CAMPEONATO</h1><p>Sorteio de grupos, tabelas, classificação, artilharia, equipes, jogadores e partidas. Tudo na web, com a identidade da CNBTV.</p><div class="row" style="flex-wrap:wrap;margin-top:32px">${btn('Criar campeonato grátis →','openLogin()','green')}<span class="side-note">Acesso pelo celular e computador</span></div><div class="side-note">Protótipo local: entrada sem autenticação real.</div></div><div class="mockup"><div class="mockup-screen"><div class="mockup-sidebar"><strong>CNBTV</strong><div>⌂ Início</div><div>🏆 Classificação</div><div>▤ Equipes</div><div>⚙ Configurações</div></div><div class="mockup-body"><strong>Classificação do campeonato</strong>${['SECA COPO','BORUSSIA','NAZARÉ','RIV. BARCARENENSE'].map((x,i)=>`<div class="mocktable"><span>${i+1}º</span><span style="width:45%">${x}</span><span>${10-i*3} pts</span></div>`).join('')}<div class="mocktable">Jogos • Resultados • Estatísticas</div></div></div></div></div><section id="recursos" class="land-features"><h2>Organização de campeonatos do início ao fim</h2><div class="feature-grid">${[['teams','Equipes','Cadastros, escudos e elencos'],['chart','Classificação','Grupos, tabelas e rodadas'],['calendar','Partidas','Agenda, resultados e súmulas'],['form','Relatórios','Impressões e formulários']].map(([i,t,d])=>`<div class="card">${ico(i)}<h3>${t}</h3><p>${d}</p></div>`).join('')}</div></section><footer class="site-foot">${esc(VISUAL.nome)} • ${esc(VISUAL.slogan)} • Versão local de testes</footer></div>`}
function openLogin(){modal('Acessar CNBTV Campeonatos',`<p>Esta é a versão local para testar o visual e a navegação. O login com senha será integrado numa etapa posterior.</p><div class="notice">Seus campeonatos e cadastros ficam no banco SQLite neste computador.</div>`,`${btn('Entrar no painel local','closeModal();enter()')}`,'medium')}
async function navGeneral(k){await safe(async()=>{if(k==='home')return enter();if(k==='brandadmin')return openVisualAdmin();if(['organizer','profile','plans','follows','updates','conversations','tutorial'].includes(k)){page=k;return render()}mod=k;modCid=0;modContext='global';page='global-module';await loadRows();render()})}
function createChamp(){
 modalidadeNova='';
 const items=MODALIDADES.map(([id,label,emoji])=>`<button type="button" class="sport-card" data-sport="${id}" aria-pressed="false" onclick="escolherModalidade('${id}')"><span class="sport-symbol">${emoji}</span><strong>${esc(label)}</strong></button>`).join('');
 modal('Criar campeonato único',`<div class="sport-intro"><span class="visual-kicker">ETAPA 1 DE 2</span><h3>Qual é a modalidade do campeonato?</h3><p>Escolha o esporte. A modalidade será associada ao campeonato e poderá ser consultada nas configurações.</p></div><div class="sport-grid">${items}</div><p class="sport-note">Cada modalidade carrega regras iniciais configuráveis em Configurações → Regulamento. Súmula detalhada e estatísticas ao vivo ainda serão desenvolvidas.</p>`,`${btn('Cancelar','closeModal()','muted')}${btn('Continuar','continuarCriacao()')}`,'');
}
function escolherModalidade(id){
 if(!MODALIDADES.some(([k])=>k===id))return;
 modalidadeNova=id;
 MODAL.querySelectorAll('.sport-card').forEach(el=>{const ok=el.dataset.sport===id;el.classList.toggle('chosen',ok);el.setAttribute('aria-pressed',String(ok));});
}
function voltarModalidades(){const prev=modalidadeNova;createChamp();escolherModalidade(prev)}
function continuarCriacao(){
 if(!modalidadeNova)return notify('Selecione uma modalidade para continuar.');
 modal('Criar campeonato único',`<div class="sport-intro"><span class="visual-kicker">ETAPA 2 DE 2</span><h3>${esc(nomeModalidade(modalidadeNova))}</h3><p>Informe os dados iniciais do campeonato. Todas as opções de gerenciamento continuam no painel.</p></div>${f('new-title','Nome do campeonato','')}${f('new-sub','Subtítulo (opcional)','')}`,`${btn('Voltar','voltarModalidades()','muted')}${btn('Criar campeonato','saveNewChamp()')}`,'medium');
 $('new-title')?.focus();
}
async function saveNewChamp(){await safe(async()=>{
 let t=val('new-title').trim();if(!t)throw Error('Informe o título');
 if(!MODALIDADES.some(([id])=>id===modalidadeNova))throw Error('Selecione a modalidade');
 let r=await post('/api/campeonato/criar',{titulo:t,subtitulo:val('new-sub'),inicio:'',termino:'',modalidade:modalidadeNova,tipo_competicao:'unico'});
 await openChamp(r.id);notify('Campeonato de '+nomeModalidade(modalidadeNova)+' criado');
})}
function renderHome(){APP.innerHTML=workspace(`<div class="champ-list">${cams.length?cams.map((c,i)=>`<article class="champ-card" onclick="openChamp(${c.id})" tabindex="0" onkeydown="if(event.key==='Enter')openChamp(${c.id})"><div class="emblem">${c.logo?`<img src="${esc(c.logo)}" width="85" height="70" style="object-fit:contain">`:i===1?ico('trophy'):logo(25)}</div><div class="grow"><h3>${esc(c.titulo)}</h3><p>♜ ${esc(c.status)} · ${esc(nomeModalidade(c.modalidade||'futebol'))} · ${esc(c.subtitulo||'Campeonato')}</p></div><div class="right"><span style="font-size:28px">›</span><button class="cbtn" title="Duplicar campeonato" onclick="event.stopPropagation();cloneChamp(${c.id})">${ico('copy')}</button></div></article>`).join(''):'<p>Nenhum campeonato cadastrado.</p>'}</div><button class="float-add" title="Criar campeonato" onclick="createChamp()">+</button>`)}
async function cloneChamp(id){await safe(async()=>{const c=cams.find(x=>x.id===id);const {id:ignore,...info}=c;info.titulo=c.titulo+' (cópia)';const x=await post('/api/campeonato/criar',info);await openChamp(x.id)})}
async function openChamp(id){await safe(async()=>{cid=Number(id);await loadCams();if(!cam)throw Error('Campeonato não encontrado');page='champ';render()})}
async function navChamp(k){if(k==='settings'){page='settings';return render()}if(k==='classification'){page='classification';return render()}if(k==='rankings'||k==='media'){page=k;return render()}page='champ';render()}
function dateBR(iso){if(!iso)return 'A definir';let d=String(iso).split('-');return d.length===3?d.reverse().join('/'):esc(iso)}
async function renderChamp(){let rows=[];try{rows=await api(`/api/registros?cid=${cid}&mod=equipes`)}catch(e){console.warn(e)}let body=`<div class="cover-img" style="background-image:url('${esc(defaultCover(cam))}')"><span class="private-chip">● ${cam.privado?'Privado':'Público'} · Campeonato</span></div><div class="champ-name"><div class="champ-avatar">${cam.logo?`<img src="${esc(cam.logo)}">`:logo(40)}</div><div><h1>${esc(cam.titulo)}</h1><span class="chip">${esc(cam.subtitulo||'Campeonato')} · ${esc(nomeModalidade(cam.modalidade||'futebol'))}</span></div></div><div class="stat-cards"><div class="stat-card"><small>▦ PERÍODO</small><strong>${dateBR(cam.inicio)} — ${dateBR(cam.termino)}</strong></div><div class="stat-card"><small>● STATUS</small><strong style="color:#3186e8">${esc(cam.status)}</strong></div><div class="stat-card"><small>♙ ORGANIZADOR</small><strong>CNBTV</strong></div></div><h2 class="section-title">Equipes</h2><p class="muted">${rows.length} inscritas</p><div class="card card-pad"><div class="team-grid">${rows.length?rows.map(r=>`<div class="team" onclick="openModule('equipes','champ')"><div class="badge-round">${rowMark(r)}</div>${esc(r.nome)}</div>`).join(''):`<p style="grid-column:1/-1;color:#8190a8;text-align:center">Nenhuma equipe registrada ainda. Cadastre pelo botão Equipes em Configurações.</p>`}</div></div><h2 class="section-title">Mensagens</h2><div class="card messages-box">${f('new-message','Enviar mensagem ao campeonato','')}<div style="margin-top:12px">${btn('Publicar','saveMessage()')}</div><div id="msg-rows"></div></div>`;APP.innerHTML=champLayout(body,'Início');renderMessages()}
async function renderMessages(){let rows=await api(`/api/registros?cid=${cid}&mod=mensagens`);let el=$('msg-rows');if(el)el.innerHTML=rows.map(x=>`<div class="record-row">${esc(x.nome)}</div>`).join('')}
async function saveMessage(){await safe(async()=>{if(!val('new-message').trim())return;await post('/api/registro/salvar',{cid,mod:'mensagens',nome:val('new-message')});$('new-message').value='';renderMessages()})}
function rowExtra(r){try{return JSON.parse(r.extra||'{}')}catch{return {}}}
function rowMark(r){let e=rowExtra(r);return e.escudo?`<img src="${esc(e.escudo)}" alt="Escudo">`:`<b style="font-size:20px;color:#193967">${esc(String(r.nome||'').slice(0,2).toUpperCase())}</b>`}
function renderChampExtra(){let title=page==='rankings'?'Rankings e votações':'Fotos, Vídeos e notícias';let btns=page==='rankings'?[['ranking','Ranking de jogadores'],['votacoes','Enquetes e votações']]:[['midias','Fotos e vídeos'],['mensagens','Notícias e comunicados']];APP.innerHTML=champLayout(`<h2 class="section-title">${title}</h2><div class="card card-pad">${btns.map(([k,t])=>`<button class="modal-option" onclick="openModule('${k}','champ')">${ico(k==='ranking'?'chart':'video')}${t} →</button>`).join('')}<p class="notice">As telas internas estão em mapeamento. Os registros de teste podem ser incluídos pela opção Editar.</p></div>`,title)}
function back(){closeModal();if(page==='brandadmin')return returnFromVisualAdmin();if(page==='module'){page=moduleOrigin==='settings'?'settings':moduleOrigin==='champ'?'champ':moduleOrigin==='classification'?'classification':'home';return render()}if(page==='global-module')return enter();if(page==='settings'||page==='classification'||page==='rankings'||page==='media'){page='champ';return render()}if(page==='champ'){notify('Você já está no início deste campeonato.');return;}return begin()}
function shareChamp(){let u=location.href;try{navigator.clipboard?.writeText(u);notify('Endereço copiado. No celular use o IP do computador na mesma rede Wi-Fi.')}catch{notify(u)}}
// Classificação com painel de jogos e menu + idêntico à estrutura de referência.
const D_GROUPS={A:[['SECA COPO',10,4,3,1,0,13,2],['BORUSSIA',6,3,2,0,1,6,2],['NAZARÉ',3,3,1,0,2,4,5],['RIV. BARCARENENSE',0,3,0,0,3,1,15]],B:[['MADUREIRA',7,3,2,1,0,13,2],['7 DE SETEMBRO',6,3,2,0,1,3,2],['BARCA CITY',3,3,1,0,2,4,8],['GDP',1,3,0,1,2,1,9]]};
let ST_TEAMS=[],ST_GAMES=[],roundFilter='Todas',filterCid=null;
async function renderClassification(){ST_TEAMS=await api(`/api/registros?cid=${cid}&mod=equipes`);ST_GAMES=await api(`/api/registros?cid=${cid}&mod=partidas`);if((cam?.modalidade||'futebol')==='atletismo')return renderAthletics();if(filterCid!==cid){filterCid=cid;phase='1ª Fase';roundFilter='Todas'}
const stages=[...new Set(['1ª Fase','2ª Fase','3ª Fase','Final',...ST_GAMES.map(g=>rowExtra(g).fase).filter(Boolean)])];
const phaseGames=ST_GAMES.filter(g=>(rowExtra(g).fase||'1ª Fase')===phase);
const roundName=g=>rowExtra(g).rodada?rowExtra(g).rodada+'ª Rodada':'Sem rodada';
const rounds=['Todas',...new Set(phaseGames.map(roundName).sort((a,b)=>a.localeCompare(b,'pt',{numeric:true})))];
if(!rounds.includes(roundFilter))roundFilter='Todas';
const matches=phaseGames.filter(g=>roundFilter==='Todas'||roundName(g)===roundFilter).sort((a,b)=>Number(rowExtra(a).rodada||0)-Number(rowExtra(b).rodada||0));
const SPORT_STANDINGS=await api(`/api/classificacao?cid=${cid}&fase=${encodeURIComponent(phase)}`);const demo=!ST_TEAMS.length;let groups=Object.create(null);if(demo){groups['Sem grupo']=[]}else{
 ST_TEAMS.forEach(r=>{let e=rowExtra(r),g=phase==='1ª Fase'?(e.grupo||'Sem grupo'):'GERAL';(groups[g]??=[]).push({...((SPORT_STANDINGS||[]).find(k=>k.nome===r.nome)||computeStats(r,ST_GAMES)),nome:r.nome})});for(const g of Object.keys(groups))groups[g].sort((a,b)=>SPORT_STANDINGS.findIndex(k=>k.nome===a.nome)-SPORT_STANDINGS.findIndex(k=>k.nome===b.nome))}
let visible=Object.entries(groups).sort((a,b)=>a[0].localeCompare(b[0]));if(groupBy)visible=[['GERAL',SPORT_STANDINGS]];
let box=visible.map(([name,list])=>`<section class="card standings-card"><button class="top-plus" onclick="classMenu()">+</button><div class="standings-top"><div>${sel('phase-choice-'+encodeURIComponent(name),stages,phase)}</div><div class="tabs"><button class="${!groupBy?'active':''}" onclick="groupBy=false;renderClassification()">Por grupo</button><button class="${groupBy?'active':''}" onclick="groupBy=true;renderClassification()">Geral</button></div></div><h3 class="group-title">${name==='GERAL'?'Classificação geral':name==='Sem grupo'?'Sem grupo':'GRUPO '+esc(cam.nomes_grupos?.[name.charCodeAt(0)-65]||name)}</h3><div class="table-scroll"><table class="standings"><thead><tr>${['Pos','EQUIPES','PTS','J','V','E','D','GP','GC','SG','%',...(['futebol','futsal'].includes(cam?.modalidade||'futebol')?['CA','CV']:[])].map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${list.map((r,i)=>`<tr><td><span class="pos">${i+1}</span></td><td><span class="logo-small">${esc(r.nome.substring(0,2).toUpperCase())}</span><b>${esc(r.nome)}</b></td>${[r.pts,r.j,r.v,r.e,r.d,r.gp,r.gc,r.gp-r.gc,r.j?Math.round(100*r.pts/(r.j*Number(currentSportRule().pontos_vitoria||3))):0,...(['futebol','futsal'].includes(cam?.modalidade||'futebol')?[r.amarelos||0,r.vermelhos||0]:[])].map(n=>`<td>${n}</td>`).join('')}</tr>`).join('')}</tbody></table></div></section>`).join('');
let games=matches.length?matches.map(r=>{let x=rowExtra(r);return `<div class="game-item"><div class="game-team"><div class="avatar">${esc(r.nome.slice(0,2))}</div>${esc(r.nome)}</div><div><span class="game-status">${esc(roundName(r))} · ${esc(x.status||'AGENDADO')}</span><button class="game-score v38-score-hit" title="Opções da partida" onclick="gameActions(${r.id})">${esc(x.gols1??'0')} : ${esc(x.gols2??'0')}</button><button class="linkbtn" onclick="gameActions(${r.id})">Opções</button></div><div class="game-team"><div class="avatar">${esc((x.adversario||'?').slice(0,2))}</div>${esc(x.adversario||'Adversário')}</div></div>`}).join(''):'<p class="muted">Nenhum jogo nesta seleção.</p>';
APP.innerHTML=champLayout(`<div class="class-grid"><div>${demo?'<div class="notice">Cadastre suas equipes pelo botão + para montar os grupos.</div>':''}${box}</div><aside class="card games-box"><div class="games-head"><strong>Jogos</strong>${sel('game-phase',stages,phase)}${sel('game-round',rounds,roundFilter)}</div><div class="games-body"><button class="top-plus" style="position:static;transform:none;margin:-38px auto 22px" onclick="editGame()">+</button><p class="muted small">JOGOS DA RODADA</p>${games}<div style="padding:25px 0">${btn('ADICIONAR PARTIDA','editGame()')}</div></div></aside></div>`,'Classificação');document.querySelectorAll('[id^="phase-choice-"],#game-phase').forEach(el=>el.onchange=()=>{phase=el.value;roundFilter='Todas';renderClassification()});
$('game-round').onchange=()=>{roundFilter=val('game-round');renderClassification()}}
function computeStats(team,games){const out={pts:0,j:0,v:0,e:0,d:0,gp:0,gc:0};for(const g of games){const x=rowExtra(g);if(x.status!=='Encerrado'&&x.status!=='ENCERRADO')continue;let home=g.nome===team.nome,away=x.adversario===team.nome;if(!home&&!away)continue;let a=Number(home?x.gols1:x.gols2),b=Number(home?x.gols2:x.gols1);out.j++;out.gp+=a;out.gc+=b;if(a>b){out.v++;out.pts+=Number(cam.pontos_vitoria||3)}else if(a===b){out.e++;out.pts+=Number(cam.pontos_empate||1)}else{out.d++;out.pts+=Number(cam.pontos_derrota||0)}}return out}
function classMenu(){openPopup([['Equipes','equipes','teams'],['Grupos','grupos','layers'],['Fases','fases','layers'],['Exportar','export','upload'],['Tabela','partidas','form'],['Critério de classificação','criterios','chart'],['Reordenar','reorder','menu']].map(([title,k,icon])=>({title,icon,fn:k==='export'?'exportModal()':k==='grupos'?'groupModal()':k==='reorder'?"notify('Reordenar equipes: etapa visual reservada')":`openModule('${k}','classification')`})))}
function groupModal(){
 const existing=cam.nomes_grupos||[];
 const n=existing.length||Math.max(1,...ST_TEAMS.map(t=>'ABCDEFGHIJKLMNOP'.indexOf(rowExtra(t).grupo)+1));
 modal('Grupos da primeira fase',`
 <p>Escolha os grupos de cada equipe no cadastro. A tabela será gerada em turno único, com um confronto por dupla dentro do grupo.</p>
 <button class="modal-option" onclick="openModule('equipes','classification')">Definir grupo das equipes</button>
 ${f('ng','Quantidade de grupos',n,'number','min="1" max="16" oninput="groupFields()"')}
 <div id="group-fields"></div>
 <p>Salve os nomes antes de sair para editar as equipes.</p>
 `,btn('Salvar nomes','applyGroups(false)')+btn('Gerar rodadas','applyGroups(true)'),'medium');
 groupFields();
}
function groupFields(){
 const n=Math.min(16,Math.max(0,Number(val('ng'))));
 $('group-fields').innerHTML=Array.from({length:n},(_,i)=>{
   const key=String.fromCharCode(65+i);
   const count=ST_TEAMS.filter(t=>rowExtra(t).grupo===key).length;
   return f('gn'+i,'Grupo '+key+' · '+count+' equipes',$('gn'+i)?.value??cam.nomes_grupos?.[i]??key,'text','maxlength="40"');
 }).join('');
}
async function applyGroups(generate){
 await safe(async()=>{
   const n=Number(val('ng'));
   if(!Number.isInteger(n)||n<1||n>16)throw Error('Escolha de 1 a 16 grupos');
   const nomes=Array.from({length:n},(_,i)=>val('gn'+i).trim());
   if(generate&&!confirm('Criar partidas da primeira fase com os grupos atuais?'))return;
   const result=await post('/api/grupos',{cid,nomes,acao:generate?'gerar':'salvar'});
   cam.nomes_grupos=result.nomes;
   closeModal();phase='1ª Fase';roundFilter='Todas';groupBy=false;
   await renderClassification();
   notify(generate?result.partidas+' partidas criadas':'Grupos salvos');
 });
}
function exportModal(){modal('Exportar',`<button class="modal-option" onclick="chooseColumns()">${ico('form')} Selecionar colunas</button><button class="modal-option" onclick="notify('Fase selecionada: '+phase)">${ico('layers')} Selecionar fase</button><label class="field"><span>Imprimir</span>${sel('print-size',['Pequeno','Médio','Grande'],'Pequeno')}</label>`,`${btn('Excel / CSV','downloadCSV()')}${btn('Imprimir','window.print()')}`,'narrow')}
function chooseColumns(){modal('Selecionar colunas',`${['Escudo','Nome','Grupo','Jogadores','Técnico'].map(x=>`<label style="display:block;padding:10px"><input type="checkbox" checked> ${x}</label>`).join('')}`,`${btn('Voltar','exportModal()')}`,'narrow')}
function downloadCSV(){safe(async()=>{let rows=await api(`/api/registros?cid=${cid||0}&mod=equipes`);let csv='Nome;Informações\n'+rows.map(r=>[r.nome,r.detalhes].map(x=>'"'+String(x||'').replaceAll('"','""')+'"').join(';')).join('\n');let b=new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'});let a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='equipes_CNBTV.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1200);notify('Planilha CSV exportada')})}
function currentSportRule(){let id=cam?.modalidade||'futebol';return {...SPORT_PROFILES[id],...(cam?.regras_esporte||{})};}
function sportNum(v,def=0){const n=Number(v);return Number.isFinite(n)?n:def;}
function sportResultRow(pair,i){return `<div class="two sport-set-row"><label class="field"><span>Set ${i+1} — A</span><input id="sport-set-a-${i}" type="number" min="0" step="1" value="${esc(pair?.[0]??0)}"></label><label class="field"><span>Set ${i+1} — B</span><input id="sport-set-b-${i}" type="number" min="0" step="1" value="${esc(pair?.[1]??0)}"></label></div>`}
function sportResultsInputs(x){let rule=currentSportRule();if(rule.metodo==='sets'||rule.metodo==='tenis'){
 const sets=Array.from({length:rule.melhor_de},(_,i)=>x.sets?.[i]||['','']);
 return `<h3 style="margin:16px 0 8px">${rule.metodo==='tenis'?'Games por set':'Pontos por set'}</h3><p class="muted small">Preencha somente os sets disputados. Deixe os demais vazios.</p>${sets.map(sportResultRow).join('')}`;
 }
 if(rule.metodo==='xadrez')return `<div class="two"><label class="field"><span>Resultado A</span><select id="game-chess"><option value="" selected>Escolha o resultado</option><option value="1-0" ${x.gols1===1&&x.gols2===0?'selected':''}>1 – 0</option><option value="0-1" ${x.gols1===0&&x.gols2===1?'selected':''}>0 – 1</option><option value="0.5-0.5" ${x.gols1===.5&&x.gols2===.5?'selected':''}>½ – ½</option></select></label></div>`;
 return `<div class="two" style="margin-top:15px">${f('game-g1',rule.metodo==='alvo'?'Pontos A':rule.metodo==='placar'?'Placar A':'Resultado A',x.gols1??'0','number','min="0"')}${f('game-g2',rule.metodo==='alvo'?'Pontos B':rule.metodo==='placar'?'Placar B':'Resultado B',x.gols2??'0','number','min="0"')}</div>`;
}
async function editGame(id){const rule=currentSportRule();if(rule.metodo==='marca')return openAthleticResult();let r=ST_GAMES.find(x=>x.id===id)||{},x=rowExtra(r),names=ST_TEAMS.map(y=>y.nome);if(names.length<2){return modal('Adicionar partida',`<div class="notice">Cadastre pelo menos duas equipes/participantes em Configurações → Equipes.</div>`,`${btn('Abrir equipes','closeModal();openModule(\'equipes\',\'classification\')')}`,'medium')}
modal(id?'Editar partida':'Adicionar partida',`<div class="two"><label class="field">Equipe A${sel('game-a',names,r.nome||names[0])}</label><label class="field">Equipe B${sel('game-b',names,x.adversario||names[1]||names[0])}</label></div>${sportResultsInputs(x)}<div class="two" style="margin-top:15px"><label class="field">Fase${sel('game-p',[...new Set(['1ª Fase','2ª Fase','3ª Fase','Final',phase,x.fase].filter(Boolean))],x.fase||(id?'1ª Fase':phase))}</label><label class="field">Status${sel('game-status',['Agendado','Em andamento','Encerrado','Não realizado'],x.status||'Agendado')}</label></div><div class="notice">${esc(rule.descricao)}<br><small>${esc(rule.observacao)}</small></div>`,`${btn('Cancelar','closeModal()','muted')}${btn('Salvar partida',`saveGame(${id||'null'})`)}`,'medium')}
async function saveGame(id){await safe(async()=>{if(val('game-a')===val('game-b'))throw Error('Escolha dois participantes diferentes');let rule=currentSportRule(),old=ST_GAMES.find(x=>x.id===id),x=old?rowExtra(old):{},extra={...x,adversario:val('game-b'),fase:val('game-p'),status:val('game-status')};
 if(rule.metodo==='sets'||rule.metodo==='tenis'){
  extra.sets=[];
  for(let i=0;i<rule.melhor_de;i++){
   let a=val('sport-set-a-'+i),b=val('sport-set-b-'+i);
   if(a===''&&b==='')continue;
   if(a===''||b==='')throw Error('Preencha os dois resultados do set '+(i+1));
   extra.sets.push([Number(a),Number(b)]);
  }
  extra.gols1=extra.sets.filter(p=>p[0]>p[1]).length;extra.gols2=extra.sets.filter(p=>p[1]>p[0]).length;
 }else if(rule.metodo==='xadrez'){
  let code=val('game-chess');if(extra.status==='Encerrado'&&!code)throw Error('Selecione o resultado da partida');
  let pair=code?code.split('-').map(Number):[0,0];extra.gols1=pair[0];extra.gols2=pair[1];
 }else{extra.gols1=Number(val('game-g1'));extra.gols2=Number(val('game-g2'));}
 await post('/api/registro/salvar',{cid,mod:'partidas',id,nome:val('game-a'),extra});closeModal();await renderClassification();notify('Partida salva e classificação atualizada');})}
function sportRuleLine(){const r=currentSportRule();return `<div class="settingline"><span class="icon-area">${ico('form')}</span><span>Regulamento da modalidade <span class="muted small">${esc(r.nome)} — ${esc(r.metodo)}</span></span><button onclick="openSportRules()">Personalizar regras</button></div>`}
function openSportRules(){const r=currentSportRule();const numeric=[['pontos_vitoria','Pontos por vitória'],['pontos_empate','Pontos por empate'],['pontos_derrota','Pontos por derrota'],['periodos','Quantidade de períodos'],['minutos_periodo','Minutos por período'],['melhor_de','Melhor de quantos sets'],['alvo_regular','Pontos do set normal'],['alvo_decisivo','Pontos do set decisivo'],['vantagem','Vantagem mínima'],['pontos_alvo','Alvo de pontos']];let needed=r.metodo==='sets'||r.metodo==='tenis'?['pontos_vitoria','pontos_empate','pontos_derrota','melhor_de','alvo_regular','alvo_decisivo','vantagem']:r.metodo==='marca'?[]:r.metodo==='alvo'?['pontos_vitoria','pontos_empate','pontos_derrota','pontos_alvo']:['pontos_vitoria','pontos_empate','pontos_derrota','periodos','minutos_periodo'];if(r.metodo==='xadrez')needed=['pontos_vitoria','pontos_empate','pontos_derrota'];let rows=numeric.filter(([k])=>needed.includes(k)).map(([k,label])=>f('rule-'+k,label,r[k],'number','min="0" step="'+(k.startsWith('pontos_')&&k!=='pontos_alvo'?'0.5':'1')+'"')).join('');modal('Regulamento • '+r.nome,`<div class="notice">${esc(r.descricao)}<br>${esc(r.observacao)}<br><strong>Regras iniciais editáveis pela organização; não são regulamentos oficiais certificados.</strong></div><div class="rule-grid">${rows}</div><label class="field"><span>Permite empate?</span><select id="rule-empate"><option value="sim" ${r.permite_empate?'selected':''}>Sim</option><option value="nao" ${!r.permite_empate?'selected':''}>Não</option></select></label>${r.metodo==='marca'?`<div class="two"><label class="field"><span>Critério</span>${sel('rule-marca',['tempo','distancia'],r.tipo_marca)}</label><label class="field"><span>Unidade</span>${sel('rule-unidade',['s','ms','m','cm','pontos'],r.unidade)}</label></div>`:''}${ta('rule-obs','Observações da competição',r.observacao)}`,`${btn('Cancelar','closeModal()','muted')}${btn('Salvar regulamento','saveSportRules()')}`,'medium')}
async function saveSportRules(){await safe(async()=>{const r=currentSportRule();let update={};for(const k of ['pontos_vitoria','pontos_empate','pontos_derrota','periodos','minutos_periodo','melhor_de','alvo_regular','alvo_decisivo','vantagem','pontos_alvo']){let el=$('rule-'+k);if(el){if(el.value==='')throw Error('Preencha '+k);update[k]=Number(el.value)}}update.permite_empate=val('rule-empate')==='sim';update.observacao=val('rule-obs');if($('rule-marca'))update.tipo_marca=val('rule-marca');if($('rule-unidade'))update.unidade=val('rule-unidade');const dados={regras_esporte:{...r,...update}};await post('/api/campeonato/salvar',{id:cid,dados});Object.assign(cam,dados);closeModal();await renderSettings();notify('Regulamento salvo para este campeonato')})}
async function renderAthletics(){ST_TEAMS=await api(`/api/registros?cid=${cid}&mod=equipes`);const marks=await api(`/api/registros?cid=${cid}&mod=resultado`);const rule=currentSportRule();let grp={};for(const r of marks){let x=rowExtra(r),prova=x.prova||'Prova';(grp[prova]??=[]).push({id:r.id,nome:r.nome,marca:x.marca,criterio:x.criterio||rule.tipo_marca,unidade:x.unidade||rule.unidade})}const sections=Object.entries(grp).map(([n,rows])=>{const crit=rows[0]?.criterio||'tempo';rows.sort((a,b)=>(crit==='tempo'?a.marca-b.marca:b.marca-a.marca));return `<section class="card standings-card"><h3 class="group-title">${esc(n)} • ${crit==='tempo'?'Menor tempo vence':'Maior marca vence'}</h3><div class="table-scroll"><table class="standings"><thead><tr><th>POS</th><th>PARTICIPANTE</th><th>MARCA</th><th>UNIDADE</th></tr></thead><tbody>${rows.map((x,i)=>`<tr><td>${i+1}</td><td>${esc(x.nome)}</td><td>${esc(x.marca)}</td><td>${esc(x.unidade)}</td></tr>`).join('')}</tbody></table></div></section>`}).join('');APP.innerHTML=champLayout(`<div class="card" style="padding:22px"><h2>Resultados de atletismo</h2><p>Registre marcas por prova. ${esc(rule.descricao)}</p>${btn('Adicionar marca','openAthleticResult()')}${btn('Regulamento','openSportRules()','muted')}</div>${sections||'<div class="notice">Nenhuma marca registrada.</div>'}`,'Classificação');}
async function openAthleticResult(){const names=ST_TEAMS.map(x=>x.nome);if(!names.length){notify('Cadastre os participantes em Equipes');return;}let r=currentSportRule();modal('Resultado de atletismo',`<label class="field"><span>Participante</span>${sel('mark-name',names)}</label>${f('mark-prova','Prova (ex.: 100 metros)','100 metros')}<div class="two"><label class="field"><span>Critério${sel('mark-criterio',['tempo','distancia'],r.tipo_marca)}</span></label><label class="field"><span>Unidade${sel('mark-unidade',['s','ms','m','cm'],r.unidade==='pontos'?'s':r.unidade)}</span></label></div>${f('mark-marca','Marca',0,'number','min="0" step="any"')}`,`${btn('Cancelar','closeModal()','muted')}${btn('Salvar marca','saveAthleticResult()')}`,'medium')}
async function saveAthleticResult(){await safe(async()=>{let extra={prova:val('mark-prova'),criterio:val('mark-criterio'),unidade:val('mark-unidade'),marca:Number(val('mark-marca'))};await post('/api/registro/salvar',{cid,mod:'resultado',nome:val('mark-name'),extra});closeModal();await renderAthletics();notify('Marca registrada')})}
// Configurações — tela cheia com todos os blocos das imagens, na mesma ordem.
let pendingImages={};
function settingSection(title,inside){return `<section class="settings-section"><h3>${title}</h3>${inside}</section>`}
function simpleLine(k,action='Editar',i='form',label=null){return line(label||CATALOG[k],k,action,i)}
function pickImg(id,current,rect=false){return `<label class="${rect?'wide-upload':'mini-upload'}" title="Clique para selecionar imagem"><span id="${id}-preview">${current?`<img src="${esc(current)}" alt="Imagem de capa">`:`<span style="text-align:center;font-size:${rect?'15':'13'}px">${rect?'＋<br>Imagem de capa<br>1600×533':id==='cfg-logo'?logo(22):'＋<br>Imagem<br>200×240'}</span>`}</span><input type="file" accept="image/jpeg,image/png,image/webp" style="display:none" onchange="uploadImage(this,'${id}')"></label>`}
async function uploadImage(input,id){await safe(async()=>{let file=input.files?.[0];if(!file)return;if(file.size>2900000)throw Error('Imagem deve ter no máximo 3 MB');let data=await new Promise((resolve,reject)=>{let reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(file)});let r=await post('/api/imagem',{data});pendingImages[id]=r.url;let el=$(id+'-preview');if(el)el.innerHTML=`<img src="${r.url}" style="width:100%;height:100%;object-fit:contain">`;notify('Imagem carregada. Salve o cadastro para confirmar.')})}
function option(id,label,values,c){return `<div class="option-row"><label>${esc(label)}</label>${sel(id,values,c?.[id]||'')}</div>`}
function renderSettings(){if(!cam)return enter();pendingImages={};let c=cam;
let basic=settingSection('Dados básicos',`<div class="picture-input">${pickImg('cfg-logo',c.logo)}<div class="input-2">${f('cfg-titulo','Título',c.titulo)}<div style="height:10px"></div>${f('cfg-subtitulo','Subtítulo',c.subtitulo)}</div></div><div class="sport-settings"><label class="field"><span>Modalidade do campeonato único</span><select id="cfg-modalidade">${MODALIDADES.map(([id,label])=>`<option value="${id}" ${id===(c.modalidade||'futebol')?'selected':''}>${esc(label)}</option>`).join('')}</select></label><small class="muted">A troca da modalidade não converte automaticamente regras e estatísticas existentes.</small></div>${pickImg('cfg-capa',c.capa||'',true)}${ta('cfg-descricao','Descrição',c.descricao)}<div class="date-input">${ico('calendar')}${f('cfg-inicio','Data de início',c.inicio,'date')}<button class="linkbtn" style="color:#ef4352;font-size:24px" onclick="$('cfg-inicio').value=''">×</button></div><div class="date-input">${ico('calendar')}${f('cfg-termino','Data de término',c.termino,'date')}<button class="linkbtn" style="color:#ef4352;font-size:24px" onclick="$('cfg-termino').value=''">×</button></div>${simpleLine('contatos','Editar','person')}${simpleLine('cores','Editar','layers','Cor')}${sportRuleLine()}${simpleLine('premiacoes','Editar','trophy')}${simpleLine('anexos','Editar','form')}<p style="margin:20px 0 9px">Localização</p><label style="display:block;padding:8px 0"><input name="cfg-tipo" type="radio" value="internet" ${c.tipo_local==='internet'?'checked':''}> Campeonato disputado na internet</label><label style="display:block;padding:8px 0"><input name="cfg-tipo" type="radio" value="presencial" ${c.tipo_local!=='internet'?'checked':''}> Campeonato disputado presencialmente</label><div style="margin:12px 0 0 38px"><button class="linkbtn" onclick="openModule('localizacao','settings')">Definir localização</button></div>`);
let plan=`<div class="card plan"><div class="plan-title">Plano de testes CNBTV</div><div class="plan-body"><p>✓ Ambiente local e gratuito para testes</p><p>✓ Sem anúncios ou cobranças nesta versão</p>${btn('Ver planos','page=\'plans\';render()','muted')}</div></div>`;
let campeonato=settingSection('Campeonato',[
 ['equipes','Equipes','teams'],['jogadores','Jogadores','person'],['grupos','Grupos','layers'],['fases','Fases','layers'],['arbitragem','Arbitragem','person'],['locais','Locais','pin'],['criterios','Critério de classificação','form'],['inscricoes','Editar inscrições','form'],['ranking','Ranking de jogadores','chart'],['resultado','Resultado do campeonato','trophy']].map(([k,label,i])=>`<div class="settingline"><span class="icon-area">${ico(i)}</span><span>${label}${k==='equipes'||k==='jogadores'?` <span class="muted small" id="count-${k}"></span>`:''}</span><button onclick="openModule('${k}','settings')">Editar</button></div>`).join(''));
let visibility=settingSection('Publicação e comunidade',`<div class="settingline"><span class="grow">Campeonato Privado <span class="muted small" style="display:block">Acessível apenas com o link</span></span>${switcher('cfg-privado',c.privado,'Campeonato Privado')}</div><div class="settingline"><span class="grow">Status do Campeonato</span>${sel('cfg-status',['Em preparação','Em andamento','Encerrado','Suspenso'],c.status)}</div>${simpleLine('patrocinadores','Editar','handshake')}${simpleLine('enquetes','Editar','form')}${simpleLine('nomes_datas','Editar','form')}`);
let people=settingSection('Controle dos usuários',`${simpleLine('moderadores','Editar','users')}${simpleLine('visualizacoes','Mostrar','chart')}${simpleLine('seguidores','Editar','users')}<div class="settingline"><span class="grow">Mídias dos usuários <small class="muted" style="display:block">Visitantes podem enviar mídias (publicadas após moderação)</small></span>${switcher('cfg-midias',c.midias,'Mídias de visitantes')}</div><div class="settingline"><span class="grow">Permitir que os usuários enviem comentários</span>${switcher('cfg-comentarios',c.comentarios,'Comentários')}</div>`);
let reports=settingSection('Imprimir Relatórios',[['relatorio_equipes','Equipes'],['relatorio_jogadores','Jogadores'],['carteirinhas','Carteirinhas'],['sumula','Súmula'],['partidas','Partidas'],['classificacao','Classificação'],['relatorio_ranking','Ranking de jogadores']].map(([k,n])=>line(n,k,'Imprimir','printer',`reportModal('${k}')`)).join(''));
let sport=settingSection('Configurações do esporte',[
 ['pontos_vitoria','Pontos por Vitória',['0','1','2','3','4','5']],['pontos_empate','Pontos por empate',['0','1','2','3']],['pontos_derrota','Pontos por derrota',['0','1','2','3']],['vermelho','Suspensão automática (Cartão Vermelho)',['Não','1 vermelho','2 vermelhos']],['amarelo','Suspensão automática (Cartão Amarelo)',['Não','2 amarelos','3 amarelos','5 amarelos']],['azul','Suspensão automática (Cartão Azul)',['Não','1 azul','2 azuis']],['tempo_suspensao','Tempo de suspensão',['Definir manualmente','1 partida','2 partidas','3 partidas']],['somar_cartoes','Suspensão automática',['Somar cartões de todas as fases','Zerar cartões a cada fase']],['contagem_jogos','Contagem de Jogos',['Jogadores titulares e reservas','Somente jogadores titulares']]
 ].map(([key,title,options])=>`<div class="option-row"><label>${title}</label>${sel('cfg-'+key,options,c[key])}</div>`).join(''));
let advanced=settingSection('Opções avançadas',`${line('HTML de incorporação','html','Compartilhar','screen')}${line('API JSON','api','Mostrar','layers')}`);
APP.innerHTML=fullPage('Configurações',basic+plan+campeonato+visibility+people+reports+sport+advanced+`<div style="text-align:center;margin:14px">${btn('Remover campeonato','notify(\'Exclusão protegida nesta versão visual\')','red')}</div><div class="savebar"><span class="statusline">Alterações deste campeonato</span>${btn('Salvar configurações','saveSettings()')}</div>`);updateCounters()}
async function updateCounters(){if(page!=='settings')return;for(let k of ['equipes','jogadores']){try{let x=await api(`/api/registros?cid=${cid}&mod=${k}`);let el=$('count-'+k);if(el)el.textContent='('+x.length+')'}catch{}}}
async function saveSettings(){await safe(async()=>{let fields=['modalidade','titulo','subtitulo','descricao','inicio','termino','status','pontos_vitoria','pontos_empate','pontos_derrota','vermelho','amarelo','azul','tempo_suspensao','somar_cartoes','contagem_jogos'];let dados={};fields.forEach(k=>dados[k]=val('cfg-'+k));for(let k of ['privado','midias','comentarios'])dados[k]=$('cfg-'+k).checked;dados.tipo_local=document.querySelector('input[name="cfg-tipo"]:checked')?.value||'presencial';dados.logo=pendingImages['cfg-logo']||cam.logo||'';dados.capa=pendingImages['cfg-capa']||cam.capa||'';await post('/api/campeonato/salvar',{id:cid,dados});Object.assign(cam,dados);notify('Configurações salvas no banco da CNBTV')})}
function reportModal(k){modal('Imprimir '+CATALOG[k],`<p>Configurações para o relatório <b>${esc(CATALOG[k])}</b></p><button class="modal-option" onclick="chooseColumns()">${ico('form')}Selecionar colunas</button><label class="field"><span>Formato de impressão</span>${sel('page-size',['Pequeno','Médio','Grande'],'Pequeno')}</label><div class="notice">Use a impressão do navegador para salvar como PDF. O modelo avançado das súmulas será detalhado depois.</div>`,`${btn('Fechar','closeModal()','muted')}${btn('Imprimir','window.print()')}`,'medium')}
// Cadastros — reaproveita criação, edição, exclusão e SQLite da V1.
let parentModule=null;
async function openModule(k,origin='settings'){await safe(async()=>{if(!CATALOG[k])throw Error('Módulo não encontrado');if(origin==='module')parentModule=mod;mod=k;moduleOrigin=origin;if(origin==='global')modCid=0;else if(origin!=='module')modCid=cid;page=origin==='global'?'global-module':'module';await loadRows();render()})}
async function loadRows(){currentRows=await api(`/api/registros?cid=${modCid}&mod=${mod}`)}
function moduleIcon(r){let e=rowExtra(r);let url=e.foto||e.escudo||e.imagem||'';return `<div class="avatar">${url?`<img src="${esc(url)}" alt="Foto">`:esc((r.nome||'').slice(0,2).toUpperCase())}</div>`}

// Dados oficiais derivados das partidas com status Encerrado (não confundir
// com registros de rankings personalizados mantidos no cadastro anterior).
function rankPlayerItem(p){
 const head=p.foto?`<img class="rank-photo" src="${esc(p.foto)}" alt="Foto do atleta">`:`<span class="rank-photo rank-placeholder">${esc((p.nome||'?').slice(0,2).toUpperCase())}</span>`;
 return `<div class="rank-entry" data-name="${esc((p.nome||'').toLowerCase())}" data-gols="${p.gols}" data-jogos="${p.jogos}" data-amarelos="${p.amarelos}" data-vermelhos="${p.vermelhos}" data-expulsoes="${p.expulsoes}"><div class="rank-person">${head}<span><b>${esc(p.nome)}</b><small>${esc(p.equipe||'Equipe não informada')}${p.camisa?' • Nº '+esc(p.camisa):''}</small></span></div><div class="rank-numbers"><span title="Gols marcados"><small>Gols</small><b>${p.gols}</b></span><span title="Jogos disputados"><small>Jogos</small><b>${p.jogos}</b></span><span title="Cartões amarelos"><small>🟨 CA</small><b>${p.amarelos}</b></span><span title="Cartões vermelhos diretos"><small>🟥 CV</small><b>${p.vermelhos}</b></span><span title="Expulsões (vermelho ou segundo amarelo)"><small>Exp.</small><b>${p.expulsoes}</b></span><span title="Gols contra"><small>Contra</small><b>${p.gols_contra}</b></span></div></div>`;
}
function rankRefresh(){
 const holder=document.getElementById('rank-rows'), search=document.getElementById('rank-search');if(!holder)return;
 const query=(search?.value||'').toLocaleLowerCase('pt-BR').trim(), sort=document.getElementById('rank-sort')?.value||'gols';
 const rows=[...holder.querySelectorAll('.rank-entry')];
 rows.sort((a,b)=>sort==='nome'?a.dataset.name.localeCompare(b.dataset.name,'pt-BR'):Number(b.dataset[sort])-Number(a.dataset[sort])||a.dataset.name.localeCompare(b.dataset.name,'pt-BR'));
 rows.forEach(el=>{holder.append(el);el.hidden=!!query&&!el.dataset.name.includes(query)});
 const total=rows.filter(el=>!el.hidden).length, counter=document.getElementById('rank-found');if(counter)counter.textContent=`${total} de ${rows.length} atletas`;
}
function rankingAutomatic(data){
 const people=data.jogadores||[];
 return `<section class="rank-auto card card-pad" aria-label="Ranking automático de jogadores"><h2>Estatísticas oficiais dos jogadores</h2><p class="muted small">Atualizadas automaticamente quando a partida é encerrada. Correções e reaberturas são refletidas sem duplicar gols ou cartões.</p><div class="rank-info"><b>${data.total_jogadores} jogadores</b><span>${data.partidas_encerradas} partidas encerradas</span>${data.gols_sem_autor?`<span>⚽ ${data.gols_sem_autor} gol(s) sem autor — não atribuídos a atletas</span>`:''}</div>
 <div class="rank-filters"><label>Buscar jogador<input id="rank-search" placeholder="Nome do atleta" oninput="rankRefresh()"></label><label>Ordenar por<select id="rank-sort" onchange="rankRefresh()"><option value="gols">Artilharia (gols)</option><option value="jogos">Jogos</option><option value="amarelos">Cartões amarelos</option><option value="vermelhos">Cartões vermelhos</option><option value="expulsoes">Expulsões</option><option value="nome">Nome (A–Z)</option></select></label></div>
 <div id="rank-found" class="small muted">${people.length} de ${people.length} atletas</div><div id="rank-rows" class="rank-rows">${people.map(rankPlayerItem).join('')||'<p class="empty">Ainda não há atletas cadastrados neste campeonato. Cadastre jogadores para visualizar o ranking.</p>'}</div></section>`;
}
function moduleToolbar(){return `<div class="row" style="margin-bottom:14px;gap:6px;flex-wrap:wrap"><div class="grow"><div class="inside-search"><input id="quick-name" aria-label="Nome" placeholder="${mod==='jogadores'?'Nome do jogador':mod==='equipes'?'Nome da equipe':'Nome / título'}" onkeydown="if(event.key==='Enter')editRecord(null, this.value)"><button class="btn navy pill" onclick="editRecord(null,val('quick-name'))">Adicionar</button></div><div class="counter">Total: ${currentRows.length}</div>${mod==='equipes'&&modContext!=='global'?`<label class="field" style="max-width:220px">Grupos por fase${sel('mod-phase',['1ª Fase','2ª Fase','3ª Fase'],phase)}</label>`:''}</div></div>`}
function fullModuleToolbar(){return `<div class="row" style="justify-content:flex-end;margin-bottom:12px"> <button class="btn icon-btn" title="Imprimir" onclick="reportModal('relatorio_${mod==='jogadores'?'jogadores':'equipes'}')">${ico('printer')}</button><button class="btn icon-btn" title="Exportar" onclick="exportModal()">${ico('upload')}</button><button class="btn icon-btn" title="Mais opções" onclick="moduleMore()">⋮</button></div>`}
async function renderModule(){await loadRows();let title=CATALOG[mod]||mod;
if(['inscricoes'].includes(mod)){let content=`<div class="inside-content"><div class="card card-pad"><h3>Formulário</h3><button class="modal-option" onclick="openModule('formulario_equipes','${page==='global-module'?'global':'module'}')">${ico('form')}Editar formulário das equipes <span class="muted">Editar</span></button><button class="modal-option" onclick="openModule('formulario_jogadores','${page==='global-module'?'global':'module'}')">${ico('form')}Editar formulário dos jogadores <span class="muted">Editar</span></button></div></div>`;APP.innerHTML=page==='global-module'?workspace(content):fullPage('Editar inscrições',content);return}
if(mod==='ranking' && page==='module' && modCid>0){
 const stats=await api(`/api/ranking/jogadores?cid=${modCid}`);
 const manual=currentRows.length?currentRows.map(r=>`<div class="record-row" tabindex="0" onclick="editRecord(${r.id})" onkeydown="if(event.key==='Enter')editRecord(${r.id})">${moduleIcon(r)}<div class="grow"><h4>${esc(r.nome)}</h4><p class="small">${rowDetails(r)}</p></div>${ico('users')}</div>`).join(''):'<div class="empty">Nenhum ranking personalizado cadastrado. O ranking automático acima funciona sem criar registros manualmente.</div>';
 const extras=`<section class="card card-pad rank-manual"><h3>Rankings personalizados (cadastro manual)</h3><p class="muted small">Esta área mantém o botão Adicionar e os registros que você já criava.</p>${moduleToolbar()}<div class="record-list">${manual}</div></section>`;
 APP.innerHTML=fullPage(title,`<div class="inside-content">${fullModuleToolbar()}${rankingAutomatic(stats)}${extras}</div>`);return;
}
let isReadOnly=['api','html','visualizacoes'].includes(mod);let items=currentRows.length?currentRows.map(r=>`<div class="record-row" tabindex="0" onclick="editRecord(${r.id})" onkeydown="if(event.key==='Enter')editRecord(${r.id})">${moduleIcon(r)}<div class="grow"><h4>${esc(r.nome)}</h4><p class="small">${rowDetails(r)}</p></div>${ico('users')}</div>`).join(''):`<div class="empty">${mod==='equipes'?'Nenhuma equipe cadastrada neste espaço.':mod==='jogadores'?'Nenhum jogador cadastrado neste espaço.':'Nenhum registro cadastrado ainda.'}<p class="small">Clique em Adicionar para iniciar.</p></div>`;
let body=`<div class="inside-content">${page==='module'?fullModuleToolbar():''}${isReadOnly?`<div class="notice">${mod==='api'?'API local disponível em /api/campeonatos e /api/registros': 'Área disponível para visualização. Integração externa em etapa futura.'}</div>`:''}<div class="card card-pad">${moduleToolbar()}${mod==='jogadores'&&page==='global-module'?'<p class="small muted">Cadastro geral. Elencos dos campeonatos são gerenciados dentro de cada campeonato.</p>':''}<div class="record-list">${items}</div></div></div>`;
APP.innerHTML=page==='global-module'?workspace(body):fullPage(title,body)}
function rowDetails(r){let x=rowExtra(r);if(mod==='equipes')return esc((x.grupo?'Grupo - '+x.grupo+'   ':'')+(x.tecnico?'• Técnico: '+x.tecnico:'')+(x.jogadores?' • '+x.jogadores+' jogadores':''));if(mod==='jogadores')return esc([x.apelido,x.posicao,x.camisa?'Camisa '+x.camisa:''].filter(Boolean).join(' • '));if(mod==='arbitragem')return esc(x.funcao||'');return esc(r.detalhes||'')}
function moduleMore(){openPopup([{title:'Importar equipes',icon:'upload',fn:'importModal()'},{title:'Exportar',icon:'printer',fn:'exportModal()'},{title:'Criar registro',icon:'plus',fn:'editRecord()'}])}
function importModal(){modal('Importar equipes',`<button class="modal-option" onclick="importFrom(0)">${ico('users')}Selecionar do usuário</button><button class="modal-option" onclick="selectChampForImport()">${ico('trophy')}Selecionar de um campeonato</button>`,'','medium')}
async function importFrom(fromCid){await safe(async()=>{let list=await api(`/api/registros?cid=${fromCid}&mod=equipes`);modal('Selecionar equipes para importar',`${list.length?list.map(r=>`<button class="modal-option" onclick="copyTeam(${r.id},${fromCid})">${ico('teams')}${esc(r.nome)}<span class="muted" style="margin-left:auto">Adicionar</span></button>`).join(''):'<div class="empty">Nenhuma equipe encontrada nesta origem.</div>'}`,`${btn('Voltar','importModal()','muted')}`)})}
function selectChampForImport(){modal('Selecionar de um campeonato',cams.filter(c=>c.id!==cid).map(c=>`<button class="modal-option" onclick="importFrom(${c.id})">${ico('trophy')}${esc(c.titulo)}</button>`).join('')||'<p>Nenhum outro campeonato foi criado.</p>','','medium')}
async function copyTeam(id,fromCid){await safe(async()=>{let list=await api(`/api/registros?cid=${fromCid}&mod=equipes`);let item=list.find(x=>x.id===id);if(!item)return;let existing=await api(`/api/registros?cid=${modCid}&mod=equipes`);if(existing.some(x=>x.nome.toLowerCase()===item.nome.toLowerCase()))return notify('Equipe já incluída');await post('/api/registro/salvar',{cid:modCid,mod:'equipes',nome:item.nome,detalhes:item.detalhes,extra:rowExtra(item)});closeModal();openModule('equipes',moduleOrigin);notify('Equipe importada')})}
function recordFields(r){let e=rowExtra(r),name=r.nome||'';pendingImages={};let pic=(key,old)=>pickImg('rec-'+key,old||'');let n=f('rec-nome',mod==='equipes'?'Nome da equipe':mod==='jogadores'?'Nome do jogador':mod==='patrocinadores'?'Título':mod==='locais'?'Título':'Nome / Título',name);let out='';
if(mod==='equipes')out=`<div class="player-field">${pic('escudo',e.escudo)}<div>${n}</div></div><div style="margin-top:13px">${f('rec-tecnico','Técnico',e.tecnico||'')}</div><div style="margin-top:15px;max-width:250px"><label class="field">Grupo da primeira fase${sel('rec-grupo',['Sem grupo',...'ABCDEFGHIJKLMNOP'.split('')],e.grupo||'Sem grupo')}</label></div><button class="modal-option" onclick="openTeamPlayers()">${ico('users')}Jogadores</button><button class="modal-option" onclick="openTeamStaff()">${ico('gear')}Equipe Técnica</button>`;
else if(mod==='jogadores')out=`<div class="player-field">${pic('foto',e.foto)}<div>${n}<div style="margin-top:10px">${f('rec-apelido','Apelido',e.apelido||'')}</div></div></div><div style="margin-top:12px">${f('rec-posicao','Posição do jogador',e.posicao||'')}</div><div class="two" style="margin-top:12px">${f('rec-camisa','Nº da camisa/registro',e.camisa||'')}${f('rec-documento','Documento',e.documento||'')}</div><div class="two" style="margin-top:12px">${f('rec-nascimento','Data de nascimento',e.nascimento||'','date')}${f('rec-telefone','Telefone',e.telefone||'')}</div><button class="modal-option" onclick="statsModal()">${ico('chart')}Estatísticas do campeonato</button><button class="modal-option" onclick="transferModal()">${ico('users')}Transferir jogador</button>`;
else if(mod==='arbitragem')out=`<div class="player-field">${pic('foto',e.foto)}<div>${n}<div style="margin-top:12px">${f('rec-funcao','Função',e.funcao||'')}</div></div></div>`;
else if(mod==='patrocinadores')out=`<div class="player-field">${pic('imagem',e.imagem)}<div>${n}</div></div><h4 style="margin:24px 0 8px">Banner do aplicativo (805×453)</h4>${pickImg('rec-banner',e.banner,true)}`;
else if(mod==='locais'||mod==='localizacao')out=`${n}<div style="margin-top:13px">${ta('rec-endereco','Endereço',e.endereco||'')}</div><div class="mutedbox" style="margin-top:18px;min-height:160px"><h3>Localização</h3><p>Campo reservado para exibir o mapa interativo quando essa integração for implementada.</p><small class="muted">Informe o endereço acima e salve para guardar o local.</small></div>`;
else if(mod==='ranking'||mod==='resultado')out=`${n}<div style="margin-top:15px"><label class="field">Tipo${sel('rec-tipo',['Quadro de medalhas','Ranking'],e.tipo||'Ranking')}</label></div>`;
else if(mod==='grupos')out=`${n}<div style="margin-top:15px"><label class="field">Fase${sel('rec-fase',['1ª Fase','2ª Fase','3ª Fase'],e.fase||'1ª Fase')}</label></div>`;
else if(mod==='fases')out=`${n}<div style="margin-top:15px">${f('rec-etapa','Ordem da fase',e.etapa||'1','number')}</div>`;
else if(mod==='formulario_equipes'||mod==='formulario_jogadores')out=`<div class="notice">Configure a etiqueta e o tipo do campo do formulário.</div>${n}${ta('rec-descricao','Descrição',r.detalhes||'')}<div style="margin-top:12px"><label class="field">Tipo de campo${sel('rec-tipo',['Texto','Anexo','Número decimal','Número inteiro','Data','Caixa de seleção'],e.tipo||'Texto')}</label></div><p><label><input type="checkbox" id="rec-publico" ${e.publico?'checked':''}> Deixar informação pública</label></p><p><label><input type="checkbox" id="rec-obrigatorio" ${e.obrigatorio?'checked':''}> Campo obrigatório</label></p>`;
else out=`${n}<div style="margin-top:12px">${ta('rec-detalhes','Observações',r.detalhes||'')}</div>`;
return out}
function editRecord(id=null,preset=''){selectedRecord=id;let r=currentRows.find(x=>x.id===id)||{nome:preset||'',detalhes:'',extra:'{}'};let body=recordFields(r);let foot=`${id?btn('Remover',`deleteRecord(${id})`,'red'):btn('Cancelar','closeModal()','muted')}${btn('Salvar',`saveRecord(${id||'null'})`)}`;modal((id?'Editar ':'Novo registro • ')+CATALOG[mod],body,foot);}
let playerModSnapshot=null;
function openTeamPlayers(){playerModSnapshot={mod,modCid,moduleOrigin,selectedRecord};closeModal();openModule('jogadores','module')}
function openTeamStaff(){playerModSnapshot={mod,modCid,moduleOrigin,selectedRecord};closeModal();openModule('equipe_tecnica','module')}
async function saveRecord(id){await safe(async()=>{let r=currentRows.find(x=>x.id===id)||{extra:'{}'};let x=rowExtra(r);let nome=val('rec-nome').trim();if(!nome)throw Error('Informe o nome');let detalhes=val('rec-detalhes')||val('rec-descricao')||r.detalhes||'';
const keys={equipes:['tecnico','grupo'],jogadores:['apelido','posicao','camisa','documento','nascimento','telefone'],arbitragem:['funcao'],locais:['endereco'],localizacao:['endereco'],ranking:['tipo'],resultado:['tipo'],grupos:['fase'],fases:['etapa'],formulario_equipes:['tipo'],formulario_jogadores:['tipo']};for(let k of keys[mod]||[])x[k]=val('rec-'+k);for(let [k,id2] of [['escudo','rec-escudo'],['foto','rec-foto'],['imagem','rec-imagem'],['banner','rec-banner']])if(pendingImages[id2])x[k]=pendingImages[id2];if(mod.startsWith('formulario_')){x.publico=$('rec-publico').checked;x.obrigatorio=$('rec-obrigatorio').checked}
await post('/api/registro/salvar',{cid:modCid,mod,id,nome,detalhes,extra:x});closeModal();await loadRows();await renderModule();notify('Registro salvo no banco')})}
async function deleteRecord(id){if(!confirm('Remover este registro?'))return;await safe(async()=>{await post('/api/registro/excluir',{cid:modCid,mod,id});closeModal();await renderModule();notify('Registro removido')})}
async function statsModal(){let r=currentRows.find(x=>x.id===selectedRecord);let s=rowExtra(r||{extra:'{}'}).estatisticas||{};modal('Estatísticas do campeonato',`${[['gols','Gols'],['jogos','Jogos'],['amarelos','C. AM.'],['vermelhos','C. VER.'],['faltas','Falta'],['assistencias','Assistências'],['goleiro','Goleiro'],['avaliacao','Avaliação']].map(([id,label])=>`<div style="margin:9px 0">${f('stat-'+id,label,s[id]||'0','number')}</div>`).join('')}`,`${btn('Voltar','editRecord(selectedRecord)','muted')}${btn('Salvar','saveStats()')}`,'narrow')}
async function saveStats(){await safe(async()=>{let r=currentRows.find(x=>x.id===selectedRecord);if(!r){notify('Salve primeiro o jogador');return}let e=rowExtra(r);e.estatisticas={};for(let k of ['gols','jogos','amarelos','vermelhos','faltas','assistencias','goleiro','avaliacao'])e.estatisticas[k]=val('stat-'+k);await post('/api/registro/salvar',{cid:modCid,mod:'jogadores',id:r.id,nome:r.nome,detalhes:r.detalhes,extra:e});await loadRows();editRecord(r.id);notify('Estatísticas salvas')})}
async function transferModal(){if(modCid===0)return notify('Transferências são feitas dentro do campeonato.');let teams=await api(`/api/registros?cid=${modCid}&mod=equipes`);modal('Transferir jogador',teams.length?teams.map(t=>`<button class="modal-option" onclick="chooseTransfer(${t.id})">${ico('users')}${esc(t.nome)}</button>`).join(''):'<p>Não há equipes cadastradas no campeonato.</p>','','narrow')}
async function chooseTransfer(id){let teams=await api(`/api/registros?cid=${modCid}&mod=equipes`);let t=teams.find(x=>x.id===id);if(!t)return;notify('Destino selecionado: '+t.nome+' • confirmação funcional em etapa futura');closeModal()}
function renderOrganizer(){let p=PROFILE;let def=(k,fall='')=>esc(p[k]||fall);let body=`<div class="inside-content">${settingSection('Preenchimento do perfil',`<div class="row"><div class="grow" style="height:12px;background:#e8edf5;border-radius:12px"><div style="background:var(--navy);width:25%;height:12px;border-radius:12px"></div></div><strong>25%</strong></div><div class="notice">Complete o cadastro para facilitar que o organizador seja encontrado.</div>`)}${settingSection('Página do organizador',`<div class="row"><div class="grow"><b>◉ Página do organizador</b><p class="muted small">CNBTV Campeonatos • versão local</p></div></div><div class="two">${btn('Abrir','notify(\'Página pública em preparação\')','muted')}${btn('Compartilhar','notify(\'Página compartilhável na futura versão online\')')}</div><div style="margin-top:8px">${btn('⚙ Configurações da página web','notify(\'Em mapeamento\')','muted')}</div>`)}${settingSection('Identidade do organizador',`${f('profile-name','Organização do campeonato',p.name||'CNBTV Barcarena')}<div style="margin-top:12px">${f('profile-color','Cor',p.color||'#152959','color')}</div><div style="margin-top:12px">${f('profile-text1','Texto 1 (até 70 caracteres)',p.text1||'')}</div><div style="margin-top:12px">${f('profile-text2','Texto 2 (até 180 caracteres)',p.text2||'')}</div><div style="margin-top:12px">${ta('profile-about','Sobre',p.about||'')}</div><div style="margin-top:12px">${f('profile-slug','Link da página / identificação',p.slug||'cnbtv')}</div>`)}${settingSection('Quem pode ver?',`<label><input type="radio" name="profile-visibility" value="Privado" ${p.visibility!=='Público'?'checked':''}> Privado</label><p><label><input type="radio" name="profile-visibility" value="Público" ${p.visibility==='Público'?'checked':''}> Público • Todos podem pesquisar e ver</label></p>`)}${settingSection('Onde os campeonatos acontecem?',`<label><input type="radio" name="profile-type" value="Presencial" ${p.type!=='Internet'?'checked':''}> Campeonato disputado presencialmente</label><p><label><input type="radio" name="profile-type" value="Internet" ${p.type==='Internet'?'checked':''}> Campeonato disputado na internet</label></p>`)}${settingSection('Idioma e sede',`<label class="field">Idioma${sel('profile-language',['Português','English','Español'],p.language||'Português')}</label><div style="margin-top:12px">${f('profile-country','Local da sede',p.country||'Brasil')}</div><div style="margin-top:12px">${f('profile-region','Região',p.region||'Pará')}</div><div style="margin-top:12px">${f('profile-gps','Localização GPS / endereço',p.gps||'Barcarena, PA')}</div>`)}${settingSection('Redes sociais e contatos',[['facebook','Facebook'],['instagram','Instagram'],['youtube','YouTube'],['twitch','Twitch'],['twitter','Twitter'],['whatsapp','WhatsApp'],['telegram','Telegram'],['email','Email'],['phone','Telefone']].map(([k,n])=>`<div style="margin:10px 0">${f('profile-'+k,n,p[k]||'')}</div>`).join('')+`<label><input id="profile-chat" type="checkbox" ${p.chat?'checked':''}> Chat do Aplicativo</label>`)}${settingSection('Rankings',`${line('Criar e editar rankings','ranking','Editar','chart',"openModule('ranking','global')")}`)}<div class="savebar"><span>Dados do organizador</span>${btn('Salvar perfil','saveProfile()')}</div></div>`;APP.innerHTML=workspace(body)}
function saveProfile(){let p={};for(let k of ['name','color','text1','text2','about','slug','country','region','gps','facebook','instagram','youtube','twitch','twitter','whatsapp','telegram','email','phone'])p[k]=val('profile-'+k);p.visibility=document.querySelector('input[name=profile-visibility]:checked')?.value;p.type=document.querySelector('input[name=profile-type]:checked')?.value;p.language=val('profile-language');p.chat=$('profile-chat').checked;PROFILE=p;localStorage.setItem('cnbtv_profile',JSON.stringify(p));notify('Perfil salvo neste navegador')}
function renderMisc(){let ttl={profile:'Meu usuário',plans:'Planos de assinatura',follows:'Campeonatos que sigo',updates:'Receber atualizações',conversations:'Conversas',tutorial:'Tutorial'}[page];let html=page==='profile'?`${settingSection('Meu usuário',`${pickImg('user-photo','/assets/logo_referencia.png')}${f('usr-name','Nome',PROFILE.user||'nacional.barcarena')}${f('usr-email','Email',PROFILE.email||'')}`)}${btn('Salvar','PROFILE.user=val(\'usr-name\');PROFILE.email=val(\'usr-email\');localStorage.setItem(\'cnbtv_profile\',JSON.stringify(PROFILE));notify(\'Usuário salvo localmente\')')}`:`<div class="card card-pad"><h2>${ttl}</h2><div class="notice">Esta área está prevista no fluxo CNBTV. Os detalhes de funcionamento serão acrescentados conforme as próximas telas.</div>${btn('Voltar para meus campeonatos','enter()')}</div>`;APP.innerHTML=workspace(`<div class="inside-content">${html}</div>`)}

// ===================== ADMIN CNBTV • IDENTIDADE VISUAL =====================
// Painel LOCAL, sem autenticação real. Nunca expor essa aplicação na internet.
function applyVisual(v){
 VISUAL={...VISUAL_DEFAULT,...v};
 const root=document.documentElement, primary=VISUAL.primary, accent=VISUAL.accent;
 root.style.setProperty('--navy',primary);
 root.style.setProperty('--brand-primary',primary);
 root.style.setProperty('--brand-accent',accent);
 root.style.setProperty('--brand-surface',VISUAL.surface);
 root.style.setProperty('--brand-alpha',String(Number(VISUAL.glass)/100));
 root.style.setProperty('--brand-radius',String(VISUAL.radius)+'px');
 root.style.setProperty('--brand-ambient-image',VISUAL.fundo?`url("${VISUAL.fundo}")`:'none');
 root.dataset.theme=VISUAL.preset;
 root.dataset.glow=String(VISUAL.glow);
 root.dataset.ambient=String(VISUAL.ambient);
 root.dataset.type=VISUAL.typography;
}
async function loadVisual(){
 const data=await api('/api/visual');VISUAL_SAVED={...VISUAL_DEFAULT,...data};applyVisual(VISUAL_SAVED);
}
function openVisualAdmin(){
 // Admin é endereço próprio e se abre em outra aba, não dentro do site público.
 if(location.pathname==='/admin'){page='brandadmin';render();return;}
 const aba=window.open('/admin','_blank');
 if(aba){aba.opener=null;} else window.location.assign('/admin');
}
function returnFromVisualAdmin(){
 applyVisual(VISUAL_SAVED);
 if(location.pathname==='/admin'){location.assign('/');return;}
 page=VISUAL_RETURN;render();
}
function renderVisualAdmin(){
 const v=VISUAL;
 const presetCards=Object.entries(VISUAL_PRESETS).map(([id,p])=>`<button type="button" class="theme-preset ${v.preset===id?'selected':''}" onclick="selectVisualPreset('${id}')" aria-pressed="${v.preset===id}"><span class="preset-chip" style="background:linear-gradient(135deg,${p.primary},${p.accent});"></span><strong>${esc(p.label)}</strong><small>${id==='classic'?'Visual original da V2':'Visual CNBTV exclusivo'}</small></button>`).join('');
 const html=`<div class="visual-header"><div><span class="visual-kicker">◉ CENTRAL DE IDENTIDADE VISUAL</span><h1>Personalizar CNBTV</h1><p>Altere a aparência sem modificar menus, rotas, cadastros ou a classificação.</p></div><div class="visual-actions"><button class="btn" onclick="resetVisualDraft()">Restaurar estilo clássico</button><button class="btn navy" onclick="saveVisual()">Salvar e aplicar</button></div></div>
 <section class="visual-block"><h2>01 <span>Modelos visuais</span></h2><p>Escolha um estilo. Depois ajuste cores, transparência e contornos.</p><div class="theme-presets">${presetCards}</div></section>
 <div class="visual-columns"><div>
 <section class="visual-block"><h2>02 <span>Marca e assinatura</span></h2><div class="two">${f('brand-nome','Nome exibido',v.nome)}${f('brand-slogan','Slogan',v.slogan)}</div><div class="visual-upload-grid"><div><p class="visual-label">Logomarca da TV</p><label class="brand-image-pick"><span id="brand-logo-preview">${v.logo?`<img src="${esc(v.logo)}" alt="Logo atual">`:`${logo(35)}<small>PNG com transparência recomendado</small>`}</span><input type="file" accept="image/png,image/jpeg,image/webp" onchange="uploadVisualImage(this,'logo')"></label><button class="linkbtn" onclick="clearVisualImage('logo')">Remover logomarca</button></div><div><p class="visual-label">Imagem de fundo opcional</p><label class="brand-image-pick wide"><span id="brand-fundo-preview">${v.fundo?`<img src="${esc(v.fundo)}" alt="Fundo">`:'<span>▧</span><small>Imagem ambiente do painel</small>'}</span><input type="file" accept="image/png,image/jpeg,image/webp" onchange="uploadVisualImage(this,'fundo')"></label><button class="linkbtn" onclick="clearVisualImage('fundo')">Remover fundo</button></div></div></section>
 <section class="visual-block"><h2>03 <span>Cores da CNBTV</span></h2><div class="visual-color-row">${[['primary','Azul principal'],['accent','Contorno / destaque'],['surface','Fundo claro']].map(([k,label])=>`<label>${label}<input id="brand-${k}" type="color" value="${esc(v[k])}" oninput="liveVisualPreview()"><span id="brand-${k}-text">${esc(v[k])}</span></label>`).join('')}</div></section>
 <section class="visual-block"><h2>04 <span>Transparência e efeitos</span></h2><label class="visual-range">Transparência dos painéis <output id="brand-glass-value">${v.glass}%</output><input id="brand-glass" type="range" min="45" max="98" value="${v.glass}" oninput="liveVisualPreview()"></label><label class="visual-range">Arredondamento dos contornos <output id="brand-radius-value">${v.radius}px</output><input id="brand-radius" type="range" min="8" max="34" value="${v.radius}" oninput="liveVisualPreview()"></label><div class="visual-toggles"><label><input type="checkbox" id="brand-glow" ${v.glow?'checked':''} onchange="liveVisualPreview()"> Bordas luminosas</label><label><input type="checkbox" id="brand-ambient" ${v.ambient?'checked':''} onchange="liveVisualPreview()"> Luzes de fundo</label></div><label class="field">Tipografia${sel('brand-typography',['moderna','classica'],v.typography)}</label></section>
 </div><aside class="visual-preview-column"><section class="visual-block preview-holder"><h2>Prévia ao vivo</h2><p>As alterações podem ser vistas antes de salvar.</p><div class="mini-stage"><div class="mini-stage-side">${logo(28)}<div class="mini-stage-nav active">⌂ Início</div><div class="mini-stage-nav">🏆 Classificação</div><div class="mini-stage-nav">▤ Equipes</div><div class="mini-stage-nav">⚙ Configurações</div></div><div class="mini-stage-body"><div class="mini-line"></div><div class="mini-cover"></div><div class="mini-board"><b>CAMPEONATO 2026</b><small>Painel do organizador</small></div><div class="mini-board"><b>CLASSIFICAÇÃO</b><small>Grupo A — Jogos</small></div></div></div><div class="visual-preview-notice">Esta é a prévia dos efeitos sobre a estrutura da V2. Nenhuma informação de campeonato será apagada.</div></section><section class="visual-block"><h2>Segurança dos dados</h2><p>A personalização fica no SQLite em uma tabela separada. O escudo e a capa de cada campeonato continuam independentes da logomarca global.</p><p class="note">Administração local de testes: este sistema ainda não possui controle de acesso por senha.</p></section></aside></div>
 <div class="savebar visual-savebar"><span>Alterações aplicadas na prévia, mas ainda não salvas</span><div class="row"><button class="btn" onclick="returnFromVisualAdmin()">Cancelar</button><button class="btn navy" onclick="saveVisual()">Salvar identidade visual</button></div></div>`;
 APP.innerHTML = location.pathname==='/admin'
    ? `<div class="admin-standalone"><header class="admin-route-top"><strong>CNBTV • ADMIN</strong><a href="/">↗ Abrir campeonatos</a></header><main class="admin-route-content"><div class="visual-admin">${html}</div></main></div>`
    : workspace(`<div class="visual-admin">${html}</div>`);
 $('brand-typography')?.addEventListener('change',liveVisualPreview);
}
function collectVisual(){
 return {...VISUAL,preset:VISUAL.preset,nome:val('brand-nome').slice(0,140),slogan:val('brand-slogan').slice(0,140),primary:val('brand-primary'),accent:val('brand-accent'),surface:val('brand-surface'),glass:Number(val('brand-glass')),radius:Number(val('brand-radius')),glow:$('brand-glow').checked,ambient:$('brand-ambient').checked,typography:val('brand-typography')};
}
function liveVisualPreview(){
 if(page!=='brandadmin')return;
 applyVisual(collectVisual());
 for(const k of ['primary','accent','surface'])$('brand-'+k+'-text').textContent=VISUAL[k];
 $('brand-glass-value').textContent=VISUAL.glass+'%';
 $('brand-radius-value').textContent=VISUAL.radius+'px';
}
function selectVisualPreset(id){
 if(!(id in VISUAL_PRESETS))return;
 VISUAL={...collectVisual(),...VISUAL_PRESETS[id],preset:id};
 applyVisual(VISUAL);renderVisualAdmin();
}
function resetVisualDraft(){
 VISUAL={...VISUAL_DEFAULT,preset:'classic',primary:'#152959',accent:'#e92a45',surface:'#eef2f7',glass:98,radius:20,glow:false,ambient:false};
 applyVisual(VISUAL);renderVisualAdmin();notify('Estilo clássico preparado na prévia. Clique em Salvar para confirmar.');
}
function clearVisualImage(key){
 liveVisualPreview();VISUAL[key]='';applyVisual(VISUAL);renderVisualAdmin();
}
async function uploadVisualImage(input,key){
 await safe(async()=>{
 const file=input.files?.[0];if(!file)return;
 if(file.size>2900000)throw Error('Imagem até 3 MB (PNG, JPG ou WebP)');
 const raw=await new Promise((resolve,reject)=>{const fr=new FileReader();fr.onload=()=>resolve(fr.result);fr.onerror=reject;fr.readAsDataURL(file)});
 const r=await post('/api/imagem',{data:raw});
 liveVisualPreview();VISUAL[key]=r.url;applyVisual(VISUAL);renderVisualAdmin();notify('Imagem carregada na prévia. Salve para confirmar.');
 });
}
async function saveVisual(){
 await safe(async()=>{
 const draft=collectVisual();
 if(!draft.nome.trim())throw Error('Informe um nome para a marca CNBTV');
 const r=await post('/api/visual/salvar',draft);
 VISUAL_SAVED={...VISUAL_DEFAULT,...r.visual};applyVisual(VISUAL_SAVED);
 renderVisualAdmin();notify('Identidade CNBTV salva no SQLite.');
 });
}

window.addEventListener('keydown',e=>{if(e.key==='Escape'&&MODAL.innerHTML)closeModal()});
// Abrir uma prévia de autenticação, sem inventar credenciais nem prometer login ativo.
function iniciarPagina(){
 if(location.pathname==='/admin'){page='brandadmin';render();}
 else begin();
}
async function iniciarPaginaComHistorico(){
 if(location.pathname==='/admin')return iniciarPagina();
 const saved=history.state, requested=/^#campeonato=(\d+)$/.exec(location.hash);
 const desired=Number(requested?.[1]||saved?.cid||0);
 if(desired>0){
  await loadCams();
  if(cams.some(x=>x.id===desired)){
   cid=desired;page='champ';NAV_READY=true;NAV_LAST='';
   history.replaceState({cnbNav:true,page:'home',cid:null,mod:null,modCid:0},'',location.pathname);
   render();  // salva o estado da tela inicial do campeonato
   return;
  }
 }
 iniciarPagina();
}
loadVisual().then(iniciarPaginaComHistorico).catch(e=>{console.warn('Preferências visuais padrão:',e);applyVisual(VISUAL);iniciarPagina()});
