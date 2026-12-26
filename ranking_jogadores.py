"""Estatísticas por atleta derivadas das partidas encerradas.

Não duplica registros no banco: se uma partida for reaberta/corrigida, a
consulta reflete imediatamente o estado atual, inclusive gols sem autor.
"""
import json


def _dict(raw):
    try:
        obj = json.loads(raw or '{}') if isinstance(raw, str) else raw
        return obj if isinstance(obj, dict) else {}
    except (TypeError, ValueError):
        return {}


def ranking_jogadores(c, campeonato_id):
    try:
        cid = int(campeonato_id)
    except (TypeError, ValueError):
        raise ValueError('Campeonato inválido')
    if cid < 1 or not c.execute('SELECT 1 FROM campeonatos WHERE id=?', (cid,)).fetchone():
        raise ValueError('Campeonato não encontrado')
    athletes = {}
    rows = c.execute("SELECT id,nome,extra FROM registros WHERE campeonato_id=? AND modulo='jogadores'", (cid,)).fetchall()
    for row in rows:
        extra = _dict(row['extra'])
        team = str(extra.get('equipe') or extra.get('time') or extra.get('equipe_nome') or '')
        athletes[row['id']] = {
            'id': row['id'], 'nome': row['nome'], 'equipe': team,
            'foto': extra.get('foto') or '', 'camisa': str(extra.get('camisa') or ''),
            'gols': 0, 'gols_contra': 0, 'amarelos': 0, 'vermelhos': 0,
            'expulsoes': 0, 'jogos': 0
        }
    games = c.execute("""SELECT r.id,r.nome,r.extra,e.dados FROM registros r
        LEFT JOIN partida_editor_v38 e ON e.partida_id=r.id AND e.campeonato_id=r.campeonato_id
        WHERE r.campeonato_id=? AND r.modulo='partidas'""", (cid,)).fetchall()
    encerradas = 0
    nao_identificados = 0
    for game in games:
        gextra = _dict(game['extra'])
        if gextra.get('status') != 'Encerrado':
            continue
        encerradas += 1
        team_a = game['nome']
        team_b = str(gextra.get('adversario') or '')
        participant_teams = {team_a, team_b}
        state = _dict(game['dados'])
        participants = state.get('jogadores') if isinstance(state.get('jogadores'), dict) else {}
        occurrences = state.get('eventos') if isinstance(state.get('eventos'), list) else []
        involved = set()
        yellows = {}
        reds = set()
        for key, attr in participants.items():
            if not isinstance(attr, dict):
                continue
            try:
                aid = int(key)
            except (TypeError, ValueError):
                continue
            if aid not in athletes:
                continue
            team = str(attr.get('equipe') or athletes[aid]['equipe'] or '')
            if team not in participant_teams:
                continue
            if attr.get('relacionado',True) and (attr.get('situacao') == 'Titular' or attr.get('entrou')):
                involved.add(aid)
        for ev in occurrences:
            if not isinstance(ev, dict):
                continue
            category = ev.get('tipo')
            if category not in ('gol', 'amarelo', 'vermelho'):
                continue
            aid = ev.get('jogador_id')
            try:
                aid = int(aid) if aid is not None else None
            except (ValueError, TypeError):
                aid = None
            if aid not in athletes:
                if category == 'gol' and aid is None:
                    nao_identificados += 1
                continue
            involved.add(aid)
            athlete = athletes[aid]
            if category == 'gol':
                athlete['gols_contra' if ev.get('contra') else 'gols'] += 1
            elif category == 'amarelo':
                athlete['amarelos'] += 1
                yellows[aid] = yellows.get(aid, 0) + 1
            else:
                athlete['vermelhos'] += 1
                reds.add(aid)
        for aid in involved:
            athletes[aid]['jogos'] += 1
        for aid in (reds | {aid for aid, total in yellows.items() if total >= 2}):
            athletes[aid]['expulsoes'] += 1
    values = sorted(athletes.values(), key=lambda x: (-x['gols'], -x['jogos'], x['nome'].casefold(), x['id']))
    return {'campeonato_id': cid, 'partidas_encerradas': encerradas,
            'gols_sem_autor': nao_identificados, 'total_jogadores': len(values), 'jogadores': values}

