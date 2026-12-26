"""Regression coverage for the V5.4 match desk."""
import io
import json
import unittest
import test_v51

class MatchDesk(unittest.TestCase):
    setUpClass=classmethod(test_v51.Central.setUpClass.__func__)
    tearDownClass=classmethod(test_v51.Central.tearDownClass.__func__)
    req=test_v51.Central.req
    post=test_v51.Central.post

    def seed(self):
        self.cid=self.post('/api/campeonato/criar',{'titulo':'Copa Teste Mesa','modalidade':'futsal','privado':False})['id']
        def rec(mod,nome,extra):
            return self.post('/api/registro/salvar',{'cid':self.cid,'mod':mod,'nome':nome,'extra':extra})['id']
        self.players={}
        for team in ('Azul','Vermelho'):
            rec('equipes',team,{'grupo':'A'})
            self.players[team]=[rec('jogadores',f'{team} Atleta {i:02}',{'equipe':team,'camisa':str(i)}) for i in range(1,13)]
        self.pid=rec('partidas','Azul',{'adversario':'Vermelho','status':'Agendado','gols1':0,'gols2':0,'fase':'1ª Fase'})
    def game(self):
        return json.loads(self.req(f'/api/partida/editor?cid={self.cid}&id={self.pid}')[1])
    def act(self,action,expected=200,**kw):
        return self.post('/api/partida/editor/acao',{'cid':self.cid,'id':self.pid,'acao':action,**kw},expected=expected)
    def player(self,ident):
        return next(p for roster in self.game()['elencos'].values() for p in roster if p['id']==ident)
    def test_desk(self):
        self.seed()
        a,b,c,*_=self.players['Azul']
        reserve=self.players['Azul'][-1]
        r=self.players['Vermelho'][0]
        self.assertEqual([len(x) for x in self.game()['elencos'].values()],[12,12])
        self.assertTrue(self.player(reserve)['relacionado'])
        self.act('relacionar',jogador_id=reserve,valor=False)
        self.assertFalse(self.player(reserve)['relacionado'])
        for action,kwargs in [('gol',{}),('falta',{}),('cartao',{'cor':'amarelo'}),('situacao',{'valor':'Titular'})]:
            self.act(action,expected=400,jogador_id=reserve,**kwargs)
        self.act('relacionar',jogador_id=reserve,valor=True)
        self.act('situacao',jogador_id=a,valor='Titular')
        self.act('relogio',operacao='ajustar',segundos=180)
        self.act('relogio',operacao='alternar')
        self.assertTrue(self.game()['relogio']['rodando'])
        self.act('relogio',operacao='alternar')
        self.act('gol',jogador_id=a)
        self.act('cartao',jogador_id=a,cor='amarelo')
        self.act('falta',jogador_id=a)
        p=self.player(a);self.assertEqual((p['gols'],p['amarelos'],p['faltas']),(1,1,1))
        self.assertEqual(self.game()['eventos'][0]['minuto'],3)
        self.act('gol',jogador_id=r,contra=True)
        self.assertEqual(self.game()['partida']['placar_a'],2)
        self.act('apagar_evento',evento_id=self.game()['eventos'][-1]['id'])
        self.assertEqual(self.game()['partida']['placar_a'],1)
        self.act('relacionar_todos',expected=400,equipe='Azul',valor=False)
        self.assertTrue(all(p['relacionado'] for p in self.game()['elencos']['Azul']))
        self.act('substituicao',sai=a,entra=b)
        self.assertTrue(self.player(a)['saiu']);self.assertTrue(self.player(b)['entrou'])
        self.act('relacionar',expected=400,jogador_id=b,valor=False)
        self.act('relacionar',jogador_id=reserve,valor=False)
        self.act('status',valor='Encerrado')
        self.act('gol',expected=400,jogador_id=c)
        self.act('relacionar',expected=400,jogador_id=reserve,valor=True)
        self.assertFalse(self.game()['relogio']['rodando'])
        status,raw=self.req(f'/api/central/documento?cid={self.cid}&tipo=sumula&id={self.pid}')
        self.assertEqual(status,200)
        from pypdf import PdfReader
        content=' '.join(p.extract_text() for p in PdfReader(io.BytesIO(raw)).pages)
        self.assertIn('Azul Atleta 01',content);self.assertNotIn('Azul Atleta 12',content)
        self.assertIn('Falta',content)
        self.act('status',valor='Em andamento')
        self.act('relacionar',jogador_id=reserve,valor=True)
        self.assertTrue(self.player(reserve)['relacionado'])

if __name__=='__main__':unittest.main()
