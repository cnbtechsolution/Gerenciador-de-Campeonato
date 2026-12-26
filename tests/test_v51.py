import base64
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

class Central(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        root=Path(cls.tmp.name)
        cls.patcher=patch.multiple(app,DATA_DIR=root,DB=root/'test.db',UPLOADS=root/'uploads',BACKUPS=root/'backups')
        cls.patcher.start();app.UPLOADS.mkdir();app.init_db()
        cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.patcher.stop();cls.tmp.cleanup()
    def req(self,path,data=None,auth=None):
        hdr={}
        if data is not None:hdr['Content-Type']='application/json'
        if auth:hdr['Authorization']='Basic '+base64.b64encode(auth.encode()).decode()
        req=urllib.request.Request(self.url+path,None if data is None else json.dumps(data).encode(),hdr)
        try:
            with urllib.request.urlopen(req,timeout=10) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    def post(self,p,d,auth=None,expected=200):
        status,body=self.req(p,d,auth);self.assertEqual(status,expected,body)
        return json.loads(body)
    def test_complete_flow(self):
        cid=self.post('/api/campeonato/criar',{'titulo':'Copa CNB — teste','modalidade':'futsal','privado':False,'categoria':'Adulto','inicio':'2026-12-01','termino':'2026-12-31'})['id']
        def op(action,**kwargs):return self.post('/api/central/acao',{'cid':cid,'acao':action,**kwargs})
        def rec(mod,nome,extra):return self.post('/api/registro/salvar',{'cid':cid,'mod':mod,'nome':nome,'extra':extra})['id']
        def rows(mod):return json.loads(self.req(f'/api/registros?cid={cid}&mod={mod}')[1])
        child=op('categoria',categoria='Feminino')['id'];self.assertNotEqual(child,cid)
        self.assertEqual(self.req(f'/publico?cid={child}')[0],404)
        op('inscricao_config',aberta='1',equipes='1',atletas='1',aviso='Cadastro interno')
        cfg=next(x for x in json.loads(self.req('/api/campeonatos')[1]) if x['id']==cid);secret=cfg['inscricoes_cnb']['token']
        self.assertEqual(self.req(f'/inscricao?cid={cid}&token=errado')[0],404)
        self.assertEqual(self.req(f'/inscricao?cid={cid}&token={secret}')[0],200)
        def public(a,**kw):return self.post('/api/publico/acao',{'cid':cid,'acao':a,**kw})
        public('inscricao',token=secret,tipo='equipe',nome='Azul',responsavel='Pessoa Teste',contato='SEGREDO123',consentimento='1')
        with app.conn() as c:
            req=app.cnb_ops.read(c,cid,'inscricao')[0]
        op('inscricao_decidir',id=req['id'],decisao='Aprovar')
        self.assertEqual(len(rows('equipes')),1)
        aidteam=rows('equipes')[0]['id']
        public('inscricao',token=secret,tipo='atleta',nome='Atleta Azul',responsavel='Responsável Teste',contato='SEGREDO456',consentimento='1',equipe_id=str(aidteam),camisa='10',posicao='Ala')
        with app.conn() as c:req=app.cnb_ops.read(c,cid,'inscricao')[-1]
        op('inscricao_decidir',id=req['id'],decisao='Aprovar')
        athlete=rows('jogadores')[0];aid=athlete['id']
        rec('equipes','Vermelho',{'grupo':'A'});rec('equipes','Branco',{'grupo':'A'});rec('equipes','Verde',{'grupo':'A'})
        ra=rec('arbitragem','Árbitro Teste',{'funcao':'Árbitro'})
        g1=rec('partidas','Azul',{'adversario':'Vermelho','status':'Encerrado','gols1':2,'gols2':1,'data':'2026-12-20','fase':'Semifinal'})
        g2=rec('partidas','Branco',{'adversario':'Verde','status':'Encerrado','gols1':1,'gols2':1,'data':'2026-12-20','fase':'Semifinal'})
        op('escala',partida=g1,arbitro1=str(ra))
        op('chave',titulo='Final',fase='Final',a='j:'+str(g1),b='j:'+str(g2))
        with app.conn() as c:br=app.cnb_ops.read(c,cid,'chave')[0]
        self.post('/api/central/acao',{'cid':cid,'acao':'chave_avancar','id':br['id']},expected=400)
        op('desempate',partida=g2,vencedor='Verde',criterio='Pênaltis 4 x 3')
        op('chave_avancar',id=br['id']);self.assertEqual(len(rows('partidas')),3)
        op('chave_avancar',id=br['id']);self.assertEqual(len(rows('partidas')),3)
        final=next(x for x in rows('partidas') if json.loads(x['extra']).get('fase')=='Final')
        fx=json.loads(final['extra']);self.assertEqual((final['nome'],fx['adversario']),('Azul','Verde'));self.assertFalse(fx['data']);self.assertFalse(fx['hora']);self.assertFalse(fx['mando_definido'])
        # Add a real editor-state fixture to test the derived disciplinary calculation.
        ev={'eventos':[{'tipo':'amarelo','jogador_id':aid,'jogador':'Atleta Azul','equipe':'Azul','minuto':3}], 'jogadores':{}}
        with app.conn() as c:c.execute('INSERT INTO partida_editor_v38(campeonato_id,partida_id,dados) VALUES (?,?,?)',(cid,g1,json.dumps(ev)))
        op('disciplina_config',amarelos='1',vermelhos='1',jogos='1')
        with app.conn() as c:pun=app.cnb_ops.disciplinary(c,cid)[0]
        op('disciplina_aplicar',chave=pun['key']);susp=rows('suspensoes')[0];self.assertEqual(json.loads(susp['extra'])['status'],'Ativa')
        self.post('/api/central/acao',{'cid':cid,'acao':'disciplina_aplicar','chave':pun['key']},expected=400)
        fx.update(status='Encerrado',gols1=1,gols2=0,data='2026-12-25')
        self.post('/api/registro/salvar',{'cid':cid,'mod':'partidas','id':final['id'],'nome':final['nome'],'extra':fx})
        op('disciplina_baixa',id=susp['id'],partida=final['id']);self.assertEqual(json.loads(rows('suspensoes')[0]['extra'])['status'],'Cumprida')
        op('sumula_dados',partida=g1,inicio_real='20:00',final_real='20:40',observacoes='Ocorrência registrada',faltas_a='3',faltas_b='2',entrada_a_1='19:55',atraso_inicio_1='2 min')
        op('conteudo',tipo='Notícia',titulo='Notícia <script>',texto='Texto de teste',publicado='1')
        from PIL import Image
        photo=io.BytesIO();Image.new('RGB',(40,40),'#123456').save(photo,format='PNG')
        raw=photo.getvalue()
        image_url='/uploads/'+'a'*32+'.png';(app.UPLOADS/('a'*32+'.png')).write_bytes(raw)
        team=next(r for r in rows('equipes') if r['nome']=='Azul');te=json.loads(team['extra']);te.update(escudo=image_url,cor_primaria='#19633F',cor_secundaria='#F8CB38')
        self.post('/api/registro/salvar',{'cid':cid,'mod':'equipes','id':team['id'],'nome':team['nome'],'extra':te})
        athlete=rows('jogadores')[0];ae=json.loads(athlete['extra']);ae.update(foto=image_url,nascimento='2000-04-09')
        self.post('/api/registro/salvar',{'cid':cid,'mod':'jogadores','id':athlete['id'],'nome':athlete['nome'],'extra':ae})
        op('conteudo',tipo='Foto',titulo='Foto teste',publicado='1',arquivo='data:image/png;base64,'+base64.b64encode(raw).decode())
        with app.conn() as c:media=app.cnb_ops.read(c,cid,'conteudo')[-1]
        self.assertEqual(self.req(f'/publico/material?cid={cid}&id={media["id"]}')[1],raw)
        op('conteudo_publicar',id=media['id'],publicado='0')
        self.assertEqual(self.req(f'/publico/material?cid={cid}&id={media["id"]}')[0],404)
        # An opt-in slot creates only a declared match and no scheduling fields.
        op('chave',titulo='Confronto automático',fase='Superfinal',a='e:Azul',b='e:Branco',automatico='1')
        self.assertEqual(len(rows('partidas')),4)

        op('comunidade',comentarios='1',enquetes='1',seguidores='1')
        op('enquete',titulo='Quem vence?',opcoes='Azul\nVerde')
        with app.conn() as c:poll=app.cnb_ops.read(c,cid,'enquete')[0]
        visitor='a'*48
        public('voto',id=poll['id'],opcao='0',visitante=visitor)
        self.post('/api/publico/acao',{'cid':cid,'acao':'voto','id':poll['id'],'opcao':'1','visitante':visitor},expected=400)
        public('seguir',seguir='1',visitante=visitor)
        public('comentario',nome='Torcedor',texto='Comentário de teste',visitante=visitor)
        body=self.req('/publico?cid='+str(cid))[1]
        self.assertNotIn(b'Coment\xc3\xa1rio de teste',body);self.assertNotIn(b'SEGREDO',body);self.assertIn(b'&lt;script&gt;',body)
        with app.conn() as c:comment=app.cnb_ops.read(c,cid,'comentario')[0]
        op('comentario_decidir',id=comment['id'],decisao='Publicado')
        self.assertIn('Comentário de teste'.encode(),self.req('/publico?cid='+str(cid))[1])
        for tab in ('inicio','inscricoes','chaves','disciplina','arbitragem','documentos','publicacao','integracao'):
            self.assertEqual(self.req(f'/central?cid={cid}&aba={tab}')[0],200,tab)
        for kind,ident in [('sumula',g1),('carteirinhas',aid),('carteirinhas',0)]:
            status,html=self.req(f'/documentos?cid={cid}&tipo={kind}&id={ident}');self.assertEqual(status,200)
            self.assertIn(b'19633F',html)
            if kind=='carteirinhas':
                self.assertIn(b'team-escudo',html);self.assertIn(b'09/04/2000',html)
                self.assertNotIn(b'ID CNB',html)
            status,blob=self.req(f'/api/central/documento?cid={cid}&tipo={kind}&id={ident}');self.assertEqual(status,200,blob[:300])
            from pypdf import PdfReader
            pages=PdfReader(io.BytesIO(blob)).pages;self.assertGreater(len(pages),0)
            self.assertIn('Atleta Azul',''.join(p.extract_text() for p in pages))
            if os.getenv('CNB_TEST_OUTPUT'):
                Path(os.getenv('CNB_TEST_OUTPUT'),kind+'.pdf').write_bytes(blob)
            from docx import Document
            from openpyxl import load_workbook
            base=f'/api/central/documento?cid={cid}&tipo={kind}&id={ident}'
            for fmt in ('docx','xlsx','csv'):
                code,raw=self.req(base+'&formato='+fmt);self.assertEqual(code,200,raw[:300])
                if fmt=='docx':
                    doc=Document(io.BytesIO(raw))
                    def text_of(container):
                        return ' '.join(p.text for p in container.paragraphs)+' '+ ' '.join(text_of(cell) for t in container.tables for row in t.rows for cell in row.cells)
                    content=text_of(doc)
                elif fmt=='xlsx':
                    wb=load_workbook(io.BytesIO(raw))
                    content=' '.join(str(cell.value or '') for ws in wb for row in ws for cell in row)
                    self.assertTrue(all(cell.data_type!='f' for ws in wb for row in ws for cell in row))
                else:content=raw.decode('utf-8-sig')
                self.assertIn('Atleta Azul',content)
                self.assertNotIn('SEGREDO',content)
                self.assertNotIn('ID CNB',content)
                self.assertNotIn('A TV que tem a sua cara!',content)
                if fmt=='docx' and kind=='carteirinhas':self.assertGreaterEqual(len(doc.inline_shapes),2)
                if kind=='carteirinhas':self.assertIn('09/04/2000',content)
                if kind=='sumula':
                    for value in ('Azul','Vermelho','Ocorrência registrada','20:00','20:40','Árbitro Teste','19:55','2 min'):
                        self.assertIn(value,content)
            self.assertEqual(self.req(base+'&formato=exe')[0],400)

        status,png=self.req(f'/api/central/arte?cid={cid}&id={g1}');self.assertEqual(status,200)
        from PIL import Image
        self.assertEqual(Image.open(io.BytesIO(png)).size,(1080,1080))
        if os.getenv('CNB_TEST_OUTPUT'):Path(os.getenv('CNB_TEST_OUTPUT'),'arte.png').write_bytes(png)
        code,blob=self.req(f'/api/central/snapshot?cid={cid}');self.assertEqual(code,200);data=json.loads(blob);self.assertEqual(data['schema'],'cnbtv.campeonatos.v1');self.assertNotIn(b'SEGREDO',blob)
        code,b=self.req('/api/central/backup');self.assertEqual(code,200)
        with zipfile.ZipFile(io.BytesIO(b)) as z:self.assertIn('cnb_campeonatos.db',z.namelist())
        # Individual accounts: read-only cannot mutate, editor cannot manage staff.
        op('staff_salvar',usuario='consulta_teste',senha='senha-consulta-12345',papel='consulta')
        op('staff_salvar',usuario='editor_teste',senha='senha-editor-123456',papel='editor')
        with patch.object(app,'cloud_mode',return_value=True),patch.dict(os.environ,{'CNB_ADMIN_USER':'admin','CNB_ADMIN_PASSWORD':'owner-teste-12345'}):
            self.assertEqual(self.req('/central?cid='+str(cid))[0],401)
            self.assertEqual(self.req('/central?cid='+str(cid),auth='consulta_teste:senha-consulta-12345')[0],200)
            self.assertEqual(self.req('/api/central/acao',{'cid':cid,'acao':'categoria','categoria':'x'},'consulta_teste:senha-consulta-12345')[0],403)
            self.assertEqual(self.req('/api/central/acao',{'cid':cid,'acao':'staff_desativar','usuario':'consulta_teste'},'editor_teste:senha-editor-123456')[0],403)
            self.assertEqual(self.req('/api/central/backup',auth='editor_teste:senha-editor-123456')[0],403)
            self.assertEqual(self.req('/publico?cid='+str(cid))[0],200)
        # Verify link revocation.
        op('inscricao_config',aberta='1',equipes='1',atletas='1',renovar='1')
        self.assertEqual(self.req(f'/inscricao?cid={cid}&token={secret}')[0],404)

if __name__=='__main__':unittest.main()
