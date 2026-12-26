"""CNBTV V3.8 — dados da tela Classificação > Jogos > Editar resultado.

Isolado da V3.4: cria somente uma tabela adicional para a escalação por
partida; jamais modifica fichas de atletas, partidas ou campeonatos existentes.
Gols por jogador, placar sem autor, cartões, relógio e status são integrados.
"""
import json
import uuid
from datetime import datetime, timezone
from sport_rules import normalized, validate_result


def editor_init(c):
    c.execute('''CREATE TABLE IF NOT EXISTS partida_editor_v38 (
        campeonato_id INTEGER NOT NULL,
        partida_id INTEGER NOT NULL,
        dados TEXT NOT NULL DEFAULT '{}',
        PRIMARY KEY (campeonato_id, partida_id)
    )''')


def as_int(value, label='Número'):
    if isinstance(value, bool):
        raise ValueError(label+' inválido')
    try:
        n=int(value)
    except (ValueError, TypeError):
        raise ValueError(label+' inválido')
    return n


def _context(c, cid, pid):
    cid=as_int(cid,'Campeonato');pid=as_int(pid,'Partida')
    game=c.execute("SELECT * FROM registros WHERE id=? AND campeonato_id=? AND modulo='partidas'",(pid,cid)).fetchone()
    if game is None:
        raise ValueError('Partida não encontrada neste campeonato')
    extra=json.loads(game['extra'] or '{}')
    teams=[game['nome'], str(extra.get('adversario') or '')]
    if not teams[1]:
        raise ValueError('Partida sem equipe adversária definida')
    players=c.execute("SELECT * FROM registros WHERE campeonato_id=? AND modulo='jogadores' ORDER BY LOWER(nome), nome",(cid,)).fetchall()
    saved=c.execute('SELECT dados FROM partida_editor_v38 WHERE campeonato_id=? AND partida_id=?',(cid,pid)).fetchone()
    state=json.loads(saved['dados']) if saved else {}
    if not isinstance(state,dict): state={}
    data=state.get('jogadores') or {}
    if not isinstance(data,dict):data={}
    return cid,pid,game,extra,teams,players,state,data


def _player_roster(c,context):
    cid,pid,game,extra,teams,players,state,data=context
    roster={team:[] for team in teams}
    available=[]
    for p in players:
        ex=json.loads(p['extra'] or '{}')
        if not isinstance(ex,dict):ex={}
        idstr=str(p['id'])
        d=data.get(idstr) or {}
        stored_team=d.get('equipe')
        linked_team=ex.get('equipe') or ex.get('time') or ex.get('equipe_nome') or ''
        team=stored_team or (linked_team if linked_team in teams else '')
        item={'id':p['id'],'nome':p['nome'],'numero':str(d.get('numero',ex.get('camisa','')) or ''),
              'situacao':d.get('situacao','Reserva'),'saiu':bool(d.get('saiu',False)),
              'entrou':bool(d.get('entrou',False)), 'relacionado':d.get('relacionado',True) is not False, 'equipe':team}
        if team in roster:
            roster[team].append(item)
        elif not linked_team:
            available.append({'id':p['id'],'nome':p['nome']})
    for team in teams:
        for item in roster[team]:
            goal_events=[e for e in state.get('eventos',[]) if e.get('tipo')=='gol' and e.get('jogador_id')==item['id'] and not e.get('contra')]
            yellow=[e for e in state.get('eventos',[]) if e.get('tipo')=='amarelo' and e.get('jogador_id')==item['id']]
            red=[e for e in state.get('eventos',[]) if e.get('tipo')=='vermelho' and e.get('jogador_id')==item['id']]
            fouls=[e for e in state.get('eventos',[]) if e.get('tipo')=='falta' and e.get('jogador_id')==item['id']]
            item.update(gols=len(goal_events), amarelos=len(yellow), vermelhos=len(red)+int(len(yellow)>=2), expulso=len(red)>0 or len(yellow)>=2, faltas=len(fouls))
    # As linhas da listagem são estáveis no banco, mesmo após seleção/status
    for team in roster:
        roster[team].sort(key=lambda r:(0 if r['situacao']=='Titular' else 1,r['nome'].casefold()))
    return roster, available


def editor_get(c,q):
    context=_context(c,(q.get('cid') or [''])[0],(q.get('id') or [''])[0])
    cid,pid,game,extra,teams,players,state,data=context
    roster,available=_player_roster(c,context)
    team_data={}
    for row in c.execute("SELECT nome,extra FROM registros WHERE campeonato_id=? AND modulo='equipes'",(cid,)):
        if row['nome'] in teams:
            ex=json.loads(row['extra'] or '{}')
            team_data[row['nome']]={'escudo':ex.get('escudo','')}
    return {'partida':{'id':pid,'nome':game['nome'],'adversario':extra.get('adversario'),
                       'placar_a':extra.get('gols1',0),'placar_b':extra.get('gols2',0),
                       'fase':extra.get('fase','1ª Fase'),'status':extra.get('status','Agendado')},
            'equipes':teams,'equipes_info':team_data,'elencos':roster,'disponiveis':available,
            'eventos':state.get('eventos',[]), 'relogio':_clock_view(state)}


def _persist(c,cid,pid,state):
    c.execute('''INSERT INTO partida_editor_v38 (campeonato_id,partida_id,dados)
                 VALUES (?,?,?) ON CONFLICT(campeonato_id,partida_id)
                 DO UPDATE SET dados=excluded.dados''',
                 (cid,pid,json.dumps(state,ensure_ascii=False)))


def _events(state):
    ev=state.setdefault('eventos',[])
    if not isinstance(ev,list):raise ValueError('Histórico de eventos inválido')
    return ev


def _clock_view(state):
    clock=state.get('relogio') or {}
    secs=max(0,int(clock.get('segundos',0)))
    running=bool(clock.get('rodando',False))
    if running and clock.get('iniciado_em'):
        try:
            started=datetime.fromisoformat(clock['iniciado_em'])
            secs+=max(0,int((datetime.now(timezone.utc)-started).total_seconds()))
        except (ValueError,TypeError):running=False
    return {'segundos':min(secs,36000),'rodando':running,'periodo':int(clock.get('periodo',0))%5}


def _save_game(c,game,extra):
    row=c.execute('SELECT dados FROM campeonatos WHERE id=?',(game['campeonato_id'],)).fetchone()
    if not row:raise ValueError('Campeonato não encontrado')
    cfg=json.loads(row['dados'])
    rules=normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte'))
    extra.update(validate_result(rules,extra))
    c.execute("UPDATE registros SET extra=? WHERE id=? AND campeonato_id=? AND modulo='partidas'",
              (json.dumps(extra,ensure_ascii=False),game['id'],game['campeonato_id']))


def _migrate_existing_goals(state,extra,teams):
    if state.get('gols_migrados'):return
    events=_events(state)
    registered={team:sum(1 for e in events if e.get('tipo')=='gol' and e.get('equipe')==team) for team in teams}
    for i,team in enumerate(teams):
        original=int(extra.get('gols1' if i==0 else 'gols2',0) or 0)
        for _ in range(max(0,original-registered[team])):
            events.append({'id':uuid.uuid4().hex,'tipo':'gol','equipe':team,
                           'jogador_id':None,'jogador':'Não identificado','origem':'placar_anterior',
                           'periodo':None,'minuto':None})
    state['gols_migrados']=True


def _score_from_events(extra,events,teams):
    extra['gols1']=sum(1 for e in events if e.get('tipo')=='gol' and e.get('equipe')==teams[0])
    extra['gols2']=sum(1 for e in events if e.get('tipo')=='gol' and e.get('equipe')==teams[1])


def editor_post(c,d):
    if not isinstance(d,dict):raise ValueError('Dados inválidos')
    context=_context(c,d.get('cid'),d.get('id'))
    cid,pid,game,extra,teams,players,state,data=context
    action=d.get('acao')
    ids={r['id']:r for r in players}
    roster,_=_player_roster(c,context)
    def player_record():
        jid=as_int(d.get('jogador_id'),'Jogador')
        if jid not in ids:raise ValueError('Jogador não cadastrado neste campeonato')
        return jid
    def player_team(jid):
        for t,rows in roster.items():
            if any(p['id']==jid for p in rows):return t
        return None
    def player_item(jid):
        return next((p for rows in roster.values() for p in rows if p['id']==jid),None)
    def included(jid):
        p=player_item(jid)
        return p is not None and p.get('relacionado',True)
    def require_open():
        if extra.get('status') in ('Encerrado','Não realizado'):
            raise ValueError('Reabra a partida antes de editar a escalação ou registrar ocorrências')
    def set_related(p,selection):
        if not selection:
            events=state.get('eventos',[])
            if p.get('saiu') or p.get('entrou') or any(e.get('jogador_id')==p['id'] for e in events):
                raise ValueError('Não é possível retirar da súmula um atleta com ocorrências ou substituições registradas')
        rec=state_of(p['id']);rec.update(equipe=p['equipe'],relacionado=selection)
        if not selection:rec['situacao']='Reserva'
    def state_of(jid):
        key=str(jid)
        if key not in data:
            data[key]={}
        return data[key]
    if action in ('status','gol','placar','cartao','falta','apagar_evento','vincular_gol','relogio'):
        events=_events(state)
        if action=='status':
            status=d.get('valor')
            if status not in ('Agendado','Em andamento','Encerrado','Não realizado'):
                raise ValueError('Status inválido')
            if status!=extra.get('status'):
                extra.pop('vencedor_desempate',None);extra.pop('criterio_desempate',None)
            extra['status']=status
            if status in ('Encerrado','Não realizado'):
                clock=_clock_view(state)
                state['relogio']={'segundos':clock['segundos'],'periodo':clock['periodo'],'rodando':False}
            _save_game(c,game,extra)
        elif action=='relogio':
            if extra.get('status') in ('Encerrado','Não realizado'):
                raise ValueError('Reabra a partida antes de utilizar o cronômetro')
            operation=d.get('operacao')
            clock=_clock_view(state)
            if operation=='alternar':clock['rodando']=not clock['rodando']
            elif operation=='ajustar':
                secs=as_int(d.get('segundos',0),'Ajuste do cronômetro')
                if abs(secs)>3600:raise ValueError('Ajuste excessivo')
                clock['segundos']=min(36000,max(0,clock['segundos']+secs))
            elif operation=='zerar':clock['segundos']=0;clock['rodando']=False
            elif operation=='periodo':clock['periodo']=as_int(d.get('periodo'),'Período')%5
            else:raise ValueError('Comando do cronômetro inválido')
            clock['iniciado_em']=datetime.now(timezone.utc).isoformat() if clock['rodando'] else None
            state['relogio']=clock
        else:
            if extra.get('status') in ('Encerrado','Não realizado'):
                raise ValueError('Partida encerrada ou não realizada: mude o status para Em andamento antes de editar')
            _migrate_existing_goals(state,extra,teams)
            if action in ('gol','placar','cartao','falta','vincular_gol') and normalized(json.loads(c.execute('SELECT dados FROM campeonatos WHERE id=?',(cid,)).fetchone()['dados']).get('modalidade','futebol'))['metodo']!='placar':
                raise ValueError('Registro de gols e cartões está disponível neste painel para jogos por gols')
            if action=='gol':
                jid=player_record();team=player_team(jid)
                if not team or not included(jid):raise ValueError('Atleta não relacionado à partida')
                against=bool(d.get('contra',False))
                scoring_team=teams[1] if (against and team==teams[0]) else teams[0] if against else team
                yellow=sum(1 for e in events if e.get('tipo')=='amarelo' and e.get('jogador_id')==jid)
                red=any(e.get('tipo')=='vermelho' and e.get('jogador_id')==jid for e in events)
                player=next(p for p in players if p['id']==jid)
                if red or yellow>=2:raise ValueError('Atleta expulso: não é possível registrar novo gol')
                events.append({'id':uuid.uuid4().hex,'tipo':'gol','equipe':scoring_team,
                               'jogador_id':jid,'jogador':player['nome'],'contra':against,
                               'origem':'jogador','periodo':_clock_view(state)['periodo'],
                               'minuto':_clock_view(state)['segundos']//60})
            elif action=='placar':
                team=d.get('equipe')
                if team not in teams:raise ValueError('Equipe inválida')
                delta=as_int(d.get('delta'),'Alteração do placar')
                if delta not in (-1,1):raise ValueError('Alteração inválida')
                if delta==1:
                    events.append({'id':uuid.uuid4().hex,'tipo':'gol','equipe':team,'jogador_id':None,
                                   'jogador':'Não identificado','origem':'manual','periodo':_clock_view(state)['periodo'],
                                   'minuto':_clock_view(state)['segundos']//60})
                else:
                    candidates=[e for e in events if e.get('tipo')=='gol' and e.get('equipe')==team and e.get('jogador_id') is None]
                    if not candidates:raise ValueError('Não há gol sem autor para retirar. Exclua o gol do atleta no histórico.')
                    events.remove(candidates[-1])
            elif action=='cartao':
                jid=player_record();team=player_team(jid)
                if not team or not included(jid):raise ValueError('Atleta não relacionado à partida')
                card=d.get('cor')
                if card not in ('amarelo','vermelho'):raise ValueError('Cartão inválido')
                yellow=sum(1 for e in events if e.get('tipo')=='amarelo' and e.get('jogador_id')==jid)
                red=any(e.get('tipo')=='vermelho' and e.get('jogador_id')==jid for e in events)
                if red or yellow>=2:raise ValueError('Jogador já está expulso nesta partida')
                player=next(p for p in players if p['id']==jid)
                events.append({'id':uuid.uuid4().hex,'tipo':card,'equipe':team,
                               'jogador_id':jid,'jogador':player['nome'],'segundo_amarelo':card=='amarelo' and yellow==1,
                               'periodo':_clock_view(state)['periodo'],'minuto':_clock_view(state)['segundos']//60})
            elif action=='falta':
                jid=player_record();p=player_item(jid)
                if not p or not included(jid) or p.get('expulso'):raise ValueError('Atleta não relacionado ou expulso')
                events.append({'id':uuid.uuid4().hex,'tipo':'falta','equipe':p['equipe'],'jogador_id':jid,'jogador':p['nome'],'periodo':_clock_view(state)['periodo'],'minuto':_clock_view(state)['segundos']//60})
            elif action=='apagar_evento':
                item=next((e for e in events if e.get('id')==d.get('evento_id')),None)
                if not item or item.get('tipo') not in ('gol','amarelo','vermelho','falta'):
                    raise ValueError('Ocorrência não encontrada ou não pode ser removida')
                events.remove(item)
            elif action=='vincular_gol':
                item=next((e for e in events if e.get('id')==d.get('evento_id')),None)
                if not item or item.get('tipo')!='gol' or item.get('jogador_id') is not None:
                    raise ValueError('Gol não encontrado ou já identificado')
                jid=player_record();team=player_team(jid)
                if team!=item['equipe'] or not included(jid):raise ValueError('Escolha jogador relacionado da equipe que marcou')
                player=next(p for p in players if p['id']==jid)
                item.update(jogador_id=jid,jogador=player['nome'],origem='identificado')
            if action in ('gol','placar','apagar_evento','vincular_gol'):
                _score_from_events(extra,events,teams)
            if extra.get('status','Agendado')=='Agendado':extra['status']='Em andamento'
            _save_game(c,game,extra)
        state['jogadores']=data
        _persist(c,cid,pid,state)
        return {'ok':True}
    elif action in ('relacionar','relacionar_todos'):
        require_open()
        selection=d.get('valor')
        if not isinstance(selection,bool):raise ValueError('Seleção inválida')
        if action=='relacionar':
            jid=player_record();p=player_item(jid)
            if not p:raise ValueError('Atleta não vinculado a uma equipe da partida')
            set_related(p,selection)
        else:
            team=d.get('equipe')
            if team not in teams:raise ValueError('Equipe inválida')
            for p in roster[team]:set_related(p,selection)
    elif action=='vincular':
        require_open()
        jid=player_record();team=d.get('equipe')
        if team not in teams:raise ValueError('Equipe inválida')
        old=player_team(jid)
        if old and old!=team:raise ValueError('Jogador já relacionado à outra equipe')
        ex=json.loads(ids[jid]['extra'] or '{}')
        original=ex.get('equipe') or ex.get('time') or ex.get('equipe_nome') or ''
        if original and original!=team:raise ValueError('Jogador vinculado a outra equipe no cadastro')
        if old==team:
            set_related(player_item(jid),True)
        else:
            rec=state_of(jid)
            rec.update(equipe=team,numero=str(ex.get('camisa','') or ''),situacao='Reserva',saiu=False,entrou=False,relacionado=True)
    elif action in ('numero','situacao'):
        require_open()
        jid=player_record();team=player_team(jid)
        if not team or not included(jid):raise ValueError('Relacione primeiro o jogador a esta partida')
        rec=state_of(jid);rec['equipe']=team
        if action=='numero':
            n=as_int(d.get('numero'),'Camisa')
            if not (1<=n<=99):raise ValueError('O número deve estar entre 1 e 99')
            for p in roster[team]:
                if p['id']!=jid and p['numero']==str(n):
                    raise ValueError('Esta camisa já está atribuída a outro atleta da equipe')
            rec['numero']=str(n)
        else:
            choice=d.get('valor')
            if choice not in ('Titular','Reserva'):raise ValueError('Escolha Titular ou Reserva')
            if rec.get('entrou') or rec.get('saiu'):
                raise ValueError('Não é possível alterar a titularidade inicial após substituição')
            rec['situacao']=choice
    elif action=='substituicao':
        require_open()
        out_id=as_int(d.get('sai'),'Jogador que sai')
        in_id=as_int(d.get('entra'),'Jogador que entra')
        if out_id==in_id:raise ValueError('Selecione dois atletas diferentes')
        team=player_team(out_id)
        if not team or player_team(in_id)!=team or not included(out_id) or not included(in_id):raise ValueError('Os atletas devem pertencer à mesma equipe')
        by_id={p['id']:p for p in roster[team]}
        leaving,entering=by_id[out_id],by_id[in_id]
        if leaving['saiu'] or leaving.get('expulso') or not (leaving['situacao']=='Titular' or leaving['entrou']):
            raise ValueError('O atleta selecionado para sair não está em campo')
        if entering['saiu'] or entering['entrou'] or entering.get('expulso') or entering['situacao']!='Reserva':
            raise ValueError('O atleta selecionado para entrar não está disponível na reserva')
        if not leaving['numero'] or not entering['numero']:
            raise ValueError('Numere os dois atletas antes da substituição')
        state_of(out_id).update(equipe=team,saiu=True)
        state_of(in_id).update(equipe=team,entrou=True)
        events=state.setdefault('eventos',[])
        if not isinstance(events,list):events=[];state['eventos']=events
        events.append({'id':uuid.uuid4().hex,'tipo':'substituicao','equipe':team,'sai':leaving['nome'],'entra':entering['nome'],
                       'numero_sai':leaving['numero'],'numero_entra':entering['numero'],'sai_id':out_id,'entra_id':in_id,
                       'periodo':_clock_view(state)['periodo'],'minuto':_clock_view(state)['segundos']//60,
                       'registrado_em':datetime.now(timezone.utc).isoformat()})
    else:
        raise ValueError('Operação não disponível nesta etapa')
    state['jogadores']=data
    _persist(c,cid,pid,state)
    return {'ok':True}

