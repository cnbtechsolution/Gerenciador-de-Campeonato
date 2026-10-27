'use strict';
/* CNBTV: partida completa num painel responsivo; todos os eventos gravados por partida. */
let V38_GAME=null, V38_ID=null, V38_OUT=null, V38_CLOCK_INTERVAL=null, V38_SECONDS=0, V38_RUNNING=false;
const V40_EXPANDED=new Set();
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
function v38Close(){V40_EXPANDED.clear();v38StopClock();V38_GAME=null;V38_OUT=null;closeModal();V39_QUEUE.catch(()=>{}).then(()=>renderClassification())}
async function v38OpenEditor(id){
 await safe(async()=>{V38_ID=id;V40_EXPANDED.clear();V38_OUT=null;V38_SECONDS=0;v38StopClock();
  V38_GAME=await api(`/api/partida/editor?cid=${cid}&id=${id}`);
  v38SyncClock();v38Render();
 });
}
const v38Q=v=>JSON.stringify(v);
function v38StatusHint(p){return p.expulso?'Expulso':p.saiu?'Saiu do jogo':p.entrou?'Entrou • em campo':p.situacao==='Titular'?'Em campo':'No banco'}
function v38RosterHTML(team){
 const players=V38_GAME.elencos[team]||[], chosen=V38_OUT&&V38_OUT.team===team?V38_OUT.id:null;
 const editing=!['Encerrado','Não realizado'].includes(V38_GAME.partida.status);
 const unassigned=(V38_GAME.disponiveis||[]);
 const visible=V40_EXPANDED.has(team)?players:players.slice(0,5);
 const tbody=visible.map(p=>{
  const onField=!p.saiu&&!p.expulso&&(p.situacao==='Titular'||p.entrou);
  const canEnter=p.situacao==='Reserva'&&!p.entrou&&!p.saiu;
  return `<tr class="${chosen===p.id?'v38-selected':''} ${p.saiu?'v38-left':''} ${p.expulso?'v39-expelled':''}">
     <td class="v38-pick"><input type="checkbox" ${onField?'checked':''} disabled aria-label="${esc(v38StatusHint(p))}" title="${esc(v38StatusHint(p))}"></td>
     <td><button class="v38-number" type="button" title="Editar número da camisa" onclick="v38OpenNumber(event,${p.id})">${esc(p.numero||'＋')}</button></td>
     <td class="v38-player"><b>${esc(p.nome)}</b><small>${esc(v38StatusHint(p))}</small></td>
     <td><select class="v38-status ${p.situacao==='Titular'?'v38-titular':'v38-reserva'}" aria-label="Titular ou reserva de ${esc(p.nome)}" onchange="v38SetStatus(${p.id},this.value)" ${p.saiu||p.entrou?'disabled':''}><option ${p.situacao==='Titular'?'selected':''}>Titular</option><option ${p.situacao==='Reserva'?'selected':''}>Reserva</option></select></td>
     <td><button class="v38-action v38-out" type="button" title="${esc(p.nome)} sai" aria-label="${esc(p.nome)} sai" ${!onField||!editing?'disabled':''} onclick="v38PickOut(${p.id})">↓</button></td>
     <td><button class="v38-action v38-in" type="button" title="${esc(p.nome)} entra" aria-label="${esc(p.nome)} entra" ${!canEnter||!editing?'disabled':''} onclick="v38PickIn(${p.id})">↑</button></td>
     <td><div class="v39-goal-controls"><button class="v38-stat v39-goal" type="button" onclick="v39Goal(${p.id},false)" aria-label="Registrar gol de ${esc(p.nome)}" ${p.expulso||!editing?'disabled':''}>⚽ ${p.gols||0}</button><button class="v39-own" type="button" onclick="v39Goal(${p.id},true)" title="Gol contra" aria-label="Gol contra de ${esc(p.nome)}" ${p.expulso||!editing?'disabled':''}>↩</button></div></td>
     <td><button class="v38-stat v39-yellow" type="button" onclick="v39Card(${p.id},'amarelo')" aria-label="Cartão amarelo de ${esc(p.nome)}" ${p.expulso||!editing?'disabled':''}>🟨${p.amarelos||''}</button></td>
     <td><button class="v38-stat v39-red" type="button" onclick="v39Card(${p.id},'vermelho')" aria-label="Cartão vermelho de ${esc(p.nome)}" ${p.expulso||!editing?'disabled':''}>🟥${p.vermelhos||''}</button></td>
   </tr>`;
 }).join('');
 const freeSelect=unassigned.length?`<div class="v38-add"><select id="v38-add-${team===V38_GAME.equipes[0]?'a':'b'}" aria-label="Escolher jogador para ${esc(team)}"><option value="">Selecionar jogador cadastrado…</option>${unassigned.map(p=>`<option value="${p.id}">${esc(p.nome)}</option>`).join('')}</select><button type="button" onclick="v38AddPlayer(${team===V38_GAME.equipes[0]?0:1})">+ Relacionar</button></div>`:'';
 return `<section class="v38-team" aria-label="Jogadores de ${esc(team)}">
  <div class="v38-team-head"><b>${esc(team)}</b><span>${players.length} jogadores</span></div>
  <div class="v38-roster-scroll" tabindex="0" role="region" aria-label="Jogadores de ${esc(team)} sem rolagem lateral"><table class="v38-table"><thead><tr><th>✓</th><th>Nº</th><th>JOGADOR</th><th>STATUS</th><th>SAIR</th><th>ENTRAR</th><th>⚽ / CONTRA</th><th style="color:#d6ad00">🟨</th><th style="color:#c2263d">🟥</th></tr></thead><tbody>${tbody||'<tr><td colspan="9" class="v38-empty">Sem atletas relacionados. Use a seleção abaixo ou vincule os jogadores no cadastro.</td></tr>'}</tbody></table></div>
  ${players.length>5?`<button class="v40-toggle" type="button" onclick="v40ToggleTeam(${team===V38_GAME.equipes[0]?0:1})" aria-expanded="${V40_EXPANDED.has(team)}">⌄ ${V40_EXPANDED.has(team)?'Mostrar menos jogadores':`Mostrar mais jogadores (${players.length-5})`}</button>`:''}
  ${freeSelect}<div class="v38-team-foot"><small>⚽ gol • ↩ gol contra • 🟨 amarelo • 🟥 vermelho.</small></div></section>`;
}
function v40ToggleTeam(index){const team=V38_GAME?.equipes[index];if(!team)return;if(V40_EXPANDED.has(team))V40_EXPANDED.delete(team);else V40_EXPANDED.add(team);v38Render()}
function v39EventHTML(e,home,away){
 if(e.tipo==='substituicao'||e.sai){return `<div class="v39-log-row"><span>⇄</span><div><b>${esc(e.equipe)}</b> • substituição<br><small>${esc(e.sai||'')} → ${esc(e.entra||'')}</small></div></div>`;}
 const label=e.tipo==='gol'?(e.contra?'⚽ Gol contra':'⚽ Gol'):e.tipo==='amarelo'?'🟨 Amarelo'+(e.segundo_amarelo?' (expulsão)':''):'🟥 Vermelho';
 const time=e.minuto===null||e.minuto===undefined?'':`${e.minuto}′ • `;
 const who=e.jogador_id?esc(e.jogador||'Atleta'):'Sem autor identificado';
 const assign=e.tipo==='gol'&&!e.jogador_id?`<select class="v39-assign" aria-label="Identificar autor do gol" onchange="v39Assign('${e.id}',this.value)"><option value="">Identificar...</option>${(V38_GAME.elencos[e.equipe]||[]).map(p=>`<option value="${p.id}">${esc(p.nome)}</option>`).join('')}</select>`:'';
 return `<div class="v39-log-row"><span>${e.tipo==='gol'?'⚽':e.tipo==='amarelo'?'🟨':'🟥'}</span><div class="v39-log-main"><b>${esc(e.equipe)} • ${label}</b><small>${time}${who}</small>${assign}</div><button type="button" class="v39-undo" title="Desfazer este lançamento" onclick="v39DeleteEvent('${e.id}')">↶</button></div>`;
}
function v38Render(){
 if(!V38_GAME)return;
 const g=V38_GAME.partida,[home,away]=V38_GAME.equipes;
 const ev=(V38_GAME.eventos||[]),subs=ev.filter(e=>e.tipo==='substituicao'||e.sai);
 const live=!(g.status==='Encerrado'||g.status==='Não realizado');
 const stateOptions=['Agendado','Em andamento','Encerrado','Não realizado'];
 const statusSelect=`<label class="v39-status-wrap">Status <select class="v38-game-status" aria-label="Status da partida" onchange="v39Status(this.value)">${stateOptions.map(x=>`<option value="${x}" ${g.status===x?'selected':''}>${x}</option>`).join('')}</select></label>`;
 const scoreTeam=(team,n)=>`<div class="v39-score-team"><small>${esc(team)}</small><div class="v39-score-actions"><button type="button" title="Retirar gol sem autor" onclick="v39ManualScore('${team===home?'a':'b'}',-1)" ${!live?'disabled':''}>−</button><strong>${esc(n)}</strong><button type="button" title="Adicionar gol sem autor" onclick="v39ManualScore('${team===home?'a':'b'}',1)" ${!live?'disabled':''}>＋</button></div></div>`;
 MODAL.innerHTML=`<div class="v38-overlay"><div class="v38-dialog" role="dialog" aria-modal="true" aria-label="Editar resultado da partida">
  <div class="v38-topbar"><button type="button" onclick="v38Close()" aria-label="Voltar à classificação">←</button><strong>EDITAR RESULTADO</strong>${statusSelect}<div class="v38-top-tools"><button type="button" title="Imprimir" onclick="window.print()">▣ PDF</button><button type="button" title="Tela cheia" onclick="v38Fullscreen()">⛶</button><button type="button" title="Voltar" onclick="v38Close()">✕</button></div></div>
  <div class="v38-subhead"><b>${esc(home)}</b><span>×</span><b>${esc(away)}</b></div>
  <div class="v38-main">${v38RosterHTML(home)}
  <section class="v38-center"><div class="v38-score"><small>PLACAR • CLIQUE EM + OU − PARA GOL SEM AUTOR</small><div class="v39-score-board">${scoreTeam(home,g.placar_a)}<span>×</span>${scoreTeam(away,g.placar_b)}</div><small class="v39-note">Gols pelo atleta ⚽ também atualizam este placar.</small></div>
  <div class="v38-clock"><h3>CRONÔMETRO DE JOGO</h3><div class="v38-period"><button title="Período anterior" onclick="v38CyclePeriod(-1)" ${!live?'disabled':''}>‹</button><strong id="v38-period-label">${V38_PERIODS[V38_PERIOD_INDEX]}</strong><button title="Próximo período" onclick="v38CyclePeriod(1)" ${!live?'disabled':''}>›</button></div><div class="v38-clock-value"><button title="Diminuir 1 minuto" onclick="v38OffsetClock(-60)" ${!live?'disabled':''}>−</button><strong id="v38-clock-time">00:00</strong><button title="Adicionar 1 minuto" onclick="v38OffsetClock(60)" ${!live?'disabled':''}>＋</button></div><div class="v38-clock-actions"><button type="button" id="v38-play" onclick="v38ToggleClock()" ${!live?'disabled':''}>▶ Iniciar</button><button type="button" onclick="v38ResetClock()" ${!live?'disabled':''}>↻ Zerar</button></div><small>Relógio salvo automaticamente. Permanece ativo ao fechar a tela.</small></div>
  <div class="v39-history"><div class="v39-history-title"><h3>OCORRÊNCIAS</h3><small>${ev.length} registros · ${subs.length} substituições</small></div><div class="v39-log">${ev.length?ev.slice().reverse().map(e=>v39EventHTML(e,home,away)).join(''):'<p class="v38-no-events">Gols, cartões e substituições aparecerão aqui.</p>'}</div></div>
  </section>${v38RosterHTML(away)}</div>
  <div class="v38-bottom"><span>CNBTV CAMPEONATOS • Edição ao vivo • <b>${esc(g.status)}</b></span><button type="button" onclick="v38Close()">Voltar à classificação</button></div>
  </div></div>`;
 document.body.classList.add('v38-editing');v38UpdateClock();
}
const v38OriginalClose=window.closeModal;
// mantém o fechamento natural das janelas antigas e remove o estado auxiliar
window.closeModal=function(){document.body.classList.remove('v38-editing');v38StopClock();v38OriginalClose()};
async function v38Refresh(){
 const spots=[...document.querySelectorAll('.v38-roster-scroll')].map(el=>el.scrollLeft);
 const d=document.querySelector('.v38-dialog');const y=d?.scrollTop||0;
 V38_GAME=await api(`/api/partida/editor?cid=${cid}&id=${V38_ID}`);v38SyncClock();v38Render();
 document.querySelectorAll('.v38-roster-scroll').forEach((el,i)=>el.scrollLeft=spots[i]||0);
 if(document.querySelector('.v38-dialog'))document.querySelector('.v38-dialog').scrollTop=y;
}
let V39_QUEUE=Promise.resolve();
function v38Action(data,message){
 const gameId=V38_ID,champId=cid;
 V39_QUEUE=V39_QUEUE.catch(()=>{}).then(()=>safe(async()=>{
  await post('/api/partida/editor/acao',{cid:champId,id:gameId,...data});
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
 if(!team)return;V38_OUT={id,team};v38Render();notify('Jogador que SAI selecionado. Agora toque na seta verde do reserva que ENTRA.');
}
function v38PickIn(id){
 const team=V38_GAME.equipes.find(t=>V38_GAME.elencos[t].some(p=>p.id===id));
 if(!V38_OUT)return notify('Primeiro selecione o jogador que SAI (seta vermelha).');
 if(V38_OUT.team!==team)return notify('Escolha jogadores da mesma equipe.');
 if(V38_OUT.id===id)return notify('O jogador que entra deve ser diferente.');
 const out=V38_GAME.elencos[team].find(p=>p.id===V38_OUT.id),incoming=V38_GAME.elencos[team].find(p=>p.id===id);
 if(!confirm(`Confirmar substituição de ${team}?\nSAI: ${out.numero||'—'} ${out.nome}\nENTRA: ${incoming.numero||'—'} ${incoming.nome}`))return;
 const leaving=V38_OUT.id;V38_OUT=null;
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
function v38Fullscreen(){const el=document.querySelector('.v38-dialog');if(!el)return;if(document.fullscreenElement)document.exitFullscreen?.();else el.requestFullscreen?.()}
