import base64
import contextlib
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest.mock import patch
import app

class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        root=Path(cls.temp.name)
        cls.patch=patch.multiple(app,DATA_DIR=root,DB=root/'test.db',UPLOADS=root/'uploads',BACKUPS=root/'backups')
        cls.patch.start()
        app.UPLOADS.mkdir()
        app.init_db()
        cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.patch.stop();cls.temp.cleanup()
    def req(self,path,data=None,auth=False):
        headers={}
        if data is not None:headers['Content-Type']='application/json'
        if auth:headers['Authorization']='Basic '+base64.b64encode(b'admin:long-test-password').decode()
        req=urllib.request.Request(self.url+path,data=None if data is None else json.dumps(data).encode(),headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=5) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    def post(self,path,data):
        code,body=self.req(path,data,True);self.assertEqual(code,200,body);return json.loads(body)
    def test_flow(self):
        self.assertEqual(self.req('/health')[0],200)
        self.assertIn(b'CNBTV',self.req('/admin')[1])
        cid=self.post('/api/campeonato/criar',{'titulo':'Copa Teste <script>','modalidade':'futsal','privado':True})['id']
        self.assertEqual(self.req(f'/publico?cid={cid}')[0],404)
        def rec(mod,nome,extra):
            return self.post('/api/registro/salvar',{'cid':cid,'mod':mod,'nome':nome,'extra':extra})['id']
        for name in ['Azul','Vermelho','Branco']:rec('equipes',name,{'grupo':'A'})
        aid=rec('jogadores','Atleta Teste',{'equipe':'Azul','camisa':10,'documento':'SEGREDO123','telefone':'SEGREDO456'})
        rec('suspensoes','Punição teste',{'jogador_id':aid,'status':'Ativa','inicio':'2026-12-01','fim':'2026-12-31'})
        result=self.post('/api/grupos',{'cid':cid,'acao':'gerar','nomes':['Grupo Principal']});self.assertEqual(result['partidas'],3)
        self.assertEqual(self.req('/api/grupos',{'cid':cid,'acao':'gerar','nomes':['Grupo Principal']})[0],400)
        games=json.loads(self.req(f'/api/registros?cid={cid}&mod=partidas')[1]);game=games[0]
        x=json.loads(game['extra']);x.update(status='Encerrado',gols1=2,gols2=1,data='2026-12-25',hora='21:00',local='Ginásio')
        self.post('/api/registro/salvar',{'cid':cid,'mod':'partidas','id':game['id'],'nome':game['nome'],'extra':x})
        table=json.loads(self.req(f'/api/classificacao?cid={cid}')[1]);self.assertEqual(table[0]['pts'],3)
        self.post('/api/campeonato/salvar',{'id':cid,'dados':{'privado':False}})
        public=self.req(f'/publico?cid={cid}')[1]
        for text in [b'Grupo Principal',b'Gin',b'Atleta Teste',b'&lt;script&gt;']:self.assertIn(text,public)
        for text in [b'SEGREDO123',b'SEGREDO456',b'<script>']:self.assertNotIn(text,public)
        for fmt in ['pdf','xlsx','docx','csv']:
            for kind in ['sumula','classificacao','equipes','jogadores','partidas','ranking']:
                code,body=self.req(f'/api/exportar?cid={cid}&tipo={kind}&formato={fmt}&id={game["id"]}')
                self.assertEqual(code,200,body)
                if fmt=='pdf':
                    self.assertTrue(body.startswith(b'%PDF'))
                    try:
                        from pypdf import PdfReader
                        self.assertTrue(PdfReader(io.BytesIO(body)).pages)
                    except ImportError:pass
                elif fmt in ('xlsx','docx'):
                    with zipfile.ZipFile(io.BytesIO(body)) as z:self.assertIsNone(z.testzip())
                    if fmt=='xlsx':
                        try:
                            from openpyxl import load_workbook
                            self.assertTrue(load_workbook(io.BytesIO(body)).active.max_row>=3)
                        except ImportError:pass
                    else:
                        try:
                            from docx import Document
                            self.assertTrue(Document(io.BytesIO(body)).tables)
                        except ImportError:pass
                else:self.assertTrue(body.startswith(b'\xef\xbb\xbf'))
        # Simulation of cloud auth using SQLite fixture, not a PostgreSQL test.
        with patch.object(app,'cloud_mode',return_value=True),patch.dict(os.environ,{'CNB_ADMIN_USER':'admin','CNB_ADMIN_PASSWORD':'long-test-password'}):
            self.assertEqual(self.req('/admin')[0],401)
            self.assertEqual(self.req('/api/campeonatos')[0],401)
            self.assertEqual(self.req(f'/api/exportar?cid={cid}&tipo=equipes')[0],401)
            self.assertEqual(self.req('/api/campeonato/salvar',{'id':cid,'dados':{'privado':True}})[0],401)
            self.assertEqual(self.req(f'/publico?cid={cid}')[0],200)
            self.assertEqual(self.req('/admin',auth=True)[0],200)
        self.post('/api/campeonato/salvar',{'id':cid,'dados':{'privado':True}})
        self.assertEqual(self.req(f'/publico?cid={cid}')[0],404)
        self.assertEqual(self.req(f'/publico?cid=oops')[0],400)
    def test_cloud_fail_closed(self):
        with patch.object(app,'cloud_mode',return_value=True),patch.object(app,'is_postgres',return_value=False):
            with self.assertRaises(RuntimeError):app.validate_cloud_config()

if __name__=='__main__':unittest.main()
