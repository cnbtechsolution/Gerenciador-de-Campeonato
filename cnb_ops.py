"""CNBTV V5.1 — funções complementares, IDs e dados compatíveis com V4.2."""
import base64
import hashlib
import hmac
import io
import json
import re
import secrets
import time
from datetime import date
from urllib.parse import urlencode, urlsplit
from v5 import esc, records, championship, table, layout
from sport_rules import normalized, validate_result
from ranking_jogadores import ranking_jogadores
from resultado_editor import editor_get

LEVELS = ('editor','consulta')
PUBLIC_LIMITS = {'inscricao':300,'comentario':500}
def js(d):
    return json.dumps(d, ensure_ascii=False, separators=(',',':'))
def read(c,cid,mod):
    return records(c,cid,'ops_'+mod)
def one(c,cid,mod,rid):
    row=c.execute('SELECT * FROM registros WHERE campeonato_id=? AND modulo=? AND id=?',(cid,mod,rid)).fetchone()
    if not row:raise ValueError('Registro não encontrado nesta competição')
    return {**dict(row),'extra':json.loads(row['extra'] or '{}')}
def add(c,cid,mod,name,extra,details=''):
    return c.execute('INSERT INTO registros(campeonato_id,modulo,nome,detalhes,extra) VALUES (?,?,?,?,?)',(cid,mod,name,details,js(extra))).lastrowid
def setrec(c,r,extra,name=None,details=None):
    c.execute('UPDATE registros SET nome=?,detalhes=?,extra=? WHERE id=? AND campeonato_id=? AND modulo=?',(r['nome'] if name is None else name,r['detalhes'] if details is None else details,js(extra),r['id'],r['campeonato_id'],r['modulo']))
def cfgsave(c,cid,cfg):
    c.execute('UPDATE campeonatos SET dados=? WHERE id=?',(js(cfg),cid))
def txt(d,k,n=140,required=False):
    v=d.get(k,'')
    if not isinstance(v,str):raise ValueError('Campo inválido: '+k)
    v=v.strip()
    if len(v)>n or (required and not v):raise ValueError('Preencha '+k+' corretamente')
    return v
def integer(d,k,default=0,low=0,high=10**12):
    v=d.get(k,default)
    if isinstance(v,bool):raise ValueError('Número inválido')
    v=int(v or default)
    if not low<=v<=high:raise ValueError('Número fora dos limites: '+k)
    return v
def current_date():
    return date.today().isoformat()
def token():
    return secrets.token_urlsafe(24)
def url_ok(v):
    if not v:return ''
    p=urlsplit(v)
    if p.scheme not in ('https','http') or not p.netloc or p.username or p.password or any(ord(x)<32 for x in v):
        raise ValueError('Informe um endereço HTTP(S) público válido')
    return v
def init(c,postgres=False):
    c.execute('CREATE TABLE IF NOT EXISTS cnb_staff (usuario TEXT PRIMARY KEY, salt TEXT NOT NULL, senha_hash TEXT NOT NULL, papel TEXT NOT NULL, ativo INTEGER NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS cnb_interacoes (campeonato_id BIGINT NOT NULL, tipo TEXT NOT NULL, alvo BIGINT NOT NULL, visitante TEXT NOT NULL, valor TEXT NOT NULL, PRIMARY KEY(campeonato_id,tipo,alvo,visitante))')
    if postgres:
        for name in ('cnb_staff','cnb_interacoes'):c.execute('ALTER TABLE '+name+' ENABLE ROW LEVEL SECURITY')
def role(c,user,password):
    r=c.execute('SELECT salt,senha_hash,papel,ativo FROM cnb_staff WHERE usuario=?',(user,)).fetchone()
    if not r or not r['ativo'] or r['papel'] not in LEVELS:return None
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(r['salt']),600000).hex()
    return r['papel'] if hmac.compare_digest(digest,r['senha_hash']) else None
def staff(c,d,owner_user):
    a=d.get('acao');user=txt(d,'usuario',50,True)
    if not re.fullmatch(r'[A-Za-z0-9_.-]{3,50}',user) or user.casefold()==owner_user.casefold():raise ValueError('Usuário inválido ou reservado')
    if a=='staff_desativar':
        c.execute('UPDATE cnb_staff SET ativo=0 WHERE usuario=?',(user,));return
    password=txt(d,'senha',160,True);level=txt(d,'papel',20,True)
    if len(password)<12 or level not in LEVELS:raise ValueError('Use senha com pelo menos 12 caracteres e perfil válido')
    salt=secrets.token_hex(16);digest=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
    c.execute('INSERT INTO cnb_staff(usuario,salt,senha_hash,papel,ativo) VALUES (?,?,?,?,1) ON CONFLICT(usuario) DO UPDATE SET salt=excluded.salt,senha_hash=excluded.senha_hash,papel=excluded.papel,ativo=1',(user,salt,digest,level))

def game_winner(c,cid,game_id):
    g=one(c,cid,'partidas',int(game_id));x=g['extra']
    if x.get('status')!='Encerrado':return None
    a,b=x.get('gols1',0),x.get('gols2',0)
    if a>b:return g['nome']
    if b>a:return x['adversario']
    w=x.get('vencedor_desempate')
    return w if w in (g['nome'],x['adversario']) else None
def bracket_resolve(c,cid,r,depth=0):
    if depth>40:return None
    x=r['extra'];teams={t['nome'] for t in records(c,cid,'equipes')}
    result=[]
    for key in ('a','b'):
        if x.get(key+'_origem'):
            # Don't advance from a generated game whose predecessor is stale.
            gid=int(x[key+'_origem'])
            preds=[z for z in read(c,cid,'chave') if z['extra'].get('partida_id')==gid]
            if preds:
                pred=preds[0]
                # Every source must already exist when a slot is created. A later game cannot be
                # inserted as the source of an earlier slot: no cycles are possible.
                if pred['id']>=r['id']:return None
                prior=bracket_resolve(c,cid,pred,depth+1)
                pg=one(c,cid,'partidas',gid)
                if not prior or prior!=[pg['nome'],pg['extra'].get('adversario')]:return None
            try:result.append(game_winner(c,cid,gid))
            except ValueError:return None
        else:result.append(x.get(key))
    return result if all(t in teams for t in result) and len(set(result))==2 else None

def advance_ready(c,cid):
    """Create only opted-in, manually defined slots. Never repair played matches silently."""
    cfg=championship(c,cid)
    if not cfg:return
    rule=normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte'))
    if rule['metodo']=='marca':return
    for r in read(c,cid,'chave'):
        x=r['extra']
        if not x.get('automatico') or x.get('partida_id'):continue
        pair=bracket_resolve(c,cid,r)
        if not pair:continue
        gx={'adversario':pair[1],'fase':x['fase'],'status':'Agendado','gols1':0,'gols2':0,'data':'','hora':'','local':'','mando_definido':False,'chave_cnb':r['id']}
        gx.update(validate_result(rule,gx))
        x['partida_id']=add(c,cid,'partidas',pair[0],gx);setrec(c,r,x)

def disciplinary(c,cid):
    """Ocorrências derivadas em ordem cronológica. Sem inventar regras ou baixa automática."""
    cfg=championship(c,cid);p=cfg.get('disciplina_cnb') or {}
    ya=int(p.get('amarelos',0));red=int(p.get('vermelhos',0))
    if not ya and not red:return []
    athletes={a['id']:a for a in records(c,cid,'jogadores')}
    states={};out=[]
    games=records(c,cid,'partidas')
    # No assumed chronology for matches without date/time: flag for organizer instead.
    for game in sorted(games,key=lambda g:(g['extra'].get('data') or '9999',g['extra'].get('hora') or '99',g['id'])):
        gx=game['extra']
        if gx.get('status')!='Encerrado':continue
        row=c.execute('SELECT dados FROM partida_editor_v38 WHERE campeonato_id=? AND partida_id=?',(cid,game['id'])).fetchone()
        if not row:continue
        ev=json.loads(row['dados']).get('eventos',[]);seen={}
        for e in ev:
            aid=e.get('jogador_id');kind=e.get('tipo')
            if aid not in athletes or kind not in ('amarelo','vermelho'):continue
            seen.setdefault(aid,[]).append(e)
        for aid,events in seen.items():
            phase=gx.get('fase','1ª Fase') if p.get('zerar_fase') else '*'
            counters=states.setdefault((aid,phase),{'amarelo':0,'vermelho':0})
            yr=sum(e['tipo']=='amarelo' and not e.get('segundo_amarelo') for e in events)
            rr=sum(e['tipo']=='vermelho' or bool(e.get('segundo_amarelo')) for e in events)
            for kind,n,limit in [('amarelo',yr,ya),('vermelho',rr,red)]:
                if not limit:continue
                counters[kind]+=n
                index=0
                while counters[kind]>=limit:
                    counters[kind]-=limit;index+=1
                    key=f'{aid}:{game["id"]}:{kind}:{index}'
                    out.append({'key':key,'jogador_id':aid,'nome':athletes[aid]['nome'],'equipe':athletes[aid]['extra'].get('equipe',''),'partida':game['id'],'motivo':f'{limit} {kind}(s)','data':gx.get('data',''),'jogos':int(p.get('jogos',1))})
    return out

def sync_discipline(c,cid):
    cfg=championship(c,cid)
    if not cfg or not (cfg.get('disciplina_cnb') or {}).get('automatico'):return
    susp=records(c,cid,'suspensoes')
    existing={r['extra'].get('origem') for r in susp}
    candidates=disciplinary(c,cid)
    active={r['key'] for r in candidates}
    for r in susp:
        x=r['extra']
        if x.get('origem') and x.get('auto_cnb') and x.get('status')=='Ativa':
            flag=x['origem'] not in active
            if flag!=bool(x.get('revisar')):
                x['revisar']=flag;setrec(c,r,x)
    for item in candidates:
        if item['key'] not in existing and item['data']:
            add(c,cid,'suspensoes',item['nome'],{'jogador_id':item['jogador_id'],'motivo':item['motivo'],'status':'Ativa','origem':item['key'],'inicio':item['data'],'fim':'','jogos':item['jogos'],'cumpridos':[],'auto_cnb':True})

def action(c,d,who='owner',owner_user='admin',store_file=None):
    a=txt(d,'acao',50,True)
    if a.startswith('staff_'):
        if who!='owner':raise PermissionError('Somente administrador principal')
        staff(c,d,owner_user);return {'ok':True}
    cid=integer(d,'cid',low=1);cfg=championship(c,cid)
    if not cfg:raise ValueError('Campeonato inexistente')
    if a=='categoria':
        name=txt(d,'categoria',100,True)
        if cfg.get('categoria_pai'):raise ValueError('Abra a competição principal para criar outra categoria')
        for r in c.execute('SELECT dados FROM campeonatos'):
            child=json.loads(r['dados'])
            if child.get('categoria_pai')==cid and child.get('categoria','').casefold()==name.casefold():raise ValueError('Categoria já cadastrada')
        child={**cfg,'categoria':name,'categoria_pai':cid,'privado':True,'status':'Em preparação','inscricoes_cnb':{},'comunidade_cnb':{},'disciplina_cnb':{}}
        return {'ok':True,'id':c.execute('INSERT INTO campeonatos(dados) VALUES (?)',(js(child),)).lastrowid}
    if a=='inscricao_config':
        old=cfg.get('inscricoes_cnb') or {}
        cfg['inscricoes_cnb']={'aberta':d.get('aberta')=='1','token':token() if d.get('renovar')=='1' or not old.get('token') else old['token'],'equipes':d.get('equipes')=='1','atletas':d.get('atletas')=='1','prazo':txt(d,'prazo',10),'aviso':txt(d,'aviso',1000)}
        if cfg['inscricoes_cnb']['prazo']:date.fromisoformat(cfg['inscricoes_cnb']['prazo'])
        cfgsave(c,cid,cfg)
    elif a=='inscricao_decidir':
        r=one(c,cid,'ops_inscricao',integer(d,'id',low=1));x=r['extra']
        if x.get('status')!='Pendente':raise ValueError('Solicitação já decidida')
        decision=txt(d,'decisao',15,True)
        if decision=='Aprovar':
            if x['tipo']=='equipe':
                if any(t['nome'].casefold()==r['nome'].casefold() for t in records(c,cid,'equipes')):raise ValueError('Equipe já cadastrada; revise a inscrição')
                rid=add(c,cid,'equipes',r['nome'],{'tecnico':x['responsavel'],'contato':x.get('contato',''),'grupo':'Sem grupo'})
            else:
                team=one(c,cid,'equipes',int(x['equipe_id']))
                if any(t['nome'].casefold()==r['nome'].casefold() and t['extra'].get('equipe')==team['nome'] for t in records(c,cid,'jogadores')):raise ValueError('Atleta homônimo já cadastrado; revise manualmente')
                rid=add(c,cid,'jogadores',r['nome'],{'equipe':team['nome'],'camisa':x.get('camisa',''),'posicao':x.get('posicao',''),'contato':x.get('contato','')})
            x.update(status='Aprovada',registro_id=rid)
        elif decision=='Rejeitar':x['status']='Rejeitada'
        else:raise ValueError('Decisão inválida')
        x['decidida_em']=current_date();setrec(c,r,x)
    elif a=='comunidade':
        cfg['comunidade_cnb']={k:d.get(k)=='1' for k in ('comentarios','enquetes','seguidores')}
        cfgsave(c,cid,cfg)
    elif a=='conteudo':
        kind=txt(d,'tipo',20,True)
        if kind not in ('Notícia','Foto','Vídeo','Documento','Patrocinador'):raise ValueError('Tipo inválido')
        name=txt(d,'titulo',140,True);link=url_ok(txt(d,'link',1000));detail=txt(d,'texto',4000)
        rid=integer(d,'id')
        previous=one(c,cid,'ops_conteudo',rid) if rid else None
        asset=(previous or {}).get('extra',{}).get('arquivo','')
        if d.get('remover_arquivo')=='1':asset=''
        if d.get('arquivo'):
            if not store_file:raise ValueError('Armazenamento indisponível')
            asset=store_file(d['arquivo'],kind)
        if kind in ('Foto','Vídeo','Documento') and not (link or asset):raise ValueError('Informe o link ou envie um arquivo compatível')
        if kind=='Vídeo' and not link:raise ValueError('Informe um link público do vídeo')
        ex={'tipo':kind,'url':link,'arquivo':asset,'publicado':d.get('publicado')=='1','data':current_date()}
        if rid:setrec(c,previous,ex,name,detail)
        else:add(c,cid,'ops_conteudo',name,ex,detail)
    elif a=='conteudo_publicar':
        r=one(c,cid,'ops_conteudo',integer(d,'id',low=1));x=r['extra'];x['publicado']=d.get('publicado')=='1';setrec(c,r,x)
    elif a=='comentario_decidir':
        r=one(c,cid,'ops_comentario',integer(d,'id',low=1));x=r['extra']
        decision=txt(d,'decisao',20,True)
        if decision not in ('Publicado','Oculto'):raise ValueError('Decisão inválida')
        x['status']=decision;setrec(c,r,x)
    elif a=='enquete':
        q=txt(d,'titulo',180,True)
        opts=[x.strip() for x in txt(d,'opcoes',600,True).splitlines() if x.strip()]
        if not 2<=len(opts)<=8 or len(set(opts))!=len(opts) or any(len(x)>80 for x in opts):raise ValueError('Informe de 2 a 8 opções distintas, uma por linha')
        add(c,cid,'ops_enquete',q,{'opcoes':opts,'aberta':True})
    elif a=='enquete_fechar':
        r=one(c,cid,'ops_enquete',integer(d,'id',low=1));x=r['extra'];x['aberta']=False;setrec(c,r,x)
    elif a=='sumula_dados':
        game=one(c,cid,'partidas',integer(d,'partida',low=1));x=game['extra']
        values={k:txt(d,k,500 if k=='observacoes' else 100) for k in ('inicio_real','intervalo','reinicio','final_real','extra_penaltis','faltas_a','faltas_b','observacoes')}
        from cnb_office import CHRONO_FIELDS
        values.update({k:txt(d,k,100) for k,_,_ in CHRONO_FIELDS})
        for key in ('inicio_real','reinicio','final_real',*(k for k,_,fmt in CHRONO_FIELDS if fmt=='time')):
            if values[key] and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',values[key]):raise ValueError('Horário inválido')
        x['sumula_cnb']=values;setrec(c,game,x)
    elif a=='escala':
        game=one(c,cid,'partidas',integer(d,'partida',low=1))
        x=game['extra'];refs={str(r['id']):r['nome'] for r in records(c,cid,'arbitragem')}
        assigned={}
        for k in ('arbitro1','arbitro2','anotador','cronometrista','delegado'):
            v=txt(d,k,80)
            if v and v not in refs:raise ValueError('Escolha alguém cadastrado na arbitragem')
            if v:assigned[k]=refs[v]
        if len(set(assigned.values()))!=len(assigned):raise ValueError('Não atribua duas funções à mesma pessoa')
        x.update(arbitragem_cnb=assigned,arbitro=assigned.get('arbitro1',''));setrec(c,game,x)
    elif a=='chave':
        name=txt(d,'titulo',100,True);phase=txt(d,'fase',80,True);teams={r['nome'] for r in records(c,cid,'equipes')};x={'fase':phase,'partida_id':0,'automatico':d.get('automatico')=='1'}
        if len(read(c,cid,'chave'))>=128:raise ValueError('Limite de confrontos atingido')
        for key in ('a','b'):
            selection=txt(d,key,200,True)
            if selection.startswith('j:'):
                gid=int(selection[2:]);one(c,cid,'partidas',gid);x[key+'_origem']=gid
            elif selection.startswith('e:') and selection[2:] in teams:x[key]=selection[2:]
            else:raise ValueError('Origem inválida')
        if d['a']==d['b']:raise ValueError('Escolha origens diferentes')
        add(c,cid,'ops_chave',name,x)
        advance_ready(c,cid)
    elif a=='desempate':
        game=one(c,cid,'partidas',integer(d,'partida',low=1));x=game['extra']
        if x.get('status')!='Encerrado' or x.get('gols1')!=x.get('gols2'):raise ValueError('Somente partidas encerradas e empatadas')
        winner=txt(d,'vencedor',150,True)
        reason=txt(d,'criterio',200,True)
        if winner not in (game['nome'],x.get('adversario')):raise ValueError('Vencedor inválido')
        x.update(vencedor_desempate=winner,criterio_desempate=reason);setrec(c,game,x);advance_ready(c,cid)
    elif a=='chave_avancar':
        r=one(c,cid,'ops_chave',integer(d,'id',low=1));x=r['extra'];pair=bracket_resolve(c,cid,r)
        if not pair:raise ValueError('Confronto aguardando classificados ou resultado corrigido')
        if x.get('partida_id'):
            g=one(c,cid,'partidas',x['partida_id']);gx=g['extra']
            if [g['nome'],gx.get('adversario')]==pair:return {'ok':True,'id':g['id']}
            if gx.get('status')!='Agendado' or c.execute('SELECT 1 FROM partida_editor_v38 WHERE campeonato_id=? AND partida_id=?',(cid,g['id'])).fetchone():raise ValueError('Confronto já utilizado: revise manualmente antes de alterar')
            gx['adversario']=pair[1];setrec(c,g,gx,pair[0]);return {'ok':True,'id':g['id']}
        rule=normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte'))
        if rule['metodo']=='marca':raise ValueError('Modalidade sem confrontos')
        gx={'adversario':pair[1],'fase':x['fase'],'status':'Agendado','gols1':0,'gols2':0,'data':'','hora':'','local':'','mando_definido':False,'chave_cnb':r['id']}
        gx.update(validate_result(rule,gx))
        x['partida_id']=add(c,cid,'partidas',pair[0],gx);setrec(c,r,x)
    elif a=='disciplina_config':
        cfg['disciplina_cnb']={'amarelos':integer(d,'amarelos',0,0,20),'vermelhos':integer(d,'vermelhos',0,0,10),'jogos':integer(d,'jogos',1,1,20),'zerar_fase':d.get('zerar_fase')=='1','automatico':d.get('automatico')=='1'}
        cfgsave(c,cid,cfg);sync_discipline(c,cid)
    elif a=='disciplina_aplicar':
        key=txt(d,'chave',100,True)
        item=next((x for x in disciplinary(c,cid) if x['key']==key),None)
        if not item:raise ValueError('Ocorrência não encontrada ou resultado alterado')
        if not item['data']:raise ValueError('Informe a data da partida antes de aplicar')
        if any(r['extra'].get('origem')==key for r in records(c,cid,'suspensoes')):raise ValueError('Suspensão já registrada')
        add(c,cid,'suspensoes',item['nome'],{'jogador_id':item['jogador_id'],'motivo':item['motivo'],'status':'Ativa','origem':key,'inicio':item['data'],'fim':'','jogos':item['jogos'],'cumpridos':[]})
    elif a=='disciplina_baixa':
        r=one(c,cid,'suspensoes',integer(d,'id',low=1));x=r['extra']
        if x.get('status')!='Ativa' or x.get('revisar'):raise ValueError('Suspensão não está ativa ou exige revisão')
        g=one(c,cid,'partidas',integer(d,'partida',low=1));gx=g['extra'];at=one(c,cid,'jogadores',int(x['jogador_id']))
        if gx.get('status')!='Encerrado' or at['extra'].get('equipe') not in (g['nome'],gx.get('adversario')) or not gx.get('data') or gx['data']<=x.get('inicio',''):raise ValueError('Escolha partida encerrada da equipe, posterior à punição')
        if g['id'] in x.get('cumpridos',[]):raise ValueError('Partida já contabilizada')
        state=c.execute('SELECT dados FROM partida_editor_v38 WHERE campeonato_id=? AND partida_id=?',(cid,g['id'])).fetchone()
        if state:
            st=json.loads(state['dados'])
            if any(e.get('jogador_id')==at['id'] for e in st.get('eventos',[])) or (st.get('jogadores',{}).get(str(at['id']),{}).get('situacao')=='Titular') or st.get('jogadores',{}).get(str(at['id']),{}).get('entrou'):raise ValueError('Atleta aparece na escalação ou nos eventos: revise a súmula')
        x.setdefault('cumpridos',[]).append(g['id'])
        if len(x['cumpridos'])>=int(x.get('jogos') or 1):x['status']='Cumprida'
        setrec(c,r,x)
    else:raise ValueError('Ação desconhecida')
    return {'ok':True}

def registration(c,cid,secret):
    cfg=championship(c,cid)
    info=(cfg or {}).get('inscricoes_cnb') or {}
    if not secret or not info.get('aberta') or not hmac.compare_digest(str(info.get('token','')),secret) or (info.get('prazo') and current_date()>info['prazo']):
        raise ValueError('Inscrições indisponíveis')
    return cfg,info

def public_action(c,d):
    a=txt(d,'acao',25,True);cid=integer(d,'cid',low=1)
    if a=='inscricao':
        cfg,info=registration(c,cid,txt(d,'token',100,True))
        if d.get('consentimento')!='1':raise ValueError('Confirme ciência e autorização para cadastro')
        if len(read(c,cid,'inscricao'))>=PUBLIC_LIMITS['inscricao']:raise ValueError('Limite de solicitações: contate a organização')
        kind=txt(d,'tipo',15,True);name=txt(d,'nome',140,True)
        if kind not in ('equipe','atleta') or not info['equipes' if kind=='equipe' else 'atletas']:raise ValueError('Tipo de inscrição fechado')
        ex={'tipo':kind,'responsavel':txt(d,'responsavel',120,True),'contato':txt(d,'contato',100,True),'status':'Pendente','data':current_date()}
        if kind=='atleta':
            ex['equipe_id']=integer(d,'equipe_id',low=1);one(c,cid,'equipes',ex['equipe_id'])
            ex['camisa']=txt(d,'camisa',10);ex['posicao']=txt(d,'posicao',60)
        if any(r['nome'].casefold()==name.casefold() and r['extra'].get('tipo')==kind and r['extra'].get('equipe_id')==ex.get('equipe_id') and r['extra'].get('status')!='Rejeitada' for r in read(c,cid,'inscricao')):raise ValueError('Inscrição já recebida')
        add(c,cid,'ops_inscricao',name,ex);return {'ok':True,'mensagem':'Inscrição recebida. Aguarde análise da CNB TV.'}
    cfg=championship(c,cid,True)
    if not cfg:raise ValueError('Competição indisponível')
    opt=cfg.get('comunidade_cnb') or {}
    visitor=txt(d,'visitante',64,True)
    if not re.fullmatch(r'[a-f0-9]{32,64}',visitor):raise ValueError('Visitante inválido')
    visitor=hashlib.sha256(visitor.encode()).hexdigest()
    if a=='comentario' and opt.get('comentarios'):
        if len(read(c,cid,'comentario'))>=PUBLIC_LIMITS['comentario']:raise ValueError('Limite de comentários atingido')
        if any(x['extra'].get('visitante')==visitor and x['extra'].get('status')=='Pendente' for x in read(c,cid,'comentario')):raise ValueError('Já há comentário aguardando moderação')
        add(c,cid,'ops_comentario',txt(d,'nome',50,True),{'status':'Pendente','visitante':visitor},txt(d,'texto',600,True));return {'ok':True,'mensagem':'Comentário enviado para moderação.'}
    if a=='voto' and opt.get('enquetes'):
        rid=integer(d,'id',low=1);r=one(c,cid,'ops_enquete',rid);x=r['extra']
        if not x.get('aberta'):raise ValueError('Enquete encerrada')
        choice=integer(d,'opcao',low=0,high=len(x['opcoes'])-1)
        cur=c.execute("INSERT INTO cnb_interacoes(campeonato_id,tipo,alvo,visitante,valor) VALUES (?,'voto',?,?,?) ON CONFLICT(campeonato_id,tipo,alvo,visitante) DO NOTHING",(cid,rid,visitor,str(choice)))
        if not cur.rowcount:raise ValueError('Este navegador já votou')
        return {'ok':True,'mensagem':'Voto registrado.'}
    if a=='seguir' and opt.get('seguidores'):
        if d.get('seguir')=='0':c.execute("DELETE FROM cnb_interacoes WHERE campeonato_id=? AND tipo='seguir' AND alvo=0 AND visitante=?",(cid,visitor))
        else:c.execute("INSERT INTO cnb_interacoes(campeonato_id,tipo,alvo,visitante,valor) VALUES (?,'seguir',0,?,'1') ON CONFLICT(campeonato_id,tipo,alvo,visitante) DO NOTHING",(cid,visitor))
        return {'ok':True,'mensagem':'Preferência registrada neste navegador.'}
    raise ValueError('Recurso indisponível')

# Interface HTML própria. Todas as mutações usam as mesmas validações no servidor.
def inp(name,label,value='',kind='text',required=False):
    return f'<label>{esc(label)}<input name="{esc(name)}" type="{esc(kind)}" value="{esc(value)}"'+(' required' if required else '')+'></label>'
def area(name,label,value=''):
    return f'<label>{esc(label)}<textarea name="{esc(name)}" rows="3">{esc(value)}</textarea></label>'
def select(name,label,options,value=''):
    return f'<label>{esc(label)}<select name="{esc(name)}">'+''.join(f'<option value="{esc(k)}"'+(' selected' if str(k)==str(value) else '')+'>'+esc(v)+'</option>' for k,v in options)+'</select></label>'
def check(name,label,value=False):
    return f'<label class="check"><input type="checkbox" name="{esc(name)}" value="1"'+(' checked' if value else '')+'>'+esc(label)+'</label>'
def form(cid,action,body,button='Salvar',public=False,**hidden):
    fields={'cid':cid,'acao':action,**hidden}
    return '<form class="ops-form" data-endpoint="'+('/api/publico/acao' if public else '/api/central/acao')+'">'+''.join(f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">' for k,v in fields.items())+body+'<button class="op-button" type="submit">'+esc(button)+'</button><span class="form-feedback" role="status"></span></form>'
def section(title,body):
    return '<section class="op-panel"><h2>'+esc(title)+'</h2>'+body+'</section>'
def link(url,label):
    return '<a class="op-link" href="'+esc(url)+'">'+esc(label)+'</a>'
def item(title,sub,actions=''):
    return '<div class="op-item"><div><strong>'+esc(title)+'</strong><p>'+esc(sub)+'</p></div><div>'+actions+'</div></div>'
def match_label(g):
    x=g['extra'];return f"#{g['id']} · {g['nome']} × {x.get('adversario','')} · {x.get('fase','')} · {x.get('status','')}"
def page_shell(title,body,brand=''):
    page=layout(title,body,brand)
    return page.replace('</head>','<link rel="stylesheet" href="/assets/ops.css"></head>').replace('</body>','<script src="/assets/ops.js"></script></body>')
def reg_page(c,cid,secret,visual):
    cfg,info=registration(c,cid,secret)
    body='<section class="hero"><h1>'+esc(cfg.get('titulo'))+'</h1><p>Inscrição'+(' · '+esc(cfg.get('categoria')) if cfg.get('categoria') else '')+'</p><p>'+esc(info['aviso'])+'</p></section>'
    consent=check('consentimento','Tenho autorização para fornecer os dados à organização. A inscrição será analisada antes da aprovação.')
    common=inp('nome','Nome completo / nome da equipe',required=True)+inp('responsavel','Responsável pela inscrição',required=True)+inp('contato','Contato do responsável',required=True)
    if info['equipes']:body+=section('Cadastrar equipe',form(cid,'inscricao',common+consent,'Enviar inscrição',True,tipo='equipe',token=secret))
    teams=records(c,cid,'equipes')
    if info['atletas'] and teams:
        body+=section('Cadastrar atleta',form(cid,'inscricao',common+select('equipe_id','Equipe',[(r['id'],r['nome']) for r in teams])+inp('camisa','Número da camisa')+inp('posicao','Posição')+consent,'Enviar inscrição',True,tipo='atleta',token=secret))
    if info['atletas'] and not teams:body+=section('Atletas','<p>Aguarde a aprovação do cadastro das equipes.</p>')
    return page_shell('Inscrições',body,visual.get('logo'))
def media_html(cid,r):
    asset=r['extra'].get('arquivo','')
    if not asset:return ''
    url=f'/publico/material?cid={cid}&id={r["id"]}'
    if asset.endswith(('.png','.jpg','.webp')):return '<img class="ops-media" loading="lazy" src="'+url+'" alt="'+esc(r['nome'])+'">'
    return link(url,'Baixar documento PDF')
def file_field():
    return '<label>Arquivo de foto ou PDF (até 3 MB)<input type="file" name="arquivo_local" accept="image/png,image/jpeg,image/webp,application/pdf"></label>'
def public_extra(c,cid,cfg):
    info=cfg.get('inscricoes_cnb') or {};opt=cfg.get('comunidade_cnb') or {}
    body=''
    if info.get('aberta') and info.get('token') and (not info.get('prazo') or current_date()<=info['prazo']):
        body+=section('Inscrições abertas',link('/inscricao?'+urlencode({'cid':cid,'token':info['token']}),'Fazer inscrição'))
    categories=[]
    root=cfg.get('categoria_pai') or cid
    for r in c.execute('SELECT id,dados FROM campeonatos ORDER BY id'):
        q=json.loads(r['dados'])
        if q.get('privado',True) is False and r['id']!=cid and (r['id']==root or q.get('categoria_pai')==root):
            categories.append(link('/publico?cid='+str(r['id']),q.get('categoria') or q.get('titulo')))
    if categories:body+=section('Categorias da competição','<div class="op-links">'+''.join(categories)+'</div>')
    brackets=read(c,cid,'chave')
    if brackets:
        body+=section('Chaveamento','<div class="op-links">'+''.join('<div class="op-bracket"><strong>'+esc(r['nome'])+'</strong><p>'+esc(r['extra'].get('fase'))+'</p><p>'+esc(' × '.join(bracket_resolve(c,cid,r) or ['A definir','A definir']))+'</p></div>' for r in brackets)+'</div>')
    content=read(c,cid,'conteudo')
    if any(r['extra'].get('publicado') for r in content):
        body+=section('Notícias, mídias e documentos',''.join('<article class="op-item"><div><small>'+esc(r['extra'].get('tipo'))+' · '+esc(r['extra'].get('data'))+'</small><h3>'+esc(r['nome'])+'</h3><p class="preline">'+esc(r['detalhes'])+'</p>'+((' <a class="op-link" href="'+esc(r['extra']['url'])+'" rel="noopener noreferrer" target="_blank">Abrir link</a>') if r['extra'].get('url') else '')+media_html(cid,r)+'</div></article>' for r in reversed(content) if r['extra'].get('publicado')))
    if opt.get('seguidores'):
        count=c.execute("SELECT COUNT(*) FROM cnb_interacoes WHERE campeonato_id=? AND tipo='seguir'",(cid,)).fetchone()[0]
        body+=section('Acompanhar competição','<p>'+str(count)+' seguidores registrados por navegador. Sem notificações automáticas.</p>'+form(cid,'seguir','','Seguir',True,seguir='1')+form(cid,'seguir','','Deixar de seguir',True,seguir='0'))
    if opt.get('enquetes'):
        polls=[]
        for r in read(c,cid,'enquete'):
            x=r['extra'];counts={str(k):0 for k in range(len(x['opcoes']))}
            for v in c.execute("SELECT valor,COUNT(*) AS n FROM cnb_interacoes WHERE campeonato_id=? AND tipo='voto' AND alvo=? GROUP BY valor",(cid,r['id'])):
                counts[v['valor']]=v['n']
            polls.append('<h3>'+esc(r['nome'])+'</h3>'+table(['Opção','Votos'],[[v,counts[str(k)]] for k,v in enumerate(x['opcoes'])])+(form(cid,'voto',select('opcao','Seu voto',list(enumerate(x['opcoes']))),'Votar',True,id=r['id']) if x['aberta'] else '<p>Enquete encerrada.</p>'))
        if polls:body+=section('Enquetes',''.join(polls))
    if opt.get('comentarios'):
        body+=section('Comentários',''.join(item(r['nome'],r['detalhes']) for r in read(c,cid,'comentario') if r['extra'].get('status')=='Publicado')+form(cid,'comentario',inp('nome','Nome de exibição',required=True)+area('texto','Comentário (será moderado)'),'Enviar comentário',True))
    if body:body+= '<link rel="stylesheet" href="/assets/ops.css"><script src="/assets/ops.js" defer></script>'
    return body

def admin_page(c,q,visual,who):
    cid=int((q.get('cid') or ['0'])[0]);tab=(q.get('aba') or ['inicio'])[0]
    cfg=championship(c,cid) if cid else None
    nav=[('inicio','Visão geral'),('inscricoes','Inscrições'),('chaves','Chaveamento'),('disciplina','Disciplina'),('arbitragem','Arbitragem'),('documentos','Documentos'),('publicacao','Portal e conteúdo'),('integracao','Integrações')]
    body='<a class="back" href="/admin'+('#campeonato='+str(cid) if cfg else '')+'">← Painel administrativo</a>'
    if who=='owner':body+=link('/central?aba=seguranca','Acessos e backup')
    if not cfg and tab!='seguranca':
        choices=[]
        for r in c.execute('SELECT id,dados FROM campeonatos ORDER BY id DESC'):
            v=json.loads(r['dados']);choices.append(link('/central?cid='+str(r['id']),v.get('titulo','')+' · '+v.get('categoria','')))
        return page_shell('Central CNB TV',body+section('Selecione uma competição','<div class="op-links">'+(''.join(choices) or 'Crie um campeonato no painel principal.')+'</div>'),visual.get('logo'))
    if tab=='seguranca':
        if who!='owner':raise PermissionError('Somente administrador principal')
        staff_rows=''.join(item(r['usuario'],r['papel']+' · '+('Ativo' if r['ativo'] else 'Desativado'),form(0,'staff_desativar','','Desativar',usuario=r['usuario']) if r['ativo'] else '') for r in c.execute('SELECT usuario,papel,ativo FROM cnb_staff ORDER BY usuario'))
        body+=section('Usuários internos', '<p>Credenciais individuais para modo online. Editor pode administrar competições; Consulta possui somente leitura. A senha principal vem do Render.</p>'+staff_rows+form(0,'staff_salvar',inp('usuario','Usuário',required=True)+inp('senha','Senha (12+ caracteres)',kind='password',required=True)+select('papel','Perfil',[('editor','Editor'),('consulta','Consulta')]),'Criar / trocar senha'))
        body+=section('Backup','<p>Cópia SQLite completa com arquivos locais. Para Supabase, use backup próprio do banco; não restauramos uma base ativa pelo navegador.</p>'+link('/api/central/backup','Baixar backup local ZIP'))
        return page_shell('Segurança',body,visual.get('logo'))
    cid=int(cid)
    body+='<section class="hero"><span class="eyebrow">CENTRAL DE OPERAÇÕES</span><h1>'+esc(cfg.get('titulo'))+'</h1><p>'+esc(cfg.get('categoria') or cfg.get('modalidade'))+'</p></section><nav class="ops-nav">'+''.join('<a class="'+('active' if tab==a else '')+'" href="/central?'+urlencode({'cid':cid,'aba':a})+'">'+esc(b)+'</a>' for a,b in nav)+'</nav>'
    teams=records(c,cid,'equipes');athletes=records(c,cid,'jogadores');games=records(c,cid,'partidas')
    gameopts=[(g['id'],match_label(g)) for g in games]
    if tab=='inicio':
        body+='<div class="op-metrics">'+''.join('<div><strong>'+str(n)+'</strong><span>'+name+'</span></div>' for n,name in [(len(teams),'Equipes'),(len(athletes),'Atletas'),(len(games),'Partidas'),(sum(g['extra'].get('status')=='Encerrado' for g in games),'Encerradas')])+'</div>'
        root=cfg.get('categoria_pai') or cid
        cats=[]
        for r in c.execute('SELECT id,dados FROM campeonatos ORDER BY id'):
            v=json.loads(r['dados'])
            if r['id']==root or v.get('categoria_pai')==root:cats.append(link('/central?cid='+str(r['id']),v.get('categoria') or v['titulo']))
        body+=section('Categorias','<p>Cada categoria possui equipes, jogos e classificação independentes.</p><div class="op-links">'+''.join(cats)+'</div>'+(form(cid,'categoria',inp('categoria','Nova categoria',required=True),'Criar categoria') if not cfg.get('categoria_pai') else ''))
        body+=section('Acesso rápido','<div class="op-links">'+link('/admin#campeonato='+str(cid),'Gerenciar equipes e partidas')+link('/publico?cid='+str(cid),'Abrir portal público')+'</div>')
    elif tab=='inscricoes':
        info=cfg.get('inscricoes_cnb') or {}
        body+=section('Formulários por link',form(cid,'inscricao_config',check('aberta','Abrir inscrições',info.get('aberta'))+check('equipes','Receber equipes',info.get('equipes',True))+check('atletas','Receber atletas',info.get('atletas',True))+inp('prazo','Data limite (opcional)',info.get('prazo',''),'date')+area('aviso','Instruções do organizador',info.get('aviso',''))+check('renovar','Revogar link anterior e gerar outro'),'Salvar configuração')+(link('/inscricao?'+urlencode({'cid':cid,'token':info['token']}),'Abrir link de inscrição') if info.get('token') and info.get('aberta') else ''))
        body+=section('Solicitações recebidas',''.join(item(r['nome'],r['extra'].get('tipo','')+' · '+r['extra'].get('status','')+' · Responsável: '+r['extra'].get('responsavel','')+' · '+r['extra'].get('contato',''),form(cid,'inscricao_decidir',select('decisao','Decisão',[('Aprovar','Aprovar'),('Rejeitar','Rejeitar')]),'Confirmar',id=r['id']) if r['extra'].get('status')=='Pendente' else '') for r in reversed(read(c,cid,'inscricao'))) or '<p>Nenhuma solicitação recebida.</p>')
    elif tab=='chaves':
        opts=[('e:'+t['nome'],'Equipe: '+t['nome']) for t in teams]+[('j:'+str(g['id']),'Vencedor: '+match_label(g)) for g in games]
        body+=section('Confrontos definidos pela CNB TV','<p>Escolha equipes ou vencedores de partidas existentes. Não é realizado sorteio, nem definido horário ou mando de campo.</p>'+ (form(cid,'chave',inp('titulo','Nome do confronto',required=True)+inp('fase','Fase',required=True)+select('a','Origem A',opts)+select('b','Origem B',opts)+check('automatico','Criar partida automaticamente quando os classificados forem confirmados'),'Criar confronto') if len(opts)>=2 else '<p>Cadastre duas equipes primeiro.</p>'))
        for r in read(c,cid,'chave'):
            pair=bracket_resolve(c,cid,r);x=r['extra']
            body+=section(r['nome'], '<p>'+esc(x.get('fase'))+' · '+esc(' × '.join(pair or ['A definir','A definir']))+' · '+esc('Partida #'+str(x['partida_id']) if x.get('partida_id') else 'Sem partida')+'</p>'+ (form(cid,'chave_avancar','','Confirmar classificados / criar jogo',id=r['id']) if pair else '<p>Aguarde resultado ou revise o confronto anterior.</p>'))
        ties=[g for g in games if g['extra'].get('status')=='Encerrado' and g['extra'].get('gols1')==g['extra'].get('gols2')]
        if ties:body+=section('Desempates definidos pela organização',''.join(form(cid,'desempate',select('vencedor',match_label(g),[(g['nome'],g['nome']),(g['extra']['adversario'],g['extra']['adversario'])],g['extra'].get('vencedor_desempate',''))+inp('criterio','Critério aplicado (ex.: pênaltis)',g['extra'].get('criterio_desempate',''),required=True),'Confirmar vencedor',partida=g['id']) for g in ties))
    elif tab=='disciplina':
        d=cfg.get('disciplina_cnb') or {}
        body+=section('Critérios configuráveis', '<p>Zero desativa o critério. Os critérios podem gerar suspensões automaticamente, se ativados. Confirme cada cumprimento com a súmula; partidas sem data exigem revisão.</p>'+form(cid,'disciplina_config',inp('amarelos','Amarelos acumulados',d.get('amarelos',0),'number')+inp('vermelhos','Vermelhos acumulados',d.get('vermelhos',0),'number')+inp('jogos','Jogos de suspensão',d.get('jogos',1),'number')+check('zerar_fase','Reiniciar contagem em cada fase',d.get('zerar_fase'))+check('automatico','Registrar automaticamente suspensões conforme os critérios acima',d.get('automatico'))))
        susp=records(c,cid,'suspensoes');known={r['extra'].get('origem') for r in susp}
        body+=section('Ocorrências identificadas',''.join(item(x['nome'],x['motivo']+' · Jogo #'+str(x['partida'])+' · '+(x['data'] or 'Sem data'),form(cid,'disciplina_aplicar','','Aplicar suspensão',chave=x['key']) if x['key'] not in known else '<span>Registrada</span>') for x in disciplinary(c,cid)) or '<p>Nenhuma ocorrência conforme os critérios.</p>')
        body+=section('Suspensões e cumprimento',''.join(item(r['nome'],r['extra'].get('motivo','')+' · '+r['extra'].get('status','')+(' · Revisar resultado corrigido' if r['extra'].get('revisar') else '')+' · '+str(len(r['extra'].get('cumpridos',[])))+'/'+str(r['extra'].get('jogos',1)),form(cid,'disciplina_baixa',select('partida','Partida cumprida',gameopts),'Registrar cumprimento',id=r['id']) if r['extra'].get('status')=='Ativa' and gameopts else '') for r in susp) or '<p>Nenhuma suspensão registrada.</p>')
    elif tab=='arbitragem':
        refs=[('','Não definido')]+[(r['id'],r['nome']) for r in records(c,cid,'arbitragem')]
        body+=section('Escala por partida',''.join('<details><summary>'+esc(match_label(g))+'</summary>'+form(cid,'escala', ''.join(select(k,label,refs,next((i for i,n in refs if n==g['extra'].get('arbitragem_cnb',{}).get(k)),'')) for k,label in [('arbitro1','Árbitro 1'),('arbitro2','Árbitro 2'),('anotador','Anotador'),('cronometrista','Cronometrista'),('delegado','Delegado')]),'Salvar escala',partida=g['id'])+'</details>' for g in games) or '<p>Cadastre os jogos e os profissionais no painel principal.</p>')
    elif tab=='documentos':
        from cnb_office import CHRONO_FIELDS
        body+=section('Súmulas por partida',''.join(item(match_label(g),'Modelo da competição · dados e assinaturas',link(f'/documentos?cid={cid}&tipo=sumula&id={g["id"]}','Visualizar / imprimir')+link(f'/api/central/documento?cid={cid}&tipo=sumula&id={g["id"]}','PDF')+link(f'/api/central/documento?cid={cid}&tipo=sumula&id={g["id"]}&formato=docx','Word')+link(f'/api/central/documento?cid={cid}&tipo=sumula&id={g["id"]}&formato=xlsx','Excel')) for g in games) or '<p>Sem partidas.</p>')
        if games:body+=section('Complemento da súmula',''.join('<details><summary>'+esc(match_label(g))+'</summary>'+form(cid,'sumula_dados',''.join(inp(k,label,g['extra'].get('sumula_cnb',{}).get(k,''),kind) for k,label,kind in [('inicio_real','Início real','time'),('intervalo','Parcial / intervalo','text'),('reinicio','Reinício','time'),('final_real','Fim real','time'),('extra_penaltis','Prorrogação / pênaltis','text'),('faltas_a','Faltas equipe A','text'),('faltas_b','Faltas equipe B','text')]+CHRONO_FIELDS)+area('observacoes','Observações do mesário',g['extra'].get('sumula_cnb',{}).get('observacoes','')),'Salvar complemento',partida=g['id'])+'</details>' for g in games))
        body+=section('Carteirinhas','<p>Credencial com foto, escudo e cores da equipe. Formato de impressão com múltiplos cartões por página.</p><div class="op-links">'+link(f'/documentos?cid={cid}&tipo=carteirinhas','Visualizar todas')+link(f'/api/central/documento?cid={cid}&tipo=carteirinhas','PDF coletivo')+link(f'/api/central/documento?cid={cid}&tipo=carteirinhas&formato=docx','Word')+link(f'/api/central/documento?cid={cid}&tipo=carteirinhas&formato=xlsx','Excel')+'</div>'+''.join(item(r['nome'],r['extra'].get('equipe',''),link(f'/api/central/documento?cid={cid}&tipo=carteirinhas&id={r["id"]}','PDF individual')+link(f'/api/central/documento?cid={cid}&tipo=carteirinhas&id={r["id"]}&formato=docx','Word')+link(f'/api/central/documento?cid={cid}&tipo=carteirinhas&id={r["id"]}&formato=xlsx','Excel')) for r in athletes))
        body+=section('Relatórios',''.join('<div class="op-item"><strong>'+esc(label)+'</strong><div class="op-links">'+''.join(link(f'/api/exportar?cid={cid}&tipo={kind}&formato={fmt}',fmt.upper()) for fmt in ('pdf','xlsx','docx','csv'))+'</div></div>' for kind,label in [('equipes','Equipes'),('jogadores','Atletas'),('partidas','Partidas'),('classificacao','Classificação'),('ranking','Ranking')]))
    elif tab=='publicacao':
        opt=cfg.get('comunidade_cnb') or {}
        body+=section('Recursos do portal',form(cid,'comunidade',check('comentarios','Comentários (com moderação)',opt.get('comentarios'))+check('enquetes','Enquetes',opt.get('enquetes'))+check('seguidores','Seguir competição',opt.get('seguidores'))))
        body+=section('Novo conteúdo',form(cid,'conteudo',select('tipo','Tipo',[(x,x) for x in ('Notícia','Foto','Vídeo','Documento','Patrocinador')])+inp('titulo','Título',required=True)+inp('link','Link público do material (opcional para notícia)')+area('texto','Texto / descrição')+file_field()+check('publicado','Publicar imediatamente'),'Salvar conteúdo'))
        body+=section('Conteúdo cadastrado',''.join('<details><summary>'+esc(r['nome'])+' · '+('Publicado' if r['extra'].get('publicado') else 'Oculto')+'</summary>'+form(cid,'conteudo',select('tipo','Tipo',[(x,x) for x in ('Notícia','Foto','Vídeo','Documento','Patrocinador')],r['extra'].get('tipo'))+inp('titulo','Título',r['nome'],required=True)+inp('link','Link',r['extra'].get('url',''))+area('texto','Texto',r['detalhes'])+file_field()+check('remover_arquivo','Remover arquivo atual')+check('publicado','Publicado',r['extra'].get('publicado')),'Salvar edição',id=r['id'])+'</details>' for r in read(c,cid,'conteudo')) or '<p>Nenhum conteúdo.</p>')
        body+=section('Moderação',''.join(item(r['nome'],r['detalhes']+' · '+r['extra'].get('status',''),form(cid,'comentario_decidir',select('decisao','Estado',[('Publicado','Publicar'),('Oculto','Ocultar')]),'Confirmar',id=r['id'])) for r in read(c,cid,'comentario')) or '<p>Nenhum comentário.</p>')
        body+=section('Enquetes',form(cid,'enquete',inp('titulo','Pergunta',required=True)+area('opcoes','Opções (uma por linha)'),'Abrir enquete')+''.join(item(r['nome'],'Aberta' if r['extra'].get('aberta') else 'Encerrada',form(cid,'enquete_fechar','','Encerrar',id=r['id']) if r['extra'].get('aberta') else '') for r in read(c,cid,'enquete')))
    elif tab=='integracao':
        body+=section('Broadcast Studio e placares','<p>Exportação estruturada sem dados pessoais de contato. A integração no aplicativo Broadcast Studio ainda precisa consumir o contrato CNB.</p><div class="op-links">'+link(f'/api/central/snapshot?cid={cid}','Baixar JSON da competição')+link(f'/publico?cid={cid}','Portal para incorporação')+'</div>')
        body+=section('Artes de resultados',''.join(item(match_label(g),'Imagem PNG (1080 × 1080)',link(f'/api/central/arte?cid={cid}&id={g["id"]}','Gerar arte')) for g in games if g['extra'].get('status')=='Encerrado') or '<p>As artes estarão disponíveis após o encerramento de partidas.</p>')
    else:raise ValueError('Seção não encontrada')
    return page_shell('Central CNB TV',body,visual.get('logo'))

def snapshot(c,cid):
    cfg=championship(c,cid)
    if not cfg:raise ValueError('Campeonato não encontrado')
    games=[]
    for g in records(c,cid,'partidas'):
        x=g['extra'];data=editor_get(c,{'cid':[str(cid)],'id':[str(g['id'])]})
        games.append({'id':g['id'],'equipe_a':g['nome'],'equipe_b':x.get('adversario'),'placar_a':x.get('gols1'),'placar_b':x.get('gols2'),'fase':x.get('fase'),'rodada':x.get('rodada'),'data':x.get('data'),'hora':x.get('hora'),'local':x.get('local'),'status':x.get('status'),'elencos':{t:[a for a in rows if a.get('relacionado',True)] for t,rows in data['elencos'].items()},'eventos':[{k:e.get(k) for k in ('tipo','equipe','jogador','jogador_id','minuto','periodo')} for e in data['eventos']]})
    return {'schema':'cnbtv.campeonatos.v1','campeonato':{'id':cid,'titulo':cfg.get('titulo'),'categoria':cfg.get('categoria'),'modalidade':cfg.get('modalidade')},'partidas':games}
