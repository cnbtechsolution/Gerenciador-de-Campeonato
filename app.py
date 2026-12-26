"""CNBTV CAMPEONATOS V5.3 — IDLE/SQLite ou Render/Supabase PostgreSQL."""
import base64
import json
import mimetypes
import os
import hmac
import binascii
import re
import shutil
import sqlite3
import threading
import uuid
import webbrowser
import socket
import ipaddress
from datetime import date
import v5
import cnb_ops
import cnb_docs
import io
import zipfile
import time
from collections import deque
from sport_rules import SPORT_RULES, normalized, validate_result, standings
from resultado_editor import editor_get, editor_post, editor_init
from ranking_jogadores import ranking_jogadores
from db_backend import connect as db_connect, is_postgres, init_postgres
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
# Banco INDEPENDENTE da versão: C:\Users\<usuário>\CNBTV_Campeonatos\dados
DATA_DIR = Path.home() / 'CNBTV_Campeonatos' / 'dados'
if not is_postgres(): DATA_DIR.mkdir(parents=True, exist_ok=True)
DB = DATA_DIR / 'cnb_campeonatos.db'
HOST, PORT = ('0.0.0.0' if os.environ.get('RENDER') or os.environ.get('CNB_ONLINE')=='1' or is_postgres() else '127.0.0.1'), int(os.environ.get('PORT', '8765'))
ASSETS = ROOT / 'assets'
UPLOADS = DATA_DIR / 'uploads'
if not is_postgres(): UPLOADS.mkdir(parents=True, exist_ok=True)
BACKUPS = DATA_DIR / 'backups'

MODULES = {
 'equipes':'Equipes', 'jogadores':'Jogadores','grupos':'Grupos','fases':'Fases',
 'arbitragem':'Arbitragem','locais':'Locais de jogo','criterios':'Critério de classificação',
 'inscricoes':'Editar inscrições','ranking':'Ranking de jogadores','resultado':'Resultado do campeonato',
 'patrocinadores':'Apoios e Patrocinadores','enquetes':'Enquetes','nomes_datas':'Exibição de nomes e datas',
 'moderadores':'Moderadores','seguidores':'Seguidores','visualizacoes':'Visualizações',
 'contatos':'Contatos','cores':'Cor','regras':'Regras do campeonato','premiacoes':'Premiações',
 'anexos':'Anexos','localizacao':'Definir localização','relatorio_equipes':'Equipes',
 'relatorio_jogadores':'Jogadores','carteirinhas':'Carteirinhas','sumula':'Súmula',
 'partidas':'Partidas','classificacao':'Classificação','relatorio_ranking':'Ranking de jogadores',
 'html':'HTML de incorporação','api':'API JSON','mensagens':'Mensagens','equipe_tecnica':'Equipe Técnica',
 'formulario_equipes':'Formulário das equipes','formulario_jogadores':'Formulário dos jogadores',
 'suspensoes':'Suspensões manuais','midias':'Fotos, vídeos e notícias','votacoes':'Rankings e votações', 'classificacao_geral':'Classificação geral'
}

# Modalidades disponíveis para campeonatos únicos. Identificadores estáveis para os dados.
MODALIDADES = {
 'futebol':'Futebol', 'futsal':'Futsal', 'handebol':'Handebol',
 'basquete':'Basquete', 'volei':'Vôlei', 'volei_praia':'Vôlei de praia',
 'futevolei':'Futevôlei', 'tenis':'Tênis', 'beach_tenis':'Beach tênis',
 'xadrez':'Xadrez', 'bocha':'Bocha', 'hoquei':'Hóquei',
 'atletismo':'Atletismo', 'videogame':'Videogame / eSports'
}
DEFAULT = {
 'modalidade':'futebol','tipo_competicao':'unico','regras_esporte':{},
 'titulo':'Campeonato municipal de Barcarena-Cidade- 2026','subtitulo':'Distrital Cidade',
 'descricao':'','inicio':'2026-06-28','termino':'2026-09-27','logo':'','capa':'',
 'categoria':'','privado':True,'status':'Em preparação','midias':False,'comentarios':True,
 'tipo_local':'presencial','pontos_vitoria':'3','pontos_empate':'1','pontos_derrota':'0',
 'vermelho':'1 vermelho','amarelo':'Não','azul':'Não','tempo_suspensao':'Definir manualmente',
 'somar_cartoes':'Somar cartões de todas as fases','contagem_jogos':'Jogadores titulares e reservas',
 'cor':'#15295a','contatos':'','regras':'','premiacoes':'','anexos':'','localizacao':'Barcarena - PA'
}

# Preferências globais da identidade visual: isoladas das tabelas da V1/V2.
VISUAL_DEFAULT = {
    'preset':'hud', 'nome':'CNBTV Campeonatos', 'slogan':'A TV que tem a sua cara!',
    'logo':'', 'fundo':'', 'primary':'#112e57', 'accent':'#e8324c',
    'surface':'#eef4fc', 'glass':82, 'radius':22, 'glow':True,
    'ambient':True, 'typography':'moderna'
}
VISUAL_PRESETS = {'hud','aurora','classic','carbon','ice','broadcast'}

def visual_config(c):
    row=c.execute("SELECT valor FROM site_config WHERE chave='visual'").fetchone()
    if not row: return dict(VISUAL_DEFAULT)
    try:
        d=json.loads(row['valor']);return dict(VISUAL_DEFAULT,**{k:v for k,v in d.items() if k in VISUAL_DEFAULT})
    except (ValueError,TypeError):return dict(VISUAL_DEFAULT)

def valid_visual(data):
    if not isinstance(data,dict): raise ValueError('Configuração inválida')
    output=dict(VISUAL_DEFAULT)
    output.update({k:v for k,v in data.items() if k in output})
    if output['preset'] not in VISUAL_PRESETS: raise ValueError('Modelo visual inválido')
    for key in ['primary','accent','surface']:
        if not isinstance(output[key],str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', output[key]):
            raise ValueError('Cor inválida: '+key)
    for key in ['nome','slogan']:
        if not isinstance(output[key],str) or len(output[key])>140: raise ValueError('Texto inválido: '+key)
        output[key]=output[key].strip()
    if not output['nome']:raise ValueError('Informe o nome da marca')
    for key in ['logo','fundo']:
        if not isinstance(output[key],str) or (output[key] and not re.fullmatch(r'/uploads/[a-f0-9]{32}\.(?:png|jpg|webp)',output[key])):
            raise ValueError('Imagem inválida: '+key)
    try:output['glass']=int(output['glass']);output['radius']=int(output['radius'])
    except (TypeError,ValueError):raise ValueError('Valor de transparência ou contorno inválido')
    if not (45<=output['glass']<=98 and 8<=output['radius']<=34):raise ValueError('Intensidade fora dos limites')
    output['glow']=bool(output['glow']);output['ambient']=bool(output['ambient'])
    if output['typography'] not in ('moderna','classica'):raise ValueError('Tipografia inválida')
    return output

def conn():
    return db_connect(DB)


def cloud_mode():
    # Ao publicar, exigir credenciais e banco durável (jamais o SQLite temporário).
    return bool(os.environ.get('RENDER') or os.environ.get('CNB_ONLINE') == '1' or is_postgres())


def validate_cloud_config():
    if not cloud_mode():
        return
    if not is_postgres():
        raise RuntimeError('Publicação bloqueada: defina DATABASE_URL do Supabase no Render.')
    if not os.environ.get('CNB_ADMIN_USER') or len(os.environ.get('CNB_ADMIN_PASSWORD', '')) < 12:
        raise RuntimeError('Publicação bloqueada: defina CNB_ADMIN_USER e CNB_ADMIN_PASSWORD (12+ caracteres) no Render.')

def init_db():
    if is_postgres():
        with conn() as c:
            init_postgres(c)
            cnb_ops.init(c,True)
        return
    # Copia o primeiro banco legado localizado: nunca substitui dados existentes.
    if not DB.exists():
        for old in [ROOT/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V3_2_REGRAS'/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V3_1_MODALIDADES'/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V3_FUTURE'/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V2_VISUAL'/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V2_VISUAL'/'CNB_Campeonatos_V2_VISUAL'/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V1'/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V1'/'CNB_Campeonatos_V1'/'cnb_campeonatos.db']:
            if old.is_file():
                shutil.copy2(old, DB)
                source_uploads=old.parent/'uploads'
                if source_uploads.is_dir():
                    for src_image in source_uploads.iterdir():
                        if src_image.is_file() and re.fullmatch(r'[a-f0-9]{32}\.(?:png|jpg|webp)',src_image.name):
                            new_image=UPLOADS/src_image.name
                            if not new_image.exists():shutil.copy2(src_image,new_image)
                print('Banco anterior copiado para a nova versão.'); break
    with conn() as c:
        c.execute('CREATE TABLE IF NOT EXISTS campeonatos (id INTEGER PRIMARY KEY, dados TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS site_config (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)')
        c.execute("CREATE TABLE IF NOT EXISTS registros (id INTEGER PRIMARY KEY, campeonato_id INTEGER NOT NULL, modulo TEXT NOT NULL, nome TEXT NOT NULL, detalhes TEXT DEFAULT '', extra TEXT DEFAULT '{}')")
        editor_init(c)
        cnb_ops.init(c)



def backup_db():
    """Backup SQLite local; Supabase requer política própria de backups externos."""
    if is_postgres():
        return
    BACKUPS.mkdir(parents=True, exist_ok=True)
    target = BACKUPS / f'campeonatos_{date.today().isoformat()}.db'
    if target.exists():
        return
    with conn() as source, sqlite3.connect(target) as dest:
        source.backup(dest)
    # Manter os 30 backups diários mais recentes.
    for old in sorted(BACKUPS.glob('campeonatos_????-??-??.db'),reverse=True)[30:]:
        old.unlink()

def jsonreply(h, value, code=200):
    b=json.dumps(value,ensure_ascii=False).encode('utf-8')
    h.send_response(code);h.send_header('Content-Type','application/json; charset=utf-8')
    h.send_header('Cache-Control','no-store');h.send_header('Content-Length',str(len(b)))
    h.end_headers();h.wfile.write(b)

def committed_reply(h, c, value, code=200):
    # Persistência confirmada antes de dizer ao navegador que salvou.
    c.commit()
    return jsonreply(h, value, code)


def network_addresses():
    """Obtém IPs IPv4 da rede local sem depender de pacotes externos."""
    found = set()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(('1.1.1.1', 80))  # UDP: não envia dados, apenas seleciona interface
            found.add(probe.getsockname()[0])
    except OSError:
        pass
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.add(item[4][0])
    except OSError:
        pass
    return sorted(ip for ip in found if ipaddress.ip_address(ip).is_private and not ipaddress.ip_address(ip).is_loopback)

def organizar_grupos(c, d):
    cid = int(d['cid'])
    acao = d['acao']
    if not is_postgres():
        c.execute('BEGIN IMMEDIATE')
    lock = ' FOR UPDATE' if is_postgres() else ''
    row = c.execute('SELECT dados FROM campeonatos WHERE id=?' + lock, (cid,)).fetchone()
    if not row:
        raise ValueError('Campeonato inválido')
    cfg = json.loads(row['dados'])
    if cfg.get('modalidade') == 'atletismo':
        raise ValueError('Use o painel de provas')
    teams = list(c.execute("SELECT id,nome,extra FROM registros WHERE campeonato_id=? AND modulo='equipes' ORDER BY id" + lock, (cid,)))
    names = [t['nome'] for t in teams]
    if len(set(s.strip().casefold() for s in names)) != len(names):
        raise ValueError('Corrija os nomes repetidos antes de organizar os grupos')
    labels = d['nomes']
    if not isinstance(labels, list) or not 1 <= len(labels) <= 16 or any(
            not isinstance(x, str) or not 1 <= len(x.strip()) <= 40 for x in labels):
        raise ValueError('Use de 1 a 16 nomes de até 40 caracteres')
    labels = [s.strip() for s in labels]
    if len(set(s.casefold() for s in labels)) != len(labels):
        raise ValueError('Os grupos precisam de nomes diferentes')
    groups = {chr(65+i): [] for i in range(len(labels))}
    extras = [json.loads(t['extra'] or '{}') for t in teams]
    if acao in ('salvar', 'gerar'):
        for name, extra in zip(names, extras):
            key = extra.get('grupo') or 'Sem grupo'
            if key in groups:
                groups[key].append(name)
            elif key != 'Sem grupo' or acao == 'gerar':
                raise ValueError('Confira o grupo de ' + name)
    else:
        raise ValueError('Ação inválida')
    count = 0
    if acao == 'gerar':
        if any(len(g) < 2 for g in groups.values()):
            raise ValueError('Inclua pelo menos duas equipes em cada grupo')
        for row in c.execute("SELECT extra FROM registros WHERE campeonato_id=? AND modulo='partidas'", (cid,)):
            if (json.loads(row['extra'] or '{}').get('fase') or '1ª Fase') == '1ª Fase':
                raise ValueError('A primeira fase já tem jogos. Nenhuma partida foi duplicada.')
        for key, pool in groups.items():
            if len(pool) % 2:
                pool.append(None)
            for rodada in range(1, len(pool)):
                for i in range(len(pool)//2):
                    a, b = pool[i], pool[-1-i]
                    if None in (a, b):
                        continue
                    if (i == 0 and rodada % 2 == 0) or i % 2:
                        a, b = b, a
                    data = dict(adversario=b, grupo=key, fase='1ª Fase', rodada=rodada,
                                status='Agendado', gols1=0, gols2=0)
                    c.execute("INSERT INTO registros(campeonato_id,modulo,nome,extra) VALUES (?,?,?,?)",
                              (cid, 'partidas', a, json.dumps(data)))
                    count += 1
                pool = [pool[0], pool[-1]] + pool[1:-1]
    cfg['nomes_grupos'] = labels
    c.execute('UPDATE campeonatos SET dados=? WHERE id=?', (json.dumps(cfg), cid))
    return dict(ok=True, nomes=labels, partidas=count)


_public_rate_lock=threading.Lock()
_public_rate={}
def public_rate(ip,cid):
    now=time.monotonic()
    key=(ip,str(cid)[:30])
    with _public_rate_lock:
        expired=[k for k,v in _public_rate.items() if not v or v[-1]<now-60]
        for k in expired:_public_rate.pop(k,None)
        if key not in _public_rate and len(_public_rate)>=2000:return False
        q=_public_rate.setdefault(key,deque())
        while q and q[0]<now-60:q.popleft()
        if len(q)>=60:return False
        q.append(now)
        return True

class Handler(BaseHTTPRequestHandler):
    def authenticated(self):
        self.role = 'owner'
        if not cloud_mode():
            return True
        header = self.headers.get('Authorization', '')
        supplied_user = supplied_password = ''
        if header.startswith('Basic '):
            try:
                raw = base64.b64decode(header[6:], validate=True).decode('utf-8')
                supplied_user, supplied_password = raw.split(':', 1)
            except (ValueError, UnicodeError, binascii.Error):
                pass
        if (hmac.compare_digest(supplied_user.encode('utf-8'), os.environ.get('CNB_ADMIN_USER', '').encode('utf-8')) and
            hmac.compare_digest(supplied_password.encode('utf-8'), os.environ.get('CNB_ADMIN_PASSWORD', '').encode('utf-8'))):
            return True
        if supplied_user and supplied_password:
            # Individual CNB users. No account password is stored or exposed in plaintext.
            with conn() as c:
                account=cnb_ops.role(c,supplied_user,supplied_password)
            if account:
                self.role=account
                return True
        self.send_response(401)
        self.send_header('WWW-Authenticate', 'Basic realm="CNBTV Campeonatos"')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', '0')
        self.end_headers()
        return False

    def local_only(self):
        """Recusa solicitações que não venham de IP da rede privada ou loopback."""
        if cloud_mode():
            return True  # O Render recebe requisições externas: login é obrigatório.
        try:
            ip = ipaddress.ip_address(self.client_address[0])
            return ip.is_private or ip.is_loopback
        except ValueError:
            return False

    def log_message(self, *args): pass
    def send_bytes(self,data,mime,code=200,filename=None):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        if filename:self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
        self.end_headers();self.wfile.write(data)
    def serve_file(self, file, mime):
        if not file.is_file(): return jsonreply(self,{'erro':'Arquivo não encontrado'},404)
        data=file.read_bytes()
        self.send_response(200);self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.local_only(): return jsonreply(self, {'erro':'Acesso permitido somente na rede local'},403)
        u=urlparse(self.path); p=u.path; q=parse_qs(u.query)
        if p == '/health':
            return jsonreply(self, {'ok': True, 'servico': 'CNBTV Campeonatos', 'versao':'5.1'})
        if p in ('/assets/v5.css','/assets/ops.css','/assets/docs.css','/assets/ops.js'):
            return self.serve_file(ROOT/p.lstrip('/'),mimetypes.guess_type(p)[0] or 'application/octet-stream')
        if p == '/inscricao':
            try:
                with conn() as c:
                    body=cnb_ops.reg_page(c,int(q.get('cid',['0'])[0]),q.get('token',[''])[0],visual_config(c))
                return self.send_bytes(body.encode('utf-8'),'text/html; charset=utf-8')
            except (ValueError,KeyError,TypeError):return self.send_bytes(b'Inscricoes indisponiveis','text/plain; charset=utf-8',404)

        if p in ('/', '/publico'):
            try:
                with conn() as c:
                    code, body = v5.public_page(c,q,visual_config(c))
                return self.send_bytes(body.encode('utf-8'),'text/html; charset=utf-8',code)
            except (ValueError,TypeError):return jsonreply(self,{'erro':'Campeonato inválido'},400)
        if p=='/publico/material':
            try:
                with conn() as c:
                    cid=int(q.get('cid',['0'])[0]);rid=int(q.get('id',['0'])[0])
                    if not v5.championship(c,cid,True):raise ValueError('Material indisponível')
                    r=cnb_ops.one(c,cid,'ops_conteudo',rid);x=r['extra'];name=x.get('arquivo','')
                    if not x.get('publicado') or not re.fullmatch(r'[a-f0-9]{32}\.(?:png|jpg|webp|pdf)',name):raise ValueError('Material indisponível')
                    if is_postgres():
                        row=c.execute('SELECT mime,conteudo FROM arquivos_upload WHERE nome=?',(name,)).fetchone()
                        if not row:raise ValueError('Material indisponível')
                        blob=bytes(row['conteudo']);mime=row['mime']
                    else:
                        file=UPLOADS/name
                        if not file.is_file():raise ValueError('Material indisponível')
                        blob=file.read_bytes();mime=mimetypes.guess_type(name)[0]
                return self.send_bytes(blob,mime,filename='CNBTV-documento.pdf' if name.endswith('.pdf') else None)
            except (ValueError,KeyError,TypeError):return jsonreply(self,{'erro':'Material indisponível'},404)
        if p == '/publico/logo':
            # O único upload exposto é a marca global escolhida pelo administrador.
            with conn() as c:
                logo=visual_config(c).get('logo','')
                if not re.fullmatch(r'/uploads/[a-f0-9]{32}\.(?:png|jpg|webp)',logo):
                    return jsonreply(self,{'erro':'Logo não configurada'},404)
                name=Path(logo).name
                if is_postgres():
                    row=c.execute('SELECT mime,conteudo FROM arquivos_upload WHERE nome=?',(name,)).fetchone()
                    if row:return self.send_bytes(bytes(row['conteudo']),row['mime'])
                    return jsonreply(self,{'erro':'Logo não encontrada'},404)
            return self.serve_file(UPLOADS/name,mimetypes.guess_type(name)[0] or 'application/octet-stream')
        if not self.authenticated(): return
        if p == '/admin': return self.serve_file(ROOT/'index.html','text/html; charset=utf-8')
        if p in ['/assets/app.css','/assets/future.css','/assets/app.js','/assets/sport_rules.js','/assets/sport_rules.css','/assets/hud_v34.css','/assets/resultado_v38.css','/assets/resultado_v38.js','/assets/capa_referencia.jpg','/assets/logo_referencia.png','/assets/cnb_admin.css']:
            return self.serve_file(ROOT/p.lstrip('/'), mimetypes.guess_type(p)[0] or 'application/octet-stream')
        if p.startswith('/uploads/') and re.fullmatch(r'/uploads/[a-f0-9]{32}\.(?:png|jpg|webp)',p):
            if is_postgres():
                with conn() as c:
                    row = c.execute('SELECT mime,conteudo FROM arquivos_upload WHERE nome=?',
                                    (Path(p).name,)).fetchone()
                if row is None:
                    return jsonreply(self,{'erro':'Arquivo não encontrado'},404)
                binary = bytes(row['conteudo'])
                self.send_response(200)
                self.send_header('Content-Type',row['mime'])
                self.send_header('Content-Length',str(len(binary)))
                self.send_header('Cache-Control','private, max-age=3600')
                self.end_headers()
                self.wfile.write(binary)
                return
            return self.serve_file(UPLOADS/Path(p).name,mimetypes.guess_type(p)[0] or 'application/octet-stream')
        if p=='/api/central/backup':
            if self.role!='owner':return jsonreply(self,{'erro':'Acesso restrito'},403)
            if is_postgres():return jsonreply(self,{'erro':'Use backups do Supabase'},400)
            try:
                import tempfile
                with tempfile.TemporaryDirectory() as temp:
                    dest=Path(temp)/'cnb_campeonatos.db'
                    with sqlite3.connect(DB) as source, sqlite3.connect(dest) as target:source.backup(target)
                    output=io.BytesIO()
                    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
                        z.write(dest,'cnb_campeonatos.db')
                        for img in UPLOADS.iterdir():
                            if img.is_file() and re.fullmatch(r'[a-f0-9]{32}\.(?:png|jpg|webp|pdf)',img.name):z.write(img,'uploads/'+img.name)
                    return self.send_bytes(output.getvalue(),'application/zip',filename='CNBTV-backup-'+date.today().isoformat()+'.zip')
            except OSError:return jsonreply(self,{'erro':'Não foi possível criar backup'},500)
        with conn() as c:
            if p in ('/central','/documentos','/api/central/documento','/api/central/snapshot','/api/central/arte') or (p=='/api/exportar' and q.get('tipo',[''])[0] in ('sumula','carteirinhas')):
                try:
                    cid=int(q.get('cid',['0'])[0]);pid=int(q.get('id',['0'])[0]);kind=q.get('tipo',[''])[0];visual=visual_config(c)
                    if p=='/central':return self.send_bytes(cnb_ops.admin_page(c,q,visual,self.role).encode('utf-8'),'text/html; charset=utf-8')
                    if p=='/documentos':return self.send_bytes(cnb_docs.html_doc(c,cid,kind,pid,visual).encode('utf-8'),'text/html; charset=utf-8')
                    if p=='/api/central/snapshot':
                        return self.send_bytes(cnb_ops.js(cnb_ops.snapshot(c,cid)).encode('utf-8'),'application/json; charset=utf-8',filename='CNBTV-campeonato.json')
                    def load_image(url):
                        if not isinstance(url,str) or not re.fullmatch(r'/uploads/[a-f0-9]{32}\.(?:png|jpg|webp)',url):return None
                        name=Path(url).name
                        if is_postgres():
                            row=c.execute('SELECT conteudo FROM arquivos_upload WHERE nome=?',(name,)).fetchone()
                            return bytes(row['conteudo']) if row else None
                        path=UPLOADS/name
                        return path.read_bytes() if path.is_file() and path.stat().st_size<=3000000 else None
                    if p=='/api/central/arte':
                        return self.send_bytes(cnb_docs.result_art(c,cid,pid,visual,load_image),'image/png',filename='CNBTV-resultado-'+str(pid)+'.png')
                    fmt=q.get('formato',['pdf'])[0].lower()
                    if fmt=='pdf':return self.send_bytes(cnb_docs.pdf_doc(c,cid,kind,pid,visual,load_image),'application/pdf',filename=kind+('-'+str(pid) if pid else '')+'.pdf')
                    import cnb_office
                    mime,blob=cnb_office.export(c,cid,kind,pid,fmt,visual,load_image)
                    return self.send_bytes(blob,mime,filename=kind+('-'+str(pid) if pid else '')+'.'+fmt)
                except PermissionError:return jsonreply(self,{'erro':'Acesso restrito'},403)
                except (ValueError,KeyError,TypeError) as e:return jsonreply(self,{'erro':str(e)},400)
            if p=='/api/exportar':
                try:
                    cid=int(q.get('cid',['0'])[0]); kind=q.get('tipo',[''])[0]; fmt=q.get('formato',['pdf'])[0]
                    pid=int(q.get('id',['0'])[0]) or None
                    mime,data=v5.export(c,cid,kind,fmt,pid)
                    return self.send_bytes(data,mime,filename='CNBTV-'+kind+'.'+fmt)
                except (ValueError,KeyError,TypeError) as e:return jsonreply(self,{'erro':str(e)},400)
            if p=='/api/partida/editor':
                try:return jsonreply(self, editor_get(c,q))
                except (ValueError,KeyError,TypeError) as e:return jsonreply(self,{'erro':str(e)},400)
            if p=='/api/ranking/jogadores':
                try:return jsonreply(self,ranking_jogadores(c,(q.get('cid') or [''])[0]))
                except (ValueError,TypeError) as e:return jsonreply(self,{'erro':str(e)},400)
            if p=='/api/armazenamento':
                if is_postgres():
                    return jsonreply(self, {'banco': 'PostgreSQL / Supabase', 'persistente': True,
                                            'pasta_dados': 'Supabase', 'pasta_backups': 'Configure backups no Supabase'})
                return jsonreply(self, {'banco': str(DB), 'pasta_dados': str(DATA_DIR),
                                        'pasta_backups': str(BACKUPS), 'persistente': True})
            if p=='/api/visual':return jsonreply(self,visual_config(c))
            if p=='/api/modalidades':return jsonreply(self,SPORT_RULES)
            if p=='/api/regras':
                try: cid=int(q.get('cid',['0'])[0])
                except ValueError:return jsonreply(self,{'erro':'Campeonato inválido'},400)
                row=c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()
                if not row:return jsonreply(self,{'erro':'Campeonato não encontrado'},404)
                cfg=json.loads(row['dados'])
                return jsonreply(self,normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte')))
            if p=='/api/classificacao':
                try: cid=int(q.get('cid',['0'])[0])
                except ValueError:return jsonreply(self,{'erro':'Campeonato inválido'},400)
                row=c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()
                if not row:return jsonreply(self,{'erro':'Campeonato não encontrado'},404)
                cfg=json.loads(row['dados'])
                rule=normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte'))
                teams=[r['nome'] for r in c.execute("SELECT nome FROM registros WHERE campeonato_id=? AND modulo='equipes'",(cid,))]
                games=[{'id':r['id'],'nome':r['nome'],'extra':json.loads(r['extra'] or '{}')} for r in c.execute("SELECT id,nome,extra FROM registros WHERE campeonato_id=? AND modulo='partidas'",(cid,))]
                fase = q.get('fase', [''])[0]
                if fase:
                    games = [g for g in games if (g['extra'].get('fase') or '1ª Fase') == fase]
                table=standings(rule,teams,games) if rule['metodo']!='marca' else []
                if rule['metodo']=='placar':
                    game_map={g['id']:g for g in games if g['extra'].get('status')=='Encerrado'}
                    by_team={r['nome']:r for r in table}
                    for item in table:item.update(amarelos=0,vermelhos=0,expulsoes=0)
                    for rec in c.execute('SELECT partida_id,dados FROM partida_editor_v38 WHERE campeonato_id=?',(cid,)):
                        game=game_map.get(rec['partida_id'])
                        if not game:continue
                        try:ev=json.loads(rec['dados'] or '{}').get('eventos',[])
                        except (ValueError,TypeError):continue
                        for occurrence in ev:
                            team=by_team.get(occurrence.get('equipe'))
                            if not team:continue
                            kind=occurrence.get('tipo')
                            if kind=='amarelo':
                                team['amarelos']+=1
                                if occurrence.get('segundo_amarelo'):team['expulsoes']+=1;team['vermelhos']+=1
                            elif kind=='vermelho':team['vermelhos']+=1;team['expulsoes']+=1
                return jsonreply(self,table)
            if p=='/api/campeonatos':
                return jsonreply(self,[dict(id=r['id'],**json.loads(r['dados'])) for r in c.execute('SELECT * FROM campeonatos ORDER BY id DESC')])
            if p=='/api/registros':
                try: cid=int(q.get('cid',['0'])[0]); mod=q.get('mod',[''])[0]
                except ValueError:return jsonreply(self,{'erro':'Parâmetro inválido'},400)
                if mod not in MODULES:return jsonreply(self,{'erro':'Módulo inválido'},400)
                return jsonreply(self,[dict(r) for r in c.execute('SELECT * FROM registros WHERE campeonato_id=? AND modulo=? ORDER BY id DESC',(cid,mod))])
        return jsonreply(self,{'erro':'Rota não encontrada'},404)
    def do_POST(self):
        if not self.local_only(): return jsonreply(self, {'erro':'Acesso permitido somente na rede local'},403)
        p=urlparse(self.path).path
        public=p=='/api/publico/acao'
        if not public:
            if not self.authenticated():return
            if self.role=='consulta':return jsonreply(self,{'erro':'Perfil de consulta, somente leitura'},403)
            if p=='/api/visual/salvar' and self.role!='owner':return jsonreply(self,{'erro':'Somente administrador principal'},403)
        # JSON obrigatório impede posts via formulários maliciosos de terceiros.
        if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
            return jsonreply(self, {'erro': 'Envie JSON (application/json)'}, 415)
        origin = self.headers.get('Origin', '')
        if origin and urlparse(origin).netloc.lower() != self.headers.get('Host', '').lower():
            return jsonreply(self, {'erro':'Origem não autorizada'},403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not (0 < size <= 6000000):return jsonreply(self,{'erro':'Requisição muito grande'},413)
            if public and size>16000:return jsonreply(self,{'erro':'Requisição muito grande'},413)
            d=json.loads(self.rfile.read(size))
            if not isinstance(d,dict):raise ValueError('Objeto JSON requerido')
            if p in ('/api/publico/acao','/api/central/acao'):
                if public and not public_rate(self.client_address[0],d.get('cid')):
                    return jsonreply(self,{'erro':'Muitas solicitações. Aguarde um minuto.'},429)
                try:
                    with conn() as c:
                        if not is_postgres():c.execute('BEGIN IMMEDIATE')
                        elif str(d.get('cid','')).isdigit() and int(d['cid']):
                            c.execute('SELECT id FROM campeonatos WHERE id=? FOR UPDATE',(int(d['cid']),)).fetchone()
                        def store_file(uri,kind):
                            if not isinstance(uri,str):raise ValueError('Arquivo inválido')
                            mat=re.fullmatch(r'data:(image/png|image/jpeg|image/webp|application/pdf);base64,([A-Za-z0-9+/=]+)',uri)
                            if not mat:raise ValueError('Envie PNG, JPG, WebP ou PDF')
                            mime=mat.group(1);raw=base64.b64decode(mat.group(2),validate=True)
                            if not 100<len(raw)<=3000000:raise ValueError('Arquivo acima do limite ou vazio')
                            if mime=='application/pdf':
                                if not raw.startswith(b'%PDF-') or kind!='Documento':raise ValueError('PDF deve ser publicado como Documento')
                                ext='pdf'
                            else:
                                if kind=='Vídeo':raise ValueError('Use um link público para vídeo')
                                if not ((mime=='image/png' and raw.startswith(b'\x89PNG\r\n\x1a\n')) or (mime=='image/jpeg' and raw.startswith(b'\xff\xd8')) or (mime=='image/webp' and raw.startswith(b'RIFF') and raw[8:12]==b'WEBP')):raise ValueError('Formato de imagem não confere')
                                ext={'image/png':'png','image/jpeg':'jpg','image/webp':'webp'}[mime]
                            name=uuid.uuid4().hex+'.'+ext
                            if is_postgres():c.execute('INSERT INTO arquivos_upload(nome,mime,conteudo) VALUES (?,?,?)',(name,mime,raw))
                            else:(UPLOADS/name).write_bytes(raw)
                            return name
                        result=cnb_ops.public_action(c,d) if public else cnb_ops.action(c,d,self.role,os.environ.get('CNB_ADMIN_USER','admin'),store_file)
                        return committed_reply(self,c,result)
                except PermissionError:return jsonreply(self,{'erro':'Acesso restrito'},403)
            if p=='/api/imagem':
                s=str(d.get('data',''))
                mat=re.fullmatch(r'data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=\s]+)',s)
                if not mat:return jsonreply(self,{'erro':'Selecione imagem PNG, JPG ou WebP'},400)
                raw=base64.b64decode(mat.group(2),validate=False)
                if not (100 < len(raw) <= 3000000):return jsonreply(self,{'erro':'Imagem deve ter até 3 MB'},413)
                tp=mat.group(1)
                if not ((tp=='png' and raw.startswith(b'\x89PNG\r\n\x1a\n')) or
                        (tp=='jpeg' and raw.startswith(b'\xff\xd8')) or
                        (tp=='webp' and raw.startswith(b'RIFF') and raw[8:12]==b'WEBP')):
                    return jsonreply(self,{'erro':'Formato de imagem não confere'},400)
                name=f'{uuid.uuid4().hex}.{ "jpg" if tp=="jpeg" else tp}'
                if is_postgres():
                    with conn() as c:
                        c.execute('INSERT INTO arquivos_upload(nome,mime,conteudo) VALUES (?,?,?)',
                                  (name,'image/jpeg' if tp=='jpeg' else 'image/'+tp, raw))
                else:
                    (UPLOADS/name).write_bytes(raw)
                return jsonreply(self,{'ok':True,'url':'/uploads/'+name})
            with conn() as c:
                if p=='/api/grupos':
                    return committed_reply(self, c, organizar_grupos(c, d))
                if p=='/api/partida/editor/acao':
                    if not is_postgres():c.execute('BEGIN IMMEDIATE')
                    else:c.execute('SELECT id FROM campeonatos WHERE id=? FOR UPDATE',(int(d['cid']),)).fetchone()
                    result=editor_post(c,d)
                    if d.get('acao') in ('status','gol','placar','cartao','apagar_evento','vincular_gol'):
                        cnb_ops.advance_ready(c,int(d['cid']));cnb_ops.sync_discipline(c,int(d['cid']))
                    return committed_reply(self,c,result)
                if p=='/api/visual/salvar':
                    values=valid_visual(d)
                    c.execute("INSERT INTO site_config(chave,valor) VALUES('visual',?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor", (json.dumps(values,ensure_ascii=False),))
                    return committed_reply(self,c,{'ok':True,'visual':values})
                if p=='/api/campeonato/criar':
                    cfg=dict(DEFAULT);cfg.update({k:v for k,v in d.items() if k in cfg})
                    if cfg['modalidade'] not in MODALIDADES:return jsonreply(self,{'erro':'Modalidade inválida'},400)
                    cfg['regras_esporte']=normalized(cfg['modalidade'],cfg.get('regras_esporte')) if cfg.get('regras_esporte') else {}
                    if cfg['tipo_competicao'] != 'unico':return jsonreply(self,{'erro':'Tipo de competição inválido'},400)
                    if not str(cfg['titulo']).strip():return jsonreply(self,{'erro':'Título necessário'},400)
                    cur=c.execute('INSERT INTO campeonatos(dados) VALUES (?)',(json.dumps(cfg,ensure_ascii=False),))
                    return committed_reply(self,c,{'ok':True,'id':cur.lastrowid})
                if p=='/api/campeonato/salvar':
                    cid=int(d['id']);r=c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()
                    if not r:return jsonreply(self,{'erro':'Campeonato não encontrado'},404)
                    cfg=json.loads(r['dados']);cfg.update({k:v for k,v in d.get('dados',{}).items() if k in DEFAULT})
                    if cfg.get('modalidade','futebol') not in MODALIDADES:return jsonreply(self,{'erro':'Modalidade inválida'},400)
                    old_cfg=json.loads(r['dados'])
                    if cfg.get('modalidade')!=old_cfg.get('modalidade','futebol'):
                        n=c.execute("SELECT COUNT(*) FROM registros WHERE campeonato_id=? AND modulo IN ('partidas','resultado')",(cid,)).fetchone()[0]
                        if n:return jsonreply(self,{'erro':'Não é possível trocar a modalidade com partidas ou resultados existentes. Crie outro campeonato para essa modalidade.'},400)
                        cfg['regras_esporte']={}
                    cfg['regras_esporte']=normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte')) if cfg.get('regras_esporte') else {}
                    if cfg.get('tipo_competicao','unico') != 'unico':return jsonreply(self,{'erro':'Tipo de competição inválido'},400)
                    c.execute('UPDATE campeonatos SET dados=? WHERE id=?',(json.dumps(cfg,ensure_ascii=False),cid))
                    return committed_reply(self,c,{'ok':True})
                if p=='/api/registro/salvar':
                    cid=int(d['cid']);mod=str(d['mod']);nome=str(d.get('nome','')).strip()
                    if mod not in MODULES or not nome:return jsonreply(self,{'erro':'Nome e módulo são obrigatórios'},400)
                    if cid and not c.execute('SELECT 1 FROM campeonatos WHERE id=?',(cid,)).fetchone():
                        return jsonreply(self,{'erro':'Campeonato inválido'},400)
                    detalhes=str(d.get('detalhes',''))
                    extra_data=d.get('extra',{})
                    if not isinstance(extra_data,dict):raise ValueError('Dados extras inválidos')
                    if mod=='equipes':
                        for key in ('cor_primaria','cor_secundaria'):
                            if extra_data.get(key) and not re.fullmatch(r'#[0-9a-fA-F]{6}',str(extra_data[key])):raise ValueError('Cor de equipe inválida')
                    if mod in ('jogadores','equipe_tecnica') and extra_data.get('equipe'):
                        if not c.execute("SELECT 1 FROM registros WHERE campeonato_id=? AND modulo='equipes' AND nome=?",(cid,extra_data['equipe'])).fetchone():
                            raise ValueError('Informe o nome exato de uma equipe cadastrada')
                    if mod=='suspensoes':
                        aid=int(extra_data.get('jogador_id') or 0)
                        if not c.execute("SELECT 1 FROM registros WHERE campeonato_id=? AND modulo='jogadores' AND id=?",(cid,aid)).fetchone():
                            raise ValueError('Atleta não encontrado neste campeonato')
                        if extra_data.get('status') not in ('Ativa','Cumprida','Cancelada'):raise ValueError('Status inválido')
                        for key in ('inicio','fim'):
                            if extra_data.get(key):date.fromisoformat(extra_data[key])
                        if extra_data.get('inicio') and extra_data.get('fim') and extra_data['fim']<extra_data['inicio']:raise ValueError('Fim anterior ao início')
                    if mod=='partidas' and cid:
                        if not is_postgres():c.execute('BEGIN IMMEDIATE')
                        else:c.execute('SELECT id FROM campeonatos WHERE id=? FOR UPDATE',(cid,)).fetchone()
                        if d.get('id'):
                            old=c.execute("SELECT nome,extra FROM registros WHERE id=? AND campeonato_id=? AND modulo='partidas'",(int(d['id']),cid)).fetchone()
                            if old:
                                previous=json.loads(old['extra'] or '{}')
                                if previous.get('chave_cnb'):
                                    if old['nome']!=nome or previous.get('adversario')!=extra_data.get('adversario'):
                                        raise ValueError('Use a Central CNB para atualizar classificados do chaveamento')
                                    extra_data['chave_cnb']=previous['chave_cnb']
                                if (previous.get('gols1'),previous.get('gols2'),previous.get('status'))!=(extra_data.get('gols1'),extra_data.get('gols2'),extra_data.get('status')):
                                    extra_data.pop('vencedor_desempate',None);extra_data.pop('criterio_desempate',None)
                        row=c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()
                        cfg=json.loads(row['dados'])
                        rules=normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte'))
                        if rules['metodo']=='marca':raise ValueError('Atletismo usa Resultados por prova')
                        adversario=str(extra_data.get('adversario',''))
                        if not adversario or adversario==nome:raise ValueError('Selecione dois participantes diferentes')
                        teams={r['nome'] for r in c.execute("SELECT nome FROM registros WHERE campeonato_id=? AND modulo='equipes'",(cid,))}
                        if nome not in teams or adversario not in teams:raise ValueError('Participantes não cadastrados')
                        # Preserva os demais dados de partidas, fases e registros anteriores.
                        extra_data={**extra_data,**validate_result(rules,extra_data)}
                    if mod=='resultado' and cid:
                        row=c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()
                        cfg=json.loads(row['dados'])
                        rules=normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte'))
                        if rules['metodo']=='marca':
                            prova=str(extra_data.get('prova','')).strip()
                            if not prova:raise ValueError('Informe a prova de atletismo')
                            from sport_rules import _score
                            extra_data['marca']=_score(extra_data.get('marca',0))
                            if extra_data['marca']==0:raise ValueError('Informe uma marca maior que zero')
                            if extra_data.get('criterio') not in ('tempo','distancia'):
                                raise ValueError('Critério da prova inválido')
                    extra=json.dumps(extra_data,ensure_ascii=False)
                    if d.get('id'):
                        cur=c.execute('UPDATE registros SET nome=?,detalhes=?,extra=? WHERE id=? AND campeonato_id=? AND modulo=?',
                                      (nome,detalhes,extra,int(d['id']),cid,mod))
                        if not cur.rowcount:return jsonreply(self,{'erro':'Registro não encontrado'},404)
                        rid=int(d['id'])
                    else:
                        rid=c.execute('INSERT INTO registros(campeonato_id,modulo,nome,detalhes,extra) VALUES (?,?,?,?,?)',
                                      (cid,mod,nome,detalhes,extra)).lastrowid
                    if mod=='partidas' and cid:
                        cnb_ops.advance_ready(c,cid);cnb_ops.sync_discipline(c,cid)
                    return committed_reply(self,c,{'ok':True,'id':rid})
                if p=='/api/registro/excluir':
                    cid=int(d['cid']);rid=int(d['id']);mod=str(d['mod'])
                    if mod=='partidas' and any(rid in (x['extra'].get('partida_id'),x['extra'].get('a_origem'),x['extra'].get('b_origem')) for x in cnb_ops.read(c,cid,'chave')):
                        raise ValueError('Partida vinculada ao chaveamento. Preserve a trilha de resultados.')
                    if mod=='equipes':
                        team=cnb_ops.one(c,cid,'equipes',rid)['nome']
                        if any(team in (g['nome'],g['extra'].get('adversario')) for g in v5.records(c,cid,'partidas')) or any(a['extra'].get('equipe')==team for a in v5.records(c,cid,'jogadores')):
                            raise ValueError('Equipe vinculada a partidas ou atletas')
                    if mod=='jogadores' and any(str(r['extra'].get('jogador_id'))==str(rid) for r in v5.records(c,cid,'suspensoes')):
                        raise ValueError('Atleta com histórico disciplinar; preserve os registros')
                    c.execute('DELETE FROM registros WHERE id=? AND campeonato_id=? AND modulo=?',
                              (int(d['id']),int(d['cid']),str(d['mod'])))
                    return committed_reply(self,c,{'ok':True})
            return jsonreply(self,{'erro':'Rota não encontrada'},404)
        except (ValueError,KeyError,TypeError,json.JSONDecodeError) as e:
            return jsonreply(self,{'erro':'Dados inválidos: '+str(e)},400)
        except Exception as e:
            print('Falha durante a operação:',e)
            return jsonreply(self,{'erro':'Falha interna; consulte o console do IDLE'},500)

def main():
    validate_cloud_config()
    # Cópia adicional, feita uma única vez, antes de usar a V3.8.
    # Não troca nem apaga o banco permanente original.
    if not is_postgres() and DB.is_file():
        BACKUPS.mkdir(parents=True,exist_ok=True)
        antes=BACKUPS/'ANTES_DA_V5_1.db'
        if not antes.exists():
            with sqlite3.connect(DB) as origem, sqlite3.connect(antes) as destino:
                origem.backup(destino)
            print('Backup de segurança antes da V5.1:',antes)
    init_db()
    backup_db()
    try: server=ThreadingHTTPServer((HOST,PORT),Handler)
    except OSError:
        print(f'Porta {PORT} ocupada. Feche outro programa nessa porta.'); return
    url=f'http://127.0.0.1:{PORT}'
    print('\nCNBTV CAMPEONATOS V5.3 — SUPABASE / GITHUB / RENDER / IDLE')
    print('No computador:', url)
    addresses=[]
    if cloud_mode():
        print('Modo online protegido por senha. Banco de dados: Supabase PostgreSQL.')
    elif addresses:
        print('No CELULAR, conectado no mesmo Wi-Fi:')
        for addr in addresses: print('  http://{}:{}'.format(addr, PORT))
    elif not cloud_mode():
        print('Modo local: acesso somente neste computador.')
    print('Admin:', url+'/admin', '\nBanco:', 'Supabase PostgreSQL' if is_postgres() else DB)
    if not cloud_mode():
        print('Modo local sem senha, restrito ao computador.')
    print('Ctrl+C para encerrar.\n')
    if not cloud_mode():
        threading.Timer(0.8,lambda:webbrowser.open(url+'/admin')).start()
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
if __name__=='__main__':main()

