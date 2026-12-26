'use strict';
/* CNBTV: partida completa num painel responsivo; todos os eventos gravados por partida. */
let V38_GAME=null, V38_ID=null, V38_OUT=null, V38_CLOCK_INTERVAL=null, V38_SECONDS=0, V38_RUNNING=false;
const V40_EXPANDED=new Set();
let V54_SORT=['numero','numero'],V54_SUB_SIDE=0,V54_SUB_IN='',V54_LOG_FILTER='todos';
function gameActions(id){
 const r=ST_GAMES.find(p=>p.id===id);
 if(!r)return notify('Partida não encontrada');
 openPopup([
  {title:'Ver partida',icon:'form',fn:`v38ViewGame(${id})`},
  {title:'Selecionar equipes',icon:'teams',fn:`editGame(${id})`},
  {title:'Editar resultado',icon:'chart',fn:`v38OpenEditor(${id})`},
  {title:'Editar informações',icon:'calendar',fn:`editGame(${id})`},
  {title:'Compartilhar',icon:'share',fn:'shareChamp()'},
  {title:'Restaurar',icon:'back',fn:"notify('Restaurar: ação preservada para a próxima etapa de revisão')"},
  {title:'Remover',icon:'trash',fn:"notify('Remover: ainda não executado nesta versão de teste, para proteger seus dados')"}
 ]);
}
function v38ViewGame(id){
 const r=ST_GAMES.find(p=>p.id===id);
 if(!r)return;
 const x=rowExtra(r);
 modal('Ver partida',`<div class="v38-readonly"><p><b>${esc(r.nome)}</b> × <b>${esc(x.adversario||'')}</b></p><p class="v38-viewscore">${esc(x.gols1??0)} × ${esc(x.gols2??0)}</p><p>${esc(x.fase||'1ª Fase')} · ${esc(x.status||'Agendado')}</p></div>`,`${btn('Fechar','closeModal()','muted')}${btn('Editar resultado',`v38OpenEditor(${id})`)}`,'medium');
}
function v38StopClock(){if(V38_CLOCK_INTERVAL){clearInterval(V38_CLOCK_INTERVAL);V38_CLOCK_INTERVAL=null}V38_RUNNING=false}
function v38Close(){V40_EXPANDED.clear();v38StopClock();V38_GAME=null;V38_OUT=null;if(document.fullscreenElement===MODAL)document.exitFullscreen?.().catch(()=>{});closeModal();V39_QUEUE.catch(()=>{}).then(()=>renderClassification())}
async function v38OpenEditor(id){
 await safe(async()=>{V38_ID=id;V40_EXPANDED.clear();V38_OUT=null;V38_SECONDS=0;V54_SORT=['numero','numero'];V54_SUB_SIDE=0;V54_SUB_IN='';V54_LOG_FILTER='todos';v38StopClock();
  V38_GAME=await api(`/api/partida/editor?cid=${cid}&id=${id}`);
  v38SyncClock();v38Render();
 });
}
const v38Q=v=>JSON.stringify(v);
function v38StatusHint(p){return p.relacionado===false?'Não relacionado':p.expulso?'Expulso':p.saiu?'Saiu do jogo':p.entrou?'Entrou • em campo':p.situacao==='Titular'?'Em campo':'No banco'}
function v54Crest(team){
 const src=V38_GAME?.equipes_info?.[team]?.escudo;
 return typeof src==='string'&&/^\/uploads\/[0-9a-f]{32}\.(png|jpg|webp)$/i.test(src)?`<img class="v54-crest" src="${esc(src)}" alt="">`:`<span class="v54-crest v54-initial">${esc(team.slice(0,2).toUpperCase())}</span>`;
}
function v54Playing(p){return p.relacionado!==false&&!p.saiu&&!p.expulso&&(p.situacao==='Titular'||p.entrou)}
function v54Available(p){return p.relacionado!==false&&!p.entrou&&!p.saiu&&!p.expulso&&p.situacao==='Reserva'}
function v54Sorted(team,side){
 const rows=[...(V38_GAME.elencos[team]||[])],order=V54_SORT[side];
 return rows.sort((a,b)=>order==='nome'?a.nome.localeCompare(b.nome,'pt'):order==='titular'?Number(v54Playing(b))-Number(v54Playing(a))||a.nome.localeCompare(b.nome,'pt'):(Number(a.numero)||1000)-(Number(b.numero)||1000)||a.nome.localeCompare(b.nome,'pt'));
}
function v38RosterHTML(team){
 const side=V38_GAME.equipes.indexOf(team),players=v54Sorted(team,side),chosen=V38_OUT?.team===team?V38_OUT.id:null;
 const editing=!['Encerrado','Não realizado'].includes(V38_GAME.partida.status);
 const unassigned=V38_GAME.disponiveis||[],count=players.filter(p=>p.relacionado!==false).length,onField=players.filter(v54Playing).length;
 const tbody=players.map(p=>{
  const related=p.relacionado!==false,on=v54Playing(p),canEnter=v54Available(p),disabled=!related||!editing||p.expulso;
  const stat=(n)=>n||0;
  return `<div class="v54-athlete ${chosen===p.id?'v54-chosen':''} ${!related?'v54-unrelated':''} ${p.expulso?'v54-expelled':''}" role="row">
   <label class="v54-check"><input type="checkbox" aria-label="Relacionar ${esc(p.nome)}" ${related?'checked':''} ${!editing?'disabled':''} onchange="v54Relate(${p.id},this.checked)"> </label>
   <button class="v54-shirt" type="button" title="Editar número da camisa" aria-label="Camisa de ${esc(p.nome)}" ${!related||!editing?'disabled':''} onclick="v38OpenNumber(event,${p.id})">${esc(p.numero||'—')}</button>
   <div class="v54-name" title="${esc(p.nome)}"><b>${esc(p.nome)}</b><small>${esc(v38StatusHint(p))}</small></div>
   <button class="v54-titular ${p.situacao==='Titular'?'active':''}" type="button" role="switch" aria-checked="${p.situacao==='Titular'}" aria-label="Titular de ${esc(p.nome)}" title="Alternar titular/reserva" ${!related||!editing||p.saiu||p.entrou||p.expulso?'disabled':''} onclick="v38SetStatus(${p.id},'${p.situacao==='Titular'?'Reserva':'Titular'}')"><i></i></button>
   <button class="v54-goal v54-stat" type="button" title="Registrar gol" aria-label="Gol de ${esc(p.nome)}" ${disabled?'disabled':''} onclick="v39Goal(${p.id},false)">⚽ <b>${stat(p.gols)}</b></button>
   <button class="v54-yellow v54-stat" type="button" title="Cartão amarelo" aria-label="Amarelo de ${esc(p.nome)}" ${disabled?'disabled':''} onclick="v39Card(${p.id},'amarelo')"><i></i><b>${stat(p.amarelos)}</b></button>
   <button class="v54-red v54-stat" type="button" title="Cartão vermelho" aria-label="Vermelho de ${esc(p.nome)}" ${disabled?'disabled':''} onclick="v39Card(${p.id},'vermelho')"><i></i><b>${stat(p.vermelhos)}</b></button>
   <button class="v54-foul v54-stat" type="button" title="Registrar falta" aria-label="Falta de ${esc(p.nome)}" ${disabled?'disabled':''} onclick="v38Action({acao:'falta',jogador_id:${p.id}},'Falta registrada')">F <b>${stat(p.faltas)}</b></button>
   <button class="v54-mini" type="button" title="${on?'Selecionar atleta que sai':'Selecionar atleta que entra'}" aria-label="Substituição de ${esc(p.nome)}" ${!editing||!(on||canEnter)?'disabled':''} onclick="${on?'v38PickOut':'v38PickIn'}(${p.id})">⇄</button>
   <button class="v54-mini" type="button" title="Gol contra" aria-label="Gol contra de ${esc(p.nome)}" ${disabled?'disabled':''} onclick="v54OwnGoal(${p.id})">↩</button>
  </div>`;
 }).join('');
 const freeSelect=unassigned.length&&editing?`<div class="v38-add"><select id="v38-add-${side===0?'a':'b'}" aria-label="Escolher jogador para ${esc(team)}"><option value="">Selecionar jogador cadastrado…</option>${unassigned.map(p=>`<option value="${p.id}">${esc(p.nome)}</option>`).join('')}</select><button type="button" onclick="v38AddPlayer(${side})">+ Relacionar</button></div>`:'';
 return `<section class="v54-team" aria-label="Jogadores de ${esc(team)}">
 <header class="v54-team-heading">${v54Crest(team)}<div><h3>${esc(team)}</h3><small>${count}/${players.length} relacionados · ${onField} em campo</small></div></header>
 <div class="v54-team-tools"><label class="v54-all"><input type="checkbox" ${players.length&&count===players.length?'checked':''} ${!editing||!players.length?'disabled':''} onchange="v54RelateAll(${side},this.checked)" aria-label="Selecionar todos de ${esc(team)}"> Relacionar todos</label><label class="v54-sort">Ordenar <select aria-label="Ordenar atletas de ${esc(team)}" onchange="v54Sort(${side},this.value)"><option value="numero" ${V54_SORT[side]==='numero'?'selected':''}>Camisa</option><option value="nome" ${V54_SORT[side]==='nome'?'selected':''}>Nome</option><option value="titular" ${V54_SORT[side]==='titular'?'selected':''}>Titulares</option></select></label></div>
 <div class="v38-roster-scroll v54-roster" tabindex="0" aria-label="Elenco de ${esc(team)}"><div class="v54-player-head" role="row"><span>✓</span><span>Nº</span><span>ATLETA</span><span>TIT.</span><span>GOL</span><span>CA</span><span>CV</span><span>F</span><span>SUB</span><span>GC</span></div>${tbody||'<p class="v54-empty">Nenhum atleta cadastrado para esta equipe.</p>'}</div>${freeSelect}</section>`;
}
function v54Relate(id,checked){v38Action({acao:'relacionar',jogador_id:id,valor:checked})}
function v54RelateAll(side,checked){const team=V38_GAME.equipes[side];if(!checked&&!confirm('Retirar todos os atletas desta equipe da relação da partida?')){v54Rerender();return}v38Action({acao:'relacionar_todos',equipe:team,valor:checked})}
function v54Sort(side,value){V54_SORT[side]=value;v54Rerender()}
function v54OwnGoal(id){if(confirm('Registrar gol contra deste atleta? O placar da equipe adversária será atualizado.'))v39Goal(id,true)}
function v54SubHTML(){
 const choices=V38_GAME.equipes,team=choices[V54_SUB_SIDE],rows=V38_GAME.elencos[team]||[];
 const live=!['Encerrado','Não realizado'].includes(V38_GAME.partida.status);
 const event=V38_GAME.eventos||[],count=t=>event.filter(e=>e.tipo==='substituicao'&&e.equipe===t).length;
 const opt=(pp,selected)=>`<option value="${pp.id}" ${String(pp.id)===String(selected)?'selected':''}>${esc(pp.numero||'—')} · ${esc(pp.nome)}</option>`;
 const selected=V38_OUT?.team===team?V38_OUT.id:'';
 return `<section class="v54-subs"><div class="v54-panel-title">Substituições</div><div class="v54-sub-tabs">${choices.map((t,i)=>`<button type="button" class="${i===V54_SUB_SIDE?'active':''}" title="${esc(t)}" onclick="v54SubSide(${i})">${i===0?'Mandante':'Visitante'} <b>${count(t)}</b></button>`).join('')}</div>
 <label>Sai<select id="v54-sub-out" ${!live?'disabled':''} onchange="v54ChooseOut(this.value)"><option value="">Selecionar titular em campo</option>${rows.filter(v54Playing).map(p=>opt(p,selected)).join('')}</select></label>
 <label>Entra<select id="v54-sub-in" ${!live?'disabled':''} onchange="V54_SUB_IN=this.value"><option value="">Selecionar reserva</option>${rows.filter(v54Available).map(p=>opt(p,V54_SUB_IN)).join('')}</select></label>
 <button type="button" class="v54-submit-sub" ${!live?'disabled':''} onclick="v54ConfirmSub()">Registrar substituição</button></section>`;
}
function v54SubSide(i){V54_SUB_SIDE=i;V38_OUT=null;V54_SUB_IN='';v54Rerender()}
function v54ChooseOut(v){let team=V38_GAME.equipes[V54_SUB_SIDE];V38_OUT=v?{id:Number(v),team}:null;v54Rerender()}
function v54ConfirmSub(){const id=Number(V54_SUB_IN||document.getElementById('v54-sub-in')?.value);if(!id)return notify('Selecione o atleta que entra');v38PickIn(id)}
function v54FilterLog(value){V54_LOG_FILTER=value;v54Rerender()}
function v39EventHTML(e,home,away){
 if(e.tipo==='substituicao'||e.sai){return `<div class="v39-log-row"><span>⇄</span><div><b>${esc(e.equipe)}</b> • substituição<br><small>${esc(e.sai||'')} → ${esc(e.entra||'')} ${e.minuto==null?'':(' · '+esc(e.minuto)+'′')}</small></div></div>`;}
 const label=e.tipo==='gol'?(e.contra?'⚽ Gol contra':'⚽ Gol'):e.tipo==='amarelo'?'🟨 Amarelo'+(e.segundo_amarelo?' (expulsão)':''):e.tipo==='falta'?'Falta':'🟥 Vermelho';
 const time=e.minuto===null||e.minuto===undefined?'':`${e.minuto}′ • `;
 const who=e.jogador_id?esc(e.jogador||'Atleta'):'Sem autor identificado';
 const assign=e.tipo==='gol'&&!e.jogador_id?`<select class="v39-assign" aria-label="Identificar autor do gol" onchange="v39Assign('${e.id}',this.value)"><option value="">Identificar...</option>${(V38_GAME.elencos[e.equipe]||[]).filter(p=>p.relacionado!==false).map(p=>`<option value="${p.id}">${esc(p.nome)}</option>`).join('')}</select>`:'';
 return `<div class="v39-log-row"><span>${e.tipo==='gol'?'⚽':e.tipo==='amarelo'?'🟨':e.tipo==='falta'?'F':'🟥'}</span><div class="v39-log-main"><b>${esc(e.equipe)} • ${label}</b><small>${time}${who}</small>${assign}</div><button type="button" class="v39-undo" title="Desfazer este lançamento" ${['Encerrado','Não realizado'].includes(V38_GAME.partida.status)?'disabled':''} onclick="v39DeleteEvent('${e.id}')">↶</button></div>`;
}
function v38Render(){
 if(!V38_GAME)return;
 const g=V38_GAME.partida,[home,away]=V38_GAME.equipes,ev=V38_GAME.eventos||[];
 const live=!['Encerrado','Não realizado'].includes(g.status);
 const stateOptions=['Agendado','Em andamento','Encerrado','Não realizado'];
 const statusSelect=`<label class="v39-status-wrap">Situação <select class="v38-game-status" aria-label="Status da partida" onchange="v39Status(this.value)">${stateOptions.map(x=>`<option value="${x}" ${g.status===x?'selected':''}>${x}</option>`).join('')}</select></label>`;
 const sideScore=(team,num,side)=>`<div class="v54-score-side"><b>${esc(num)}</b><div class="v54-score-adjust"><button title="Retirar gol sem autor" aria-label="Retirar gol de ${esc(team)}" onclick="v39ManualScore('${side}',-1)" ${!live?'disabled':''}>−</button><button title="Adicionar gol sem autor" aria-label="Adicionar gol de ${esc(team)}" onclick="v39ManualScore('${side}',1)" ${!live?'disabled':''}>+</button></div></div>`;
 const filtered=ev.filter(e=>V54_LOG_FILTER==='todos'||V54_LOG_FILTER==='cartoes'&&['amarelo','vermelho'].includes(e.tipo)||e.tipo===V54_LOG_FILTER);
 const base=`/api/central/documento?cid=${cid}&tipo=sumula&id=${V38_ID}`;
 MODAL.innerHTML=`<div class="v38-overlay v54-overlay"><div class="v38-dialog v54-dialog" role="dialog" aria-modal="true" aria-label="Editar resultado da partida">
 <div class="v38-topbar v54-top"><button type="button" class="v54-back" onclick="v38Close()" aria-label="Voltar à classificação">←</button><div class="v54-heading"><strong>Mesa de jogo</strong><small>Jogo #${esc(g.id)} · ${esc(g.fase)}</small></div>${statusSelect}<div class="v38-top-tools v54-tools"><a href="${base}" target="_blank" rel="noopener" title="Baixar súmula PDF">PDF</a><button type="button" title="Tela cheia" aria-label="Tela cheia" onclick="v38Fullscreen()">⛶</button><details class="v54-more"><summary title="Exportar documentos" aria-label="Mais opções">⋯</summary><div><a href="/documentos?cid=${cid}&tipo=sumula&id=${V38_ID}" target="_blank" rel="noopener">Visualizar súmula</a><a href="${base}&formato=docx" target="_blank" rel="noopener">Word</a><a href="${base}&formato=xlsx" target="_blank" rel="noopener">Excel</a><button type="button" onclick="v38Close()">Voltar</button></div></details></div></div>
 <div class="v54-game-grid">${v38RosterHTML(home)}
 <section class="v54-console"><div class="v54-score-panel"><div class="v54-panel-title">Placar</div><div class="v54-score-display">${sideScore(home,g.placar_a,'a')}<span>×</span>${sideScore(away,g.placar_b,'b')}</div><div class="v54-score-labels"><span>${esc(home)}</span><span>${esc(away)}</span></div></div>
 <div class="v54-clock"><div class="v54-panel-title">Cronômetro</div><div class="v38-period"><button title="Período anterior" onclick="v38CyclePeriod(-1)" ${!live?'disabled':''}>‹</button><strong id="v38-period-label">${V38_PERIODS[V38_PERIOD_INDEX]}</strong><button title="Próximo período" onclick="v38CyclePeriod(1)" ${!live?'disabled':''}>›</button></div><div class="v38-clock-value"><button title="Diminuir 1 minuto" onclick="v38OffsetClock(-60)" ${!live?'disabled':''}>−</button><strong id="v38-clock-time">00:00</strong><button title="Adicionar 1 minuto" onclick="v38OffsetClock(60)" ${!live?'disabled':''}>+</button></div><div class="v38-clock-actions"><button id="v38-play" onclick="v38ToggleClock()" ${!live?'disabled':''}>▶ Iniciar</button><button title="Zerar cronômetro" onclick="v38ResetClock()" ${!live?'disabled':''}>↻ Zerar</button></div></div>
 ${v54SubHTML()}
 <div class="v39-history v54-history"><div class="v39-history-title"><b>Ocorrências</b><select aria-label="Filtrar ocorrências" onchange="v54FilterLog(this.value)">${[['todos','Todas'],['gol','Gols'],['cartoes','Cartões'],['falta','Faltas'],['substituicao','Substituições']].map(([v,t])=>`<option value="${v}" ${V54_LOG_FILTER===v?'selected':''}>${t}</option>`).join('')}</select></div><div class="v39-log">${filtered.length?filtered.slice().reverse().map(e=>v39EventHTML(e,home,away)).join(''):'<p class="v38-no-events">Sem ocorrências nesta seleção.</p>'}</div></div></section>
 ${v38RosterHTML(away)}</div>
 <div class="v38-bottom v54-bottom"><span>${live?'Alterações salvas no campeonato':'Partida bloqueada · reabra pela situação para corrigir'}</span><button onclick="v38Close()">Voltar à classificação</button></div></div></div>`;
 document.body.classList.add('v38-editing');v38UpdateClock();
}
function v54ScrollState(){return {rows:[...document.querySelectorAll('.v54-roster')].map(el=>el.scrollTop),dialog:document.querySelector('.v54-dialog')?.scrollTop||0,history:document.querySelector('.v39-log')?.scrollTop||0}}
function v54RestoreScroll(s){document.querySelectorAll('.v54-roster').forEach((el,i)=>el.scrollTop=s.rows[i]||0);let d=document.querySelector('.v54-dialog'),h=document.querySelector('.v39-log');if(d)d.scrollTop=s.dialog;if(h)h.scrollTop=s.history}
function v54Rerender(){const s=v54ScrollState();v38Render();v54RestoreScroll(s)}
const v38OriginalClose=window.closeModal;
// mantém o fechamento natural das janelas antigas e remove o estado auxiliar
window.closeModal=function(){document.body.classList.remove('v38-editing');v38StopClock();v38OriginalClose()};
async function v38Refresh(){
 const s=v54ScrollState();V38_GAME=await api(`/api/partida/editor?cid=${cid}&id=${V38_ID}`);v38SyncClock();v38Render();v54RestoreScroll(s);
}
let V39_QUEUE=Promise.resolve();
function v38Action(data,message){
 const gameId=V38_ID,champId=cid;
 V39_QUEUE=V39_QUEUE.catch(()=>{}).then(()=>safe(async()=>{
  try{await post('/api/partida/editor/acao',{cid:champId,id:gameId,...data})}catch(e){if(V38_GAME&&V38_ID===gameId)await v38Refresh();throw e}
  if(V38_GAME&&V38_ID===gameId){await v38Refresh();if(message)notify(message)}
 }));
 return V39_QUEUE;
}
function v38OpenNumber(event,id){
 const p=V38_GAME.equipes.flatMap(team=>V38_GAME.elencos[team]).find(p=>p.id===id);
 if(!p)return;
 document.querySelector('.v38-number-popup')?.remove();
 const panel=document.createElement('div');panel.className='v38-number-popup';panel.innerHTML=`<div class="v38-pop-title"><b>Editar número</b><button type="button" aria-label="Fechar edição" onclick="v38CloseNumber()">×</button></div><label for="v38-new-number">Nº da camisa • ${esc(p.nome)}</label><div class="v38-number-stepper"><button type="button" onclick="v38StepNumber(-1)">−</button><input id="v38-new-number" type="number" min="1" max="99" inputmode="numeric" value="${esc(p.numero||1)}" aria-label="Número da camisa"><button type="button" onclick="v38StepNumber(1)">＋</button></div><div class="v38-pop-foot"><button type="button" onclick="v38CloseNumber()">Cancelar</button><button type="button" onclick="v38SaveNumber(${p.id})">Salvar</button></div>`;
 document.querySelector('.v38-overlay').appendChild(panel);
 const r=event.currentTarget.getBoundingClientRect();
 const left=Math.min(Math.max(8,r.left-42),Math.max(8,window.innerWidth-290));
 panel.style.left=left+'px';panel.style.top=Math.min(r.bottom+8,window.innerHeight-240)+'px';
 panel.querySelector('input').focus();panel.querySelector('input').select();
 panel.querySelector('input').addEventListener('keydown',e=>{if(e.key==='Enter')v38SaveNumber(p.id);if(e.key==='Escape')v38CloseNumber()});
}
function v38CloseNumber(){document.querySelector('.v38-number-popup')?.remove()}
function v38StepNumber(by){let el=$('v38-new-number');if(el)el.value=Math.max(1,Math.min(99,(Number(el.value)||1)+by))}
function v38SaveNumber(id){const n=Number(val('v38-new-number'));if(!Number.isInteger(n)||n<1||n>99)return notify('Informe um número entre 1 e 99');v38CloseNumber();v38Action({acao:'numero',jogador_id:id,numero:n},'Camisa salva para esta partida')}
function v38SetStatus(id,value){v38Action({acao:'situacao',jogador_id:id,valor:value},'Situação atualizada')}
function v38AddPlayer(i){const team=V38_GAME.equipes[i],abbr=i===0?'a':'b';const el=$('v38-add-'+abbr);const id=Number(el?.value||0);if(!id)return notify('Selecione um jogador cadastrado');v38Action({acao:'vincular',jogador_id:id,equipe:team},'Jogador relacionado à partida')}
function v38PickOut(id){
 const team=V38_GAME.equipes.find(t=>V38_GAME.elencos[t].some(p=>p.id===id));
 if(!team)return;V38_OUT={id,team};V54_SUB_SIDE=V38_GAME.equipes.indexOf(team);V54_SUB_IN='';v54Rerender();notify('Atleta que sai selecionado. Escolha o reserva que entra.');
}
function v38PickIn(id){
 const team=V38_GAME.equipes.find(t=>V38_GAME.elencos[t].some(p=>p.id===id));
 if(!V38_OUT)return notify('Primeiro selecione o jogador que SAI (seta vermelha).');
 if(V38_OUT.team!==team)return notify('Escolha jogadores da mesma equipe.');
 if(V38_OUT.id===id)return notify('O jogador que entra deve ser diferente.');
 const out=V38_GAME.elencos[team].find(p=>p.id===V38_OUT.id),incoming=V38_GAME.elencos[team].find(p=>p.id===id);
 if(!confirm(`Confirmar substituição de ${team}?\nSAI: ${out.numero||'—'} ${out.nome}\nENTRA: ${incoming.numero||'—'} ${incoming.nome}`))return;
 const leaving=V38_OUT.id;V38_OUT=null;V54_SUB_IN='';
 v38Action({acao:'substituicao',sai:leaving,entra:id},'Substituição salva e atletas sinalizados')
}
function v39Goal(id,contra){v38Action({acao:'gol',jogador_id:id,contra},contra?'Gol contra registrado':'Gol lançado e placar atualizado')}
function v39ManualScore(side,delta){const team=V38_GAME.equipes[side==='a'?0:1];v38Action({acao:'placar',equipe:team,delta},delta>0?'Gol sem autor registrado':'Gol sem autor retirado')}
function v39Card(id,cor){v38Action({acao:'cartao',jogador_id:id,cor},cor==='amarelo'?'Cartão amarelo registrado':'Cartão vermelho registrado')}
function v39DeleteEvent(eventId){if(!confirm('Desfazer este lançamento? O placar e as estatísticas serão recalculados.'))return;v38Action({acao:'apagar_evento',evento_id:eventId},'Ocorrência desfeita')}
function v39Assign(eventId,jid){if(!jid)return;v38Action({acao:'vincular_gol',evento_id:eventId,jogador_id:Number(jid)},'Gol atribuído ao jogador sem alterar o placar')}
function v39Status(status){const previous=V38_GAME.partida.status;if(status===previous)return;
 if(status==='Encerrado'&&!confirm('Encerrar a partida? O resultado entrará na classificação oficial.')){v38Render();return;}
 if(status==='Não realizado'&&!confirm('Marcar como NÃO REALIZADO? A partida não contará pontos na classificação.')){v38Render();return;}
 v38Action({acao:'status',valor:status},'Status salvo e classificação atualizada');}
let V38_PERIOD_INDEX=0;const V38_PERIODS=['1º Tempo','2º Tempo','Intervalo','Prorrogação','Pênaltis'];
function v38SyncClock(){const clock=V38_GAME?.relogio||{};v38StopClock();V38_SECONDS=Number(clock.segundos)||0;V38_RUNNING=Boolean(clock.rodando);V38_PERIOD_INDEX=Number(clock.periodo)||0;
 if(V38_RUNNING){V38_CLOCK_INTERVAL=setInterval(()=>{V38_SECONDS++;v38UpdateClock()},1000)}}
function v38UpdateClock(){let el=$('v38-clock-time');if(el){let s=V38_SECONDS;el.textContent=String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0')}let play=$('v38-play');if(play)play.textContent=V38_RUNNING?'Ⅱ Pausar':'▶ Iniciar'}
function v38ToggleClock(){v38Action({acao:'relogio',operacao:'alternar'})}
function v38OffsetClock(secs){v38Action({acao:'relogio',operacao:'ajustar',segundos:secs})}
function v38ResetClock(){if(!confirm('Zerar o cronômetro desta partida?'))return;v38Action({acao:'relogio',operacao:'zerar'})}
function v38CyclePeriod(by){v38Action({acao:'relogio',operacao:'periodo',periodo:(V38_PERIOD_INDEX+by+V38_PERIODS.length)%V38_PERIODS.length})}
function v38Fullscreen(){if(!MODAL)return;if(document.fullscreenElement)document.exitFullscreen?.();else if(MODAL.requestFullscreen)MODAL.requestFullscreen().catch(()=>notify('Tela cheia não disponível'));else notify('Tela cheia não disponível neste navegador')}

