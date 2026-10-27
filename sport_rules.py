"""Perfis de regulamentos de campeonato CNBTV. Valores iniciais configuráveis.

Não substitui arbitragem, federações ou regulamentos oficiais de competições.
Formato esportivo e regras da competição devem ser conferidos pelo organizador.
"""
import copy
import math


def profile(name, method, detail, **kw):
    out = {
        'nome':name, 'metodo':method, 'descricao':detail,
        'pontos_vitoria':3, 'pontos_empate':1, 'pontos_derrota':0,
        'permite_empate':True, 'periodos':2, 'minutos_periodo':45,
        'melhor_de':3, 'alvo_regular':21, 'alvo_decisivo':15,
        'vantagem':2, 'pontos_alvo':12,
        'tipo_marca':'tempo', 'unidade':'s',
        'criterios':['pontos','vitorias','saldo','marcados'],
        'observacao':'Ajuste o regulamento local antes de iniciar a competição.'
    }
    out.update(kw)
    return out

SPORT_RULES = {
 'futebol':profile('Futebol','placar','Gols, 2 tempos de 45 min; empate permitido.',
   observacao='Tempo de jogo e substituições podem variar por categoria.'),
 'futsal':profile('Futsal','placar','Gols, 2 tempos de 20 min de jogo; empate permitido.',minutos_periodo=20),
 'handebol':profile('Handebol','placar','Gols, 2 tempos de 30 min; empate permitido na fase classificatória.',minutos_periodo=30),
 'basquete':profile('Basquete','placar','Cestas valem 1, 2 ou 3 pontos; quatro períodos de 10 min. Não termina empatado.',
   pontos_vitoria=2,pontos_empate=0,pontos_derrota=1,permite_empate=False,periodos=4,minutos_periodo=10,
   observacao='Prorrogação de 5 minutos até desempatar. Pontuação da tabela é ajustável conforme regulamento.'),
 'volei':profile('Vôlei','sets','Melhor de 5 sets; sets de 25 pontos, quinto de 15; vantagem de 2.',
   pontos_vitoria=3,pontos_empate=0,pontos_derrota=0,permite_empate=False,melhor_de=5,alvo_regular=25,alvo_decisivo=15,
   criterios=['pontos','vitorias','saldo_sets','saldo_pontos'],
   observacao='Na classificação de vôlei: vitória 3–0/3–1 = 3 pts; 3–2 = 2 pts; derrota 2–3 = 1 pt; demais derrotas = 0.'),
 'volei_praia':profile('Vôlei de praia','sets','Melhor de 3 sets; dois primeiros até 21, terceiro até 15, vantagem de 2.',
   pontos_vitoria=2,pontos_empate=0,pontos_derrota=0,permite_empate=False,melhor_de=3,alvo_regular=21,alvo_decisivo=15,
   criterios=['vitorias','saldo_sets','saldo_pontos'],
   observacao='Duplas, sem substituição em regras FIVB. Critérios de tabela podem variar conforme o evento.'),
 'futevolei':profile('Futevôlei','sets','Formato inicial de 3 sets: 21/21/15, ajustável pelo organizador.',
   pontos_vitoria=2,pontos_empate=0,pontos_derrota=0,permite_empate=False,melhor_de=3,alvo_regular=21,alvo_decisivo=15,
   criterios=['vitorias','saldo_sets','saldo_pontos'],
   observacao='Regulamentos de futevôlei variam por circuito, categoria e entidade. Configure antes de jogar.'),
 'tenis':profile('Tênis','tenis','Melhor de 3 sets; games 6, tie-break em 6–6.',
   pontos_vitoria=1,pontos_empate=0,pontos_derrota=0,permite_empate=False,melhor_de=3,alvo_regular=6,alvo_decisivo=6,
   criterios=['vitorias','saldo_sets','saldo_pontos'],
   observacao='Editor registra games de cada set (6–0 até 7–6); tie-break detalhado/super tie-break não é gerenciado.'),
 'beach_tenis':profile('Beach tênis','tenis','Melhor de 3 sets, com games e tie-break; modelo ajustável.',
   pontos_vitoria=1,pontos_empate=0,pontos_derrota=0,permite_empate=False,melhor_de=3,alvo_regular=6,alvo_decisivo=6,
   criterios=['vitorias','saldo_sets','saldo_pontos'],
   observacao='Formatos de beach tênis podem ter match tie-break decisivo. Esse formato especial requer registro à parte.'),
 'xadrez':profile('Xadrez','xadrez','Vitória = 1 ponto; empate = ½; derrota = 0.',
   pontos_vitoria=1,pontos_empate=.5,pontos_derrota=0,permite_empate=True,periodos=0,minutos_periodo=0,
   criterios=['pontos','vitorias'],
   observacao='Desempates como Buchholz e Sonneborn–Berger exigem motor específico, não são calculados nesta versão.'),
 'bocha':profile('Bocha','alvo','Placar por pontos; alvo inicial de 12 pontos, ajustável.',
   pontos_vitoria=2,pontos_empate=0,pontos_derrota=0,permite_empate=False,periodos=0,minutos_periodo=0,pontos_alvo=12,
   observacao='A pontuação e o número de bolas variam por modalidade/federação; confirme o regulamento adotado.'),
 'hoquei':profile('Hóquei (campo)','placar','Hóquei sobre grama: gols, quatro períodos de 15 minutos.',
   periodos=4,minutos_periodo=15,
   observacao='Perfil inicial de hóquei sobre grama, não hóquei no gelo; escolha as regras do torneio.'),
 'atletismo':profile('Atletismo','marca','Resultados por prova: marca de tempo (menor vence) ou distância/altura (maior vence).',
   pontos_vitoria=0,pontos_empate=0,pontos_derrota=0,permite_empate=False,periodos=0,minutos_periodo=0,
   criterios=['marca'],tipo_marca='tempo',unidade='s',
   observacao='Rankings por prova são registrados manualmente. Não há confronto com placar de gols.'),
 'videogame':profile('Videogame / eSports','placar','Placar genérico inicial; configure conforme jogo e campeonato.',
   periodos=0,minutos_periodo=0,
   observacao='eSports não têm regulamento único; escolha formato, empate e pontuação adequados ao jogo.')
}

EDITABLE = {'pontos_vitoria','pontos_empate','pontos_derrota','permite_empate',
 'periodos','minutos_periodo','melhor_de','alvo_regular','alvo_decisivo','vantagem',
 'pontos_alvo','tipo_marca','unidade','observacao'}


def normalized(modalidade, custom=None):
    if modalidade not in SPORT_RULES: raise ValueError('Modalidade não reconhecida')
    cfg=copy.deepcopy(SPORT_RULES[modalidade])
    if custom is None: return cfg
    if not isinstance(custom,dict): raise ValueError('Configuração de regras inválida')
    for k,v in custom.items():
        if k not in EDITABLE: continue
        if k in ('pontos_vitoria','pontos_empate','pontos_derrota'):
            if isinstance(v,bool): raise ValueError('Pontuação inválida')
            try: v=float(v)
            except (ValueError,TypeError): raise ValueError('Pontuação inválida')
            if not math.isfinite(v) or not 0<=v<=10: raise ValueError('Pontuação fora dos limites')
        elif k in ('periodos','minutos_periodo','melhor_de','alvo_regular','alvo_decisivo','vantagem','pontos_alvo'):
            if isinstance(v,bool): raise ValueError('Regra numérica inválida')
            try: v=int(v)
            except (ValueError,TypeError): raise ValueError('Regra numérica inválida')
            if not 0<=v<=240: raise ValueError('Regra fora dos limites')
        elif k=='permite_empate':
            if not isinstance(v,bool): raise ValueError('Empate inválido')
        elif k=='tipo_marca':
            if v not in ('tempo','distancia'): raise ValueError('Tipo de marca inválido')
        elif k=='unidade':
            if v not in ('s','ms','m','cm','pontos'):raise ValueError('Unidade inválida')
        elif k=='observacao':
            if not isinstance(v,str) or len(v)>800:raise ValueError('Observação inválida')
        cfg[k]=v
    if cfg['melhor_de'] not in (1,3,5,7):raise ValueError('Quantidade de sets inválida')
    if cfg['alvo_regular']<1 or cfg['alvo_decisivo']<1 or cfg['vantagem']<1 or cfg['pontos_alvo']<1:raise ValueError('Alvo deve ser positivo')
    return cfg


def _score(value, whole=False):
    if isinstance(value,bool):raise ValueError('Placar inválido')
    try:num=float(value)
    except (ValueError,TypeError):raise ValueError('Placar inválido')
    if not math.isfinite(num) or not 0<=num<=100000:raise ValueError('Placar fora dos limites')
    if whole and num!=int(num): raise ValueError('Placar deve ser inteiro')
    return int(num) if whole else num


def _valid_tennis_set(a,b):
    hi,lo=max(a,b),min(a,b)
    return (hi==6 and 0<=lo<=4) or (hi==7 and lo in (5,6))


def validate_result(rule, extra):
    """Validate completed game; return canonical scores and won status.
    Scheduled and ongoing matches accept partial scores (nonnegative) and sets.
    """
    method=rule['metodo']
    if method=='marca':
        # Athletics results are kept in separate 'resultado' records (not matches).
        raise ValueError('Atletismo: cadastre marcas em Resultados por prova, não partidas')
    status=extra.get('status','Agendado')
    if status not in ('Agendado','Em andamento','Encerrado','Não realizado'):
        raise ValueError('Status inválido')
    finished=status=='Encerrado'
    if method in ('sets','tenis'):
        vals=extra.get('sets',[])
        if not isinstance(vals,list) or len(vals)>rule['melhor_de']:raise ValueError('Quantidade de sets inválida')
        wins=[0,0]
        for i,pair in enumerate(vals):
            if not isinstance(pair,list) or len(pair)!=2:raise ValueError('Set inválido')
            a,b=(_score(n,True) for n in pair)
            if finished and a==b:raise ValueError('Set encerrado não pode empatar')
            if method=='tenis':
                if finished and not _valid_tennis_set(a,b):raise ValueError(f'Set {i+1}: resultado de games inválido')
            else:
                target=rule['alvo_decisivo'] if i==rule['melhor_de']-1 else rule['alvo_regular']
                if finished and (max(a,b)<target or abs(a-b)<rule['vantagem']):
                    raise ValueError(f'Set {i+1}: mínimo de {target} pontos e vantagem de {rule["vantagem"]}')
            if a>b:wins[0]+=1
            if b>a:wins[1]+=1
            if i<len(vals)-1 and max(wins)>=rule['melhor_de']//2+1:
                raise ValueError('Há sets registrados após a vitória na partida')
        if finished and (max(wins)!=rule['melhor_de']//2+1 or wins[0]==wins[1]):
            raise ValueError('Para encerrar, registre sets suficientes para determinar o vencedor')
        return {'sets':[[int(_score(n,True)) for n in pair] for pair in vals],
                'gols1':wins[0],'gols2':wins[1]}
    a=_score(extra.get('gols1',0),whole=method not in ('xadrez',))
    b=_score(extra.get('gols2',0),whole=method not in ('xadrez',))
    if method=='xadrez' and finished and (a,b) not in ((1,0),(0,1),(.5,.5)):
        raise ValueError('Xadrez: use 1–0, 0–1 ou ½–½')
    if finished and not rule['permite_empate'] and a==b:raise ValueError('O regulamento não permite empate')
    if method=='alvo' and finished and max(a,b)<rule['pontos_alvo']:
        raise ValueError('O vencedor precisa alcançar o alvo de pontos')
    return {'gols1':a,'gols2':b}


def standings(rule, teams, games):
    """Returns stable participant ranking from only *finished* games."""
    scores={name:{'nome':name,'pts':0,'j':0,'v':0,'e':0,'d':0,'gp':0,'gc':0} for name in teams}
    for game in games:
        x=game['extra'];a_name=game['nome'];b_name=x.get('adversario','')
        if x.get('status')!='Encerrado' or a_name not in scores or b_name not in scores or a_name==b_name:continue
        try: data=validate_result(rule,x)
        except ValueError:continue
        a,b=data['gols1'],data['gols2']
        one,two=scores[a_name],scores[b_name]
        for s,m,o in ((one,a,b),(two,b,a)):
            s['j']+=1;s['gp']+=m;s['gc']+=o
            if m>o:s['v']+=1;s['pts']+=rule['pontos_vitoria']
            elif m==o:s['e']+=1;s['pts']+=rule['pontos_empate']
            else:s['d']+=1;s['pts']+=rule['pontos_derrota']
        if rule['metodo']=='sets' and rule['nome']=='Vôlei':
            # FIVB style: 3-2 gives 2/1 league points instead of 3/0
            if (a,b) in ((3,2),(2,3)):
                winner=one if a>b else two;loser=two if a>b else one
                winner['pts']-=rule['pontos_vitoria']-2
                loser['pts']-=rule['pontos_derrota']-1
    ordered=list(scores.values())
    criteria=rule['criterios']
    def sk(s):
        values=[]
        for crit in criteria:
            if crit=='pontos':values.append(s['pts'])
            elif crit=='vitorias':values.append(s['v'])
            elif crit in ('saldo','saldo_sets','saldo_pontos'):values.append(s['gp']-s['gc'])
            elif crit=='marcados':values.append(s['gp'])
        return tuple([-v for v in values]+[s['nome'].casefold()])
    return sorted(ordered,key=sk)
