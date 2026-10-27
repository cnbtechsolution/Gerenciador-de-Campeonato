"""CNBTV CAMPEONATOS — V2 VISUAL. Rode no IDLE (F5). Python 3.10+, sem pacotes externos."""
import base64
import json
import mimetypes
import re
import shutil
import sqlite3
import threading
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'cnb_campeonatos.db'
HOST, PORT = '127.0.0.1', 8765
ASSETS = ROOT / 'assets'
UPLOADS = ROOT / 'uploads'
UPLOADS.mkdir(exist_ok=True)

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
 'midias':'Fotos, vídeos e notícias','votacoes':'Rankings e votações', 'classificacao_geral':'Classificação geral'
}
DEFAULT = {
 'titulo':'Campeonato municipal de Barcarena-Cidade- 2026','subtitulo':'Distrital Cidade',
 'descricao':'','inicio':'2026-06-28','termino':'2026-09-27','logo':'','capa':'',
 'privado':True,'status':'Em preparação','midias':False,'comentarios':True,
 'tipo_local':'presencial','pontos_vitoria':'3','pontos_empate':'1','pontos_derrota':'0',
 'vermelho':'1 vermelho','amarelo':'Não','azul':'Não','tempo_suspensao':'Definir manualmente',
 'somar_cartoes':'Somar cartões de todas as fases','contagem_jogos':'Jogadores titulares e reservas',
 'cor':'#15295a','contatos':'','regras':'','premiacoes':'','anexos':'','localizacao':'Barcarena - PA'
}

def conn():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    # Se o programa antigo estiver extraído ao lado deste, importar uma cópia na PRIMEIRA abertura.
    if not DB.exists():
        for old in [ROOT.parent/'CNB_Campeonatos_V1'/'cnb_campeonatos.db',
                    ROOT.parent/'CNB_Campeonatos_V1'/'CNB_Campeonatos_V1'/'cnb_campeonatos.db']:
            if old.is_file():
                shutil.copy2(old, DB)
                print('Banco de dados da V1 copiado para esta pasta.'); break
    with conn() as c:
        c.execute('CREATE TABLE IF NOT EXISTS campeonatos (id INTEGER PRIMARY KEY, dados TEXT NOT NULL)')
        c.execute("CREATE TABLE IF NOT EXISTS registros (id INTEGER PRIMARY KEY, campeonato_id INTEGER NOT NULL, modulo TEXT NOT NULL, nome TEXT NOT NULL, detalhes TEXT DEFAULT '', extra TEXT DEFAULT '{}')")
        if not c.execute('SELECT 1 FROM campeonatos LIMIT 1').fetchone():
            c.execute('INSERT INTO campeonatos (dados) VALUES (?)',(json.dumps(DEFAULT,ensure_ascii=False),))

def jsonreply(h, value, code=200):
    b=json.dumps(value,ensure_ascii=False).encode('utf-8')
    h.send_response(code);h.send_header('Content-Type','application/json; charset=utf-8')
    h.send_header('Cache-Control','no-store');h.send_header('Content-Length',str(len(b)))
    h.end_headers();h.wfile.write(b)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def serve_file(self, file, mime):
        if not file.is_file(): return jsonreply(self,{'erro':'Arquivo não encontrado'},404)
        data=file.read_bytes()
        self.send_response(200);self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        u=urlparse(self.path); p=u.path; q=parse_qs(u.query)
        if p=='/': return self.serve_file(ROOT/'index.html','text/html; charset=utf-8')
        if p in ['/assets/app.css','/assets/app.js','/assets/capa_referencia.jpg','/assets/logo_referencia.png']:
            return self.serve_file(ROOT/p.lstrip('/'), mimetypes.guess_type(p)[0] or 'application/octet-stream')
        if p.startswith('/uploads/') and re.fullmatch(r'/uploads/[a-f0-9]{32}\.(?:png|jpg|webp)',p):
            return self.serve_file(ROOT/p.lstrip('/'),mimetypes.guess_type(p)[0] or 'application/octet-stream')
        with conn() as c:
            if p=='/api/campeonatos':
                return jsonreply(self,[dict(id=r['id'],**json.loads(r['dados'])) for r in c.execute('SELECT * FROM campeonatos ORDER BY id DESC')])
            if p=='/api/registros':
                try: cid=int(q.get('cid',['0'])[0]); mod=q.get('mod',[''])[0]
                except ValueError:return jsonreply(self,{'erro':'Parâmetro inválido'},400)
                if mod not in MODULES:return jsonreply(self,{'erro':'Módulo inválido'},400)
                return jsonreply(self,[dict(r) for r in c.execute('SELECT * FROM registros WHERE campeonato_id=? AND modulo=? ORDER BY id DESC',(cid,mod))])
        return jsonreply(self,{'erro':'Rota não encontrada'},404)
    def do_POST(self):
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not (0 < size <= 6000000):return jsonreply(self,{'erro':'Requisição muito grande'},413)
            d=json.loads(self.rfile.read(size));p=urlparse(self.path).path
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
                (UPLOADS/name).write_bytes(raw)
                return jsonreply(self,{'ok':True,'url':'/uploads/'+name})
            with conn() as c:
                if p=='/api/campeonato/criar':
                    cfg=dict(DEFAULT);cfg.update({k:v for k,v in d.items() if k in cfg})
                    if not str(cfg['titulo']).strip():return jsonreply(self,{'erro':'Título necessário'},400)
                    cur=c.execute('INSERT INTO campeonatos(dados) VALUES (?)',(json.dumps(cfg,ensure_ascii=False),))
                    return jsonreply(self,{'ok':True,'id':cur.lastrowid})
                if p=='/api/campeonato/salvar':
                    cid=int(d['id']);r=c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()
                    if not r:return jsonreply(self,{'erro':'Campeonato não encontrado'},404)
                    cfg=json.loads(r['dados']);cfg.update({k:v for k,v in d.get('dados',{}).items() if k in DEFAULT})
                    c.execute('UPDATE campeonatos SET dados=? WHERE id=?',(json.dumps(cfg,ensure_ascii=False),cid))
                    return jsonreply(self,{'ok':True})
                if p=='/api/registro/salvar':
                    cid=int(d['cid']);mod=str(d['mod']);nome=str(d.get('nome','')).strip()
                    if mod not in MODULES or not nome:return jsonreply(self,{'erro':'Nome e módulo são obrigatórios'},400)
                    if cid and not c.execute('SELECT 1 FROM campeonatos WHERE id=?',(cid,)).fetchone():
                        return jsonreply(self,{'erro':'Campeonato inválido'},400)
                    detalhes=str(d.get('detalhes',''));extra=json.dumps(d.get('extra',{}),ensure_ascii=False)
                    if d.get('id'):
                        cur=c.execute('UPDATE registros SET nome=?,detalhes=?,extra=? WHERE id=? AND campeonato_id=? AND modulo=?',
                                      (nome,detalhes,extra,int(d['id']),cid,mod))
                        if not cur.rowcount:return jsonreply(self,{'erro':'Registro não encontrado'},404)
                        rid=int(d['id'])
                    else:
                        rid=c.execute('INSERT INTO registros(campeonato_id,modulo,nome,detalhes,extra) VALUES (?,?,?,?,?)',
                                      (cid,mod,nome,detalhes,extra)).lastrowid
                    return jsonreply(self,{'ok':True,'id':rid})
                if p=='/api/registro/excluir':
                    c.execute('DELETE FROM registros WHERE id=? AND campeonato_id=? AND modulo=?',
                              (int(d['id']),int(d['cid']),str(d['mod'])))
                    return jsonreply(self,{'ok':True})
            return jsonreply(self,{'erro':'Rota não encontrada'},404)
        except (ValueError,KeyError,TypeError,json.JSONDecodeError) as e:
            return jsonreply(self,{'erro':'Dados inválidos: '+str(e)},400)
        except Exception as e:
            print('Falha durante a operação:',e)
            return jsonreply(self,{'erro':'Falha interna; consulte o console do IDLE'},500)

def main():
    init_db()
    try: server=ThreadingHTTPServer((HOST,PORT),Handler)
    except OSError:
        print('Porta 8765 ocupada. Feche a V1 ou outro programa em execução nessa porta.'); return
    url=f'http://{HOST}:{PORT}'
    print('\nCNBTV CAMPEONATOS V2 VISUAL — IDLE\nAbra:',url,'\nCtrl+C para encerrar.\n')
    threading.Timer(0.8,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
if __name__=='__main__':main()
