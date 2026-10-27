"""CNB TV Campeonatos V1 - Execute com F5 no IDLE. Python 3.10+ (sem dependencias)."""
import json, sqlite3, threading, webbrowser
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT=Path(__file__).resolve().parent
DB=ROOT/'cnb_campeonatos.db'
HOST='127.0.0.1'; PORT=8765
MODULES={
 'equipes':'Equipes','jogadores':'Jogadores','grupos':'Grupos','fases':'Fases',
 'arbitragem':'Arbitragem','locais':'Locais','criterios':'Critério de classificação',
 'inscricoes':'Editar inscrições','ranking':'Ranking de jogadores','resultado':'Resultado do campeonato',
 'patrocinadores':'Apoios e Patrocinadores','enquetes':'Enquetes',
 'nomes_datas':'Exibição de nomes e datas','moderadores':'Moderadores',
 'seguidores':'Seguidores','visualizacoes':'Visualizações',
 'contatos':'Contatos','cores':'Cor','regras':'Regras do campeonato',
 'premiacoes':'Premiações','anexos':'Anexos', 'localizacao':'Definir localização',
 'relatorio_equipes':'Equipes','relatorio_jogadores':'Jogadores','carteirinhas':'Carteirinhas',
 'sumula':'Súmula','partidas':'Partidas','classificacao':'Classificação',
 'relatorio_ranking':'Ranking de jogadores','html':'HTML de incorporação','api':'API JSON'
}
CONFIG_DEFAULT={
 'titulo':'Campeonato municipal de Barcarena-Cidade- 2026','subtitulo':'Distrital Cidade',
 'descricao':'','inicio':'2026-06-28','termino':'2026-09-27','logo':'','capa':'',
 'privado':False,'status':'Em preparação','midias':False,'comentarios':True,
 'tipo_local':'presencial','pontos_vitoria':'3','pontos_empate':'1','pontos_derrota':'0',
 'vermelho':'1 vermelho','amarelo':'Não','azul':'Não','tempo_suspensao':'Definir manualmente',
 'somar_cartoes':'Somar cartões de todas as fases','contagem_jogos':'Jogadores titulares e reservas',
 'cor':'#142957','contatos':'','regras':'','premiacoes':'','anexos':'','localizacao':'Barcarena - PA'
}

def connect():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c

def init_db():
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS campeonatos (id INTEGER PRIMARY KEY, dados TEXT NOT NULL)')
  c.execute('CREATE TABLE IF NOT EXISTS registros (id INTEGER PRIMARY KEY, campeonato_id INTEGER NOT NULL, modulo TEXT NOT NULL, nome TEXT NOT NULL, detalhes TEXT DEFAULT \'\', extra TEXT DEFAULT \'{}\')')
  if not c.execute('SELECT id FROM campeonatos').fetchone():
   c.execute('INSERT INTO campeonatos (dados) VALUES (?)',(json.dumps(CONFIG_DEFAULT,ensure_ascii=False),))
  # Os numeros de equipes e atletas mostrados nas imagens NAO sao dados importados.

def response_json(handler,value,status=200):
 data=json.dumps(value,ensure_ascii=False).encode('utf-8')
 handler.send_response(status);handler.send_header('Content-Type','application/json; charset=utf-8');handler.send_header('Cache-Control','no-store');handler.send_header('Content-Length',str(len(data)));handler.end_headers();handler.wfile.write(data)

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  path=urlparse(self.path).path
  if path=='/':
   b=HTML.encode('utf-8');self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  q=parse_qs(urlparse(self.path).query)
  with connect() as c:
   if path=='/api/campeonatos':
    return response_json(self,[dict(id=r['id'],**json.loads(r['dados'])) for r in c.execute('SELECT * FROM campeonatos ORDER BY id DESC')])
   if path=='/api/registros':
    try: cid=int(q.get('cid',['1'])[0]);mod=q.get('mod',[''])[0]
    except ValueError:return response_json(self,{'erro':'Parâmetro inválido'},400)
    if mod not in MODULES:return response_json(self,{'erro':'Módulo inválido'},400)
    return response_json(self,[dict(r) for r in c.execute('SELECT * FROM registros WHERE campeonato_id=? AND modulo=? ORDER BY id DESC',(cid,mod))])
  return response_json(self,{'erro':'Não encontrado'},404)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n>500000:return response_json(self,{'erro':'Arquivo grande'},413)
   d=json.loads(self.rfile.read(n))
   path=urlparse(self.path).path
   with connect() as c:
    if path=='/api/campeonato/criar':
     cfg=dict(CONFIG_DEFAULT);cfg.update({k:v for k,v in d.items() if k in cfg})
     cur=c.execute('INSERT INTO campeonatos(dados) VALUES (?)',(json.dumps(cfg,ensure_ascii=False),))
     return response_json(self,{'ok':True,'id':cur.lastrowid})
    if path=='/api/campeonato/salvar':
     cid=int(d['id']);row=c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()
     if not row:return response_json(self,{'erro':'Campeonato não encontrado'},404)
     cfg=json.loads(row['dados']);cfg.update({k:v for k,v in d.get('dados',{}).items() if k in CONFIG_DEFAULT})
     c.execute('UPDATE campeonatos SET dados=? WHERE id=?',(json.dumps(cfg,ensure_ascii=False),cid))
     return response_json(self,{'ok':True})
    if path=='/api/registro/salvar':
     cid=int(d['cid']);mod=d['mod'];name=str(d.get('nome','')).strip();details=str(d.get('detalhes',''))
     if mod not in MODULES or not name:return response_json(self,{'erro':'Preencha o nome do registro e um módulo válido'},400)
     if not c.execute('SELECT 1 FROM campeonatos WHERE id=?',(cid,)).fetchone():return response_json(self,{'erro':'Campeonato inválido'},400)
     extra=json.dumps(d.get('extra',{}),ensure_ascii=False)
     if d.get('id'):
      cur=c.execute('UPDATE registros SET nome=?,detalhes=?,extra=? WHERE id=? AND campeonato_id=? AND modulo=?',(name,details,extra,int(d['id']),cid,mod))
      if not cur.rowcount:return response_json(self,{'erro':'Registro não encontrado'},404)
      rid=int(d['id'])
     else:rid=c.execute('INSERT INTO registros(campeonato_id,modulo,nome,detalhes,extra) VALUES (?,?,?,?,?)',(cid,mod,name,details,extra)).lastrowid
     return response_json(self,{'ok':True,'id':rid})
    if path=='/api/registro/excluir':
     c.execute('DELETE FROM registros WHERE id=? AND campeonato_id=? AND modulo=?',(int(d['id']),int(d['cid']),d['mod']))
     return response_json(self,{'ok':True})
   return response_json(self,{'erro':'Rota não encontrada'},404)
  except (ValueError,KeyError,json.JSONDecodeError,TypeError) as e:return response_json(self,{'erro':'Dados inválidos: '+str(e)},400)

HTML=r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>CNB TV | Campeonatos V1</title><style>
:root{--navy:#142957;--bg:#eef2f7;--text:#26364c;--accent:#2563eb}*{box-sizing:border-box}body{margin:0;background:var(--bg);font:15px Arial,sans-serif;color:var(--text)}header{background:var(--navy);color:white;padding:15px 24px;display:flex;align-items:center;gap:20px;position:sticky;top:0;z-index:5}header h1{font-size:21px;margin:0;flex:1;font-weight:500}button{cursor:pointer;border:0;border-radius:7px;padding:10px 14px;background:#e4eaf4;color:#182b53;font-size:14px}button:hover{filter:brightness(.95)}button.primary{background:var(--navy);color:white}button.link{background:transparent;padding:6px;color:#233d68}button.danger{background:#ef555d;color:white}.container{max-width:1030px;margin:25px auto;padding:0 14px}.panel{background:white;border-radius:15px;padding:24px;margin:20px 0;box-shadow:0 1px 2px #0002}.panel h2{font-size:17px;margin:0 0 18px;border-bottom:1px solid #e9edf1;padding-bottom:12px}.row{display:flex;align-items:center;gap:15px;flex-wrap:wrap;padding:8px 0}.row .grow{flex:1}.group{display:flex;flex-direction:column;gap:5px;flex:1;min-width:215px}label{font-size:13px;color:#5b6779}input,textarea,select{width:100%;font:inherit;padding:11px;border:1px solid #cbd3df;border-radius:6px;background:white}textarea{resize:vertical;min-height:70px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:15px}.tile{background:#fff;padding:22px;border-radius:14px;border:1px solid #e2e6ee;cursor:pointer}.tile:hover{border-color:#7796d3}.tile strong{display:block;font-size:18px;margin-bottom:8px}.muted{color:#728096;font-size:13px}.section-row{display:flex;align-items:center;gap:14px;padding:9px 2px}.section-row .sym{color:#657896;width:24px;font-size:21px}.section-row .title{min-width:0;flex:1}.section-row .action{color:#233d68;background:transparent;padding:7px}.inline{display:flex;gap:12px;flex-wrap:wrap}.inline>*{flex:1}.back{background:transparent;color:white;font-size:23px;padding:0}.notice{border-left:4px solid #7993c8;background:#f3f6fc;padding:12px;border-radius:4px;margin:12px 0} .records{border-collapse:collapse;width:100%;margin-top:15px}.records td,.records th{padding:10px;text-align:left;border-bottom:1px solid #e9edf1}.records td:last-child{text-align:right}.toggle{width:auto}.footer{text-align:center;color:#67768c;font-size:12px;padding:28px}.cover{display:flex;align-items:center;justify-content:center;border:1px dashed #b7c3d6;background:#f2f5fa;border-radius:9px;min-height:105px}.selected{background:#e7eefb}.stat{font-size:28px;font-weight:bold;color:var(--navy)}@media(max-width:600px){.panel{padding:16px}.container{margin:12px auto}.section-row{gap:6px}}
</style></head><body><header><button class="back" onclick="back()">←</button><h1 id="heading">CNB TV • Campeonatos</h1><small>V1 • Protótipo funcional</small></header><main class="container" id="app"></main><div class="footer">CNB TV • Ambiente local de testes. Dados salvos no computador.</div><script>
let page='home',cid=null,mod=null,cam=null,selected=null;const app=document.getElementById('app');const heading=document.getElementById('heading');
const catalog={equipes:'Equipes',jogadores:'Jogadores',grupos:'Grupos',fases:'Fases',arbitragem:'Arbitragem',locais:'Locais',criterios:'Critério de classificação',inscricoes:'Editar inscrições',ranking:'Ranking de jogadores',resultado:'Resultado do campeonato',patrocinadores:'Apoios e Patrocinadores',enquetes:'Enquetes',nomes_datas:'Exibição de nomes e datas',moderadores:'Moderadores',seguidores:'Seguidores',visualizacoes:'Visualizações',contatos:'Contatos',cores:'Cor',regras:'Regras do campeonato',premiacoes:'Premiações',anexos:'Anexos',localizacao:'Definir localização',relatorio_equipes:'Equipes',relatorio_jogadores:'Jogadores',carteirinhas:'Carteirinhas',sumula:'Súmula',partidas:'Partidas',classificacao:'Classificação',relatorio_ranking:'Ranking de jogadores',html:'HTML de incorporação',api:'API JSON'};
function esc(x){return String(x??'').replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]))}async function get(u){let r=await fetch(u);return r.json()}async function post(u,d){let r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});let x=await r.json();if(!r.ok)throw Error(x.erro||'Erro');return x}function title(s){heading.textContent=s}function field(id,label,value='',type='text'){return `<div class="group"><label for="${id}">${esc(label)}</label><input id="${id}" type="${type}" value="${esc(value)}"></div>`}function val(id){return document.getElementById(id).value}function panel(name,body){return `<section class="panel"><h2>${name}</h2>${body}</section>`}function buttonLine(k,icon='▣',action='Editar'){return `<div class="section-row"><span class="sym">${icon}</span><span class="title">${esc(catalog[k])}</span><button class="action" onclick="openMod('${k}')">${action}</button></div>`}function opts(id,options,value){return `<select id="${id}">${options.map(o=>`<option ${String(o)===String(value)?'selected':''}>${esc(o)}</option>`).join('')}</select>`}function updateHeading(){title(page==='home'?'CNB TV • Campeonatos':page==='panel'?cam.titulo:page==='settings'?'Configurações':catalog[mod]||'Campeonato')}
async function home(){page='home';cid=null;title('CNB TV • Campeonatos');let cams=await get('/api/campeonatos');app.innerHTML=`<div class="row"><h2 class="grow">Gerenciamento de campeonatos</h2><button class="primary" onclick="createChamp()">+ Novo campeonato</button></div><div class="grid">${cams.map(c=>`<div class="tile" onclick="openChamp(${c.id})"><strong>${esc(c.titulo)}</strong><p>${esc(c.subtitulo)}</p><small class="muted">${esc(c.status)} • ${esc(c.inicio)} a ${esc(c.termino)}</small><p><button class="primary">Abrir campeonato →</button></p></div>`).join('')}</div>`}async function createChamp(){let nome=prompt('Título do novo campeonato:');if(!nome?.trim())return;let r=await post('/api/campeonato/criar',{titulo:nome.trim(),subtitulo:''});openChamp(r.id)}
async function openChamp(id){cid=id;cam=(await get('/api/campeonatos')).find(x=>x.id===cid);page='panel';updateHeading();let modules=['equipes','jogadores','grupos','fases','partidas','classificacao','ranking','resultado'];app.innerHTML=`<div class="row"><h2 class="grow">${esc(cam.titulo)}</h2><button class="primary" onclick="settings()">⚙ Configurações</button></div>${panel('Painel do campeonato',`<p>${esc(cam.subtitulo)} · ${esc(cam.status)}</p><div class="grid">${modules.map(k=>`<div class="tile" onclick="openMod('${k}')"><strong>${esc(catalog[k])}</strong><span class="muted">Abrir área de gerenciamento →</span></div>`).join('')}</div>`)}<div class="notice">Dados de exemplo das imagens: 24 equipes e 495 jogadores. Esta versão inicia sem importar esses cadastros, evitando criar dados fictícios.</div>`}
async function settings(){page='settings';updateHeading();let c=cam;app.innerHTML=`${panel('Dados básicos',`<div class="inline"><div style="max-width:110px" class="cover">CNB TV</div>${field('titulo','Título',c.titulo)}${field('subtitulo','Subtítulo',c.subtitulo)}</div><div class="cover" style="margin:15px 0">＋ Imagem de capa • 1600 × 533 (campo visual na V1)</div><div class="group"><label>Descrição</label><textarea id="descricao">${esc(c.descricao)}</textarea></div><div class="inline" style="margin-top:12px">${field('inicio','Data de início',c.inicio,'date')}${field('termino','Data de término',c.termino,'date')}</div>${['contatos','cores','regras','premiacoes','anexos'].map(k=>buttonLine(k,'✎')).join('')}<div class="row"><strong>Localização</strong></div><label><input class="toggle" type="radio" name="tipo_local" value="internet" ${c.tipo_local==='internet'?'checked':''}> Campeonato disputado na internet</label><br><label><input class="toggle" type="radio" name="tipo_local" value="presencial" ${c.tipo_local!=='internet'?'checked':''}> Campeonato disputado presencialmente</label>${buttonLine('localizacao','⌖','Definir localização')}`)}<section class="panel"><h2>Campeonato</h2>${['equipes','jogadores','grupos','fases','arbitragem','locais','criterios','inscricoes','ranking','resultado'].map(k=>buttonLine(k)).join('')}</section>${panel('Visibilidade e comunidade',`<div class="section-row"><span class="title">Campeonato Privado • Acessível apenas com o link</span><input class="toggle" id="privado" type="checkbox" ${c.privado?'checked':''}></div><div class="row"><strong>Status do Campeonato</strong>${opts('status',['Em preparação','Em andamento','Concluído','Suspenso'],c.status)}</div>${['patrocinadores','enquetes','nomes_datas'].map(k=>buttonLine(k)).join('')}`)}${panel('Controle dos usuários',`${['moderadores','visualizacoes','seguidores'].map(k=>buttonLine(k,'♟',k==='visualizacoes'?'Mostrar':'Editar')).join('')}<div class="section-row"><span class="title">Mídias dos usuários<br><small class="muted">Visitantes podem enviar mídias (publicadas após moderação)</small></span><input id="midias" class="toggle" type="checkbox" ${c.midias?'checked':''}></div><div class="section-row"><span class="title">Permitir que os usuários enviem comentários</span><input id="comentarios" class="toggle" type="checkbox" ${c.comentarios?'checked':''}></div>`)}${panel('Imprimir Relatórios',`${['relatorio_equipes','relatorio_jogadores','carteirinhas','sumula','partidas','classificacao','relatorio_ranking'].map(k=>buttonLine(k,'▤','Imprimir')).join('')}`)}${panel('Configurações do esporte',`${[['pontos_vitoria','Pontos por vitória',['0','1','2','3','4','5']],['pontos_empate','Pontos por empate',['0','1','2','3']],['pontos_derrota','Pontos por derrota',['0','1','2','3']],['vermelho','Suspensão automática (Cartão Vermelho)',['Não','1 vermelho','2 vermelhos']],['amarelo','Suspensão automática (Cartão Amarelo)',['Não','2 amarelos','3 amarelos','5 amarelos']],['azul','Suspensão automática (Cartão Azul)',['Não','1 azul','2 azuis']],['tempo_suspensao','Tempo de suspensão',['Definir manualmente','1 partida','2 partidas','3 partidas']],['somar_cartoes','Suspensão automática',['Somar cartões de todas as fases','Zerar cartões a cada fase']],['contagem_jogos','Contagem de Jogos',['Jogadores titulares e reservas','Somente jogadores titulares']]].map(([id,label,op])=>`<div class="group" style="margin:0 0 14px"><label>${label}</label>${opts(id,op,c[id])}</div>`).join('')}`)}${panel('Opções avançadas',`${buttonLine('html','▣','Compartilhar')}${buttonLine('api','◇','Mostrar')}`)}<div class="row"><button class="primary" onclick="saveSettings()">Salvar configurações</button><span class="muted">As alterações serão aplicadas ao mesmo campeonato.</span></div>`}
async function saveSettings(){let keys=['titulo','subtitulo','descricao','inicio','termino','status','pontos_vitoria','pontos_empate','pontos_derrota','vermelho','amarelo','azul','tempo_suspensao','somar_cartoes','contagem_jogos'];let dados={};for(let k of keys)dados[k]=val(k);for(let k of ['privado','midias','comentarios'])dados[k]=document.getElementById(k).checked;dados.tipo_local=document.querySelector('input[name=tipo_local]:checked').value;await post('/api/campeonato/salvar',{id:cid,dados});cam={...cam,...dados};alert('Configurações salvas.');}
async function openMod(k){mod=k;page='module';updateHeading();let rows=await get(`/api/registros?cid=${cid}&mod=${k}`);let readOnly=k.startsWith('relatorio_')||['sumula','carteirinhas','classificacao','ranking','resultado','visualizacoes','html','api'].includes(k);let info=readOnly?'Esta área foi criada no fluxo. As regras, cálculos e geração de relatórios serão adicionados depois da análise das telas internas.':'Cadastre e edite registros de teste. As telas específicas serão refinadas com suas próximas imagens.';let exportBtn=k==='api'?`<button onclick="exportApi()">Mostrar JSON de dados</button>`:'';app.innerHTML=`${panel(esc(catalog[k]),`<div class="notice">${info}</div><div class="row"><button onclick="settings()">← Configurações</button>${!readOnly?'<button class="primary" onclick="editRecord()">+ Adicionar</button>':''}${exportBtn}</div><div id="editor"></div><table class="records"><thead><tr><th>Nome</th><th>Informações</th><th>Ações</th></tr></thead><tbody>${rows.length?rows.map(r=>`<tr><td>${esc(r.nome)}</td><td>${esc(r.detalhes)}</td><td>${!readOnly?`<button class="link" onclick="editRecord(${r.id})">Editar</button><button class="link" onclick="deleteRecord(${r.id})">Excluir</button>`:''}</td></tr>`).join(''):'<tr><td colspan="3" class="muted">Nenhum registro cadastrado nesta versão.</td></tr>'}</tbody></table>`)} `;window.currentRows=rows}
function editRecord(id){let r=(window.currentRows||[]).find(x=>x.id===id)||{};selected=id||null;let extra={};try{extra=JSON.parse(r.extra||'{}')}catch{}let special=mod==='jogadores'?`<div class="inline">${field('equipe','Equipe',extra.equipe||'')}${field('apelido','Apelido',extra.apelido||'')}${field('camisa','Camisa',extra.camisa||'')}${field('posicao','Posição',extra.posicao||'')}</div>`:mod==='equipes'?field('grupo','Grupo',extra.grupo||''):mod==='grupos'?field('fase','Fase',extra.fase||''):'';document.getElementById('editor').innerHTML=`<div class="panel" style="background:#f8faff"><h2>${id?'Editar':'Adicionar'} • ${esc(catalog[mod])}</h2>${field('nome','Nome',r.nome||'')}<div class="group"><label>Observações</label><textarea id="detalhes">${esc(r.detalhes||'')}</textarea></div>${special}<div class="row"><button class="primary" onclick="saveRecord()">Salvar</button><button onclick="document.getElementById('editor').innerHTML=''">Cancelar</button></div></div>`;}
async function saveRecord(){let extra={};if(mod==='jogadores')for(let x of ['equipe','apelido','camisa','posicao'])extra[x]=val(x);if(mod==='equipes')extra.grupo=val('grupo');if(mod==='grupos')extra.fase=val('fase');try{await post('/api/registro/salvar',{cid,mod,id:selected,nome:val('nome'),detalhes:val('detalhes'),extra});openMod(mod)}catch(e){alert(e.message)}}async function deleteRecord(id){if(confirm('Excluir este registro?')){await post('/api/registro/excluir',{cid,mod,id});openMod(mod)}}function exportApi(){alert('API local disponível em /api/campeonatos e /api/registros?cid='+cid+'&mod=equipes. Integração pública futura.')}function back(){if(page==='module')settings();else if(page==='settings')openChamp(cid);else home()};home();
</script></body></html>'''

def main():
 init_db()
 try:server=ThreadingHTTPServer((HOST,PORT),Handler)
 except OSError as e:print('Não foi possível abrir o servidor:',e);return
 url=f'http://{HOST}:{PORT}'
 print('\nCNB TV CAMPEONATOS V1\nAbra:',url,'\nPressione Ctrl+C para encerrar.\n')
 threading.Timer(0.9,lambda:webbrowser.open(url)).start()
 try:server.serve_forever()
 except KeyboardInterrupt:server.server_close()
if __name__=='__main__':main()
