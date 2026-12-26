"""Portal somente leitura e relatórios próprios CNBTV, sem dependências externas."""
import csv
import html
import io
import json
import re
import textwrap
import zipfile
from urllib.parse import urlencode
from sport_rules import normalized, standings
from ranking_jogadores import ranking_jogadores
from resultado_editor import editor_get

def esc(value):
    return html.escape(str(value if value is not None else ''), quote=True)

def records(c, cid, mod):
    return [{**dict(r), 'extra': json.loads(r['extra'] or '{}')} for r in c.execute(
        'SELECT * FROM registros WHERE campeonato_id=? AND modulo=? ORDER BY id', (cid, mod))]

def championship(c, cid, public=False):
    row = c.execute('SELECT dados FROM campeonatos WHERE id=?', (cid,)).fetchone()
    if not row:
        return None
    cfg = json.loads(row['dados'])
    if public and cfg.get('privado', True) is not False:
        return None
    return cfg

def table(headers, rows):
    return '<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+(''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in r)+'</tr>' for r in rows) or '<tr><td colspan="'+str(len(headers))+'">Nenhum registro.</td></tr>')+'</tbody></table></div>'

def sections(c, cid, cfg, phase=None):
    teams = records(c,cid,'equipes')
    games = records(c,cid,'partidas')
    rule = normalized(cfg.get('modalidade','futebol'),cfg.get('regras_esporte'))
    phases = sorted({g['extra'].get('fase') or '1ª Fase' for g in games}) or ['1ª Fase']
    phase = phase if phase in phases else phases[0]
    groups = {}
    for t in teams:
        key = t['extra'].get('grupo') or 'Sem grupo'
        groups.setdefault(key,[]).append(t['nome'])
    if phase != '1ª Fase':
        selected = [g for g in games if (g['extra'].get('fase') or '1ª Fase') == phase]
        groups = {'Geral':sorted({x for g in selected for x in (g['nome'],g['extra'].get('adversario')) if x})}
    labels=cfg.get('nomes_grupos',[])
    result = []
    if rule['metodo'] != 'marca':
        for key,names in sorted(groups.items()):
            relevant = [g for g in games if (g['extra'].get('fase') or '1ª Fase') == phase and g['nome'] in names and g['extra'].get('adversario') in names]
            label = labels[ord(key)-65] if len(key)==1 and 'A'<=key<='Z' and ord(key)-65<len(labels) else key
            result.append((label,standings(rule,names,relevant)))
    return phase,phases,result

def layout(title,body,brand='',admin=False):
    # Apenas imagem da marca configurada pelo administrador, via rota específica.
    logo = '<img class="brand-logo" src="/publico/logo" alt="CNB TV">' if brand else '<strong class="wordmark">CNB<span>TV</span></strong>'
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>'+esc(title)+' | CNBTV Campeonatos</title><link rel="stylesheet" href="/assets/v5.css"></head><body class="v5">'
            '<header><a class="brand" href="/publico">'+logo+'<span>CAMPEONATOS</span></a><nav><a href="/publico">Competições</a><a href="/admin">Painel CNB TV</a></nav></header>'
            '<main>'+body+'</main><footer>CNB TV Barcarena · A TV que tem a sua cara!</footer></body></html>')

def public_page(c, q, visual):
    raw=(q.get('cid') or [''])[0]
    if not raw:
        cards=[]
        for r in c.execute('SELECT id,dados FROM campeonatos ORDER BY id DESC'):
            cfg=json.loads(r['dados'])
            if cfg.get('privado',True) is not False: continue
            cards.append('<a class="competition" href="/publico?cid='+str(r['id'])+'"><span class="eyebrow">'+esc(cfg.get('modalidade','').upper())+'</span><h2>'+esc(cfg.get('titulo'))+'</h2><p>'+esc(cfg.get('subtitulo'))+' · '+esc(cfg.get('categoria',''))+'</p><span class="status">'+esc(cfg.get('status'))+'</span><span class="more">Acompanhar campeonato →</span></a>')
        body='<section class="hero"><span class="eyebrow">CNB TV ESPORTES</span><h1>O campeonato, onde você estiver.</h1><p>Calendário, resultados, classificação e artilharia das competições publicadas.</p></section><h2>Competições</h2><div class="cards">'+(''.join(cards) or '<p>Nenhum campeonato publicado no momento.</p>')+'</div>'
        return 200,layout('Competições',body,visual.get('logo'))
    cid=int(raw)
    cfg=championship(c,cid,True)
    if not cfg: return 404,layout('Não encontrado','<h1>Campeonato indisponível</h1>',visual.get('logo'))
    phase,phases,groups=sections(c,cid,cfg,(q.get('fase') or [''])[0])
    phase_links=''.join('<a class="pill'+(' active' if x==phase else '')+'" href="/publico?'+esc(urlencode({'cid':cid,'fase':x}))+'">'+esc(x)+'</a>' for x in phases)
    tables=''.join('<h3>'+esc(label)+'</h3>'+table(['Equipe','J','V','E','D','P','Saldo'],[[r['nome'],r['j'],r['v'],r['e'],r['d'],r['pts'],r['gp']-r['gc']] for r in group]) for label,group in groups)
    games=records(c,cid,'partidas')
    schedule=[]
    for g in sorted(games,key=lambda r:(str(r['extra'].get('data','')),str(r['extra'].get('hora','')),r['id'])):
        x=g['extra']; status=x.get('status','Agendado')
        score=str(x.get('gols1',0))+' × '+str(x.get('gols2',0)) if status!='Agendado' else '×'
        schedule.append([x.get('fase','1ª Fase'),x.get('rodada',''),x.get('data',''),x.get('hora',''),x.get('local',''),g['nome'],score,x.get('adversario',''),status])
    rank=ranking_jogadores(c,cid)['jogadores']
    # Não publicar documentos, números de contato, nascimento, fotos de atletas ou dados privados.
    body='<a class="back" href="/publico">← Todas as competições</a><section class="hero"><span class="eyebrow">'+esc(cfg.get('modalidade','').upper())+' · '+esc(cfg.get('status'))+'</span><h1>'+esc(cfg.get('titulo'))+'</h1><p>'+esc(cfg.get('subtitulo'))+'</p><p>'+esc(cfg.get('descricao'))+'</p></section>'
    body+='<nav class="tabs"><a href="#classificacao">Classificação</a><a href="#jogos">Jogos</a><a href="#ranking">Artilharia</a><a href="#equipes">Equipes</a></nav>'
    body+='<section id="classificacao"><h2>Classificação</h2><div class="pills">'+phase_links+'</div>'+ (tables or '<p>Classificação por marcas não disponível neste portal.</p>')+'</section>'
    body+='<section id="jogos"><h2>Calendário e resultados</h2>'+table(['Fase','Rodada','Data','Hora','Local','Equipe A','Placar','Equipe B','Status'],schedule)+'</section>'
    body+='<section id="ranking"><h2>Artilharia e cartões</h2>'+table(['Atleta','Equipe','Gols','Jogos','Amarelos','Vermelhos'],[[r['nome'], r['equipe'],r['gols'],r['jogos'],r['amarelos'],r['vermelhos']] for r in rank])+'</section>'
    body+='<section id="equipes"><h2>Equipes</h2>'+table(['Equipe','Grupo'],[[r['nome'],r['extra'].get('grupo','')] for r in records(c,cid,'equipes')])+'</section>'
    sponsors=records(c,cid,'patrocinadores')
    if sponsors: body+='<section><h2>Apoios e patrocinadores</h2>'+table(['Nome'],[[r['nome']] for r in sponsors])+'</section>'
    if cfg.get('regras'):body+='<section><h2>Regulamento</h2><p class="preline">'+esc(cfg['regras'])+'</p></section>'
    if cfg.get('modalidade')=='atletismo':
        marks={}
        for r in records(c,cid,'resultado'):
            x=r['extra'];marks.setdefault((x.get('prova','Prova'),x.get('criterio','tempo'),x.get('unidade','')),[]).append((r['nome'],x.get('marca',0)))
        body+='<section><h2>Resultados por prova</h2>'+''.join('<h3>'+esc(prova)+'</h3>'+table(['Posição','Atleta / participante','Marca','Unidade'],[[i+1,n,v,u] for i,(n,v) in enumerate(sorted(values,key=lambda item:float(item[1]),reverse=crit=='distancia'))]) for (prova,crit,u),values in marks.items())+'</section>'

    from cnb_ops import public_extra
    body+=public_extra(c,cid,cfg)
    return 200,layout(cfg.get('titulo','Campeonato'),body,visual.get('logo'))

def report(c,cid,kind,pid=None):
    cfg=championship(c,cid)
    if not cfg:raise ValueError('Campeonato inexistente')
    title=cfg.get('titulo','Campeonato')
    if kind=='equipes':
        return title,'Equipes',['Equipe','Grupo','Técnico'],[[r['nome'],r['extra'].get('grupo',''),r['extra'].get('tecnico','')] for r in records(c,cid,'equipes')]
    if kind=='jogadores':
        return title,'Atletas',['Nome','Equipe','Camisa','Posição'],[[r['nome'],r['extra'].get('equipe',''),r['extra'].get('camisa',''),r['extra'].get('posicao','')] for r in records(c,cid,'jogadores')]
    if kind=='partidas':
        return title,'Partidas',['Fase','Rodada','Data','Hora','Local','Equipe A','Placar','Equipe B','Status'],[[x.get('fase',''),x.get('rodada',''),x.get('data',''),x.get('hora',''),x.get('local',''),r['nome'],str(x.get('gols1',0))+' x '+str(x.get('gols2',0)) if x.get('status')!='Agendado' else '—',x.get('adversario',''),x.get('status','')] for r in records(c,cid,'partidas') for x in [r['extra']]]
    if kind=='ranking':
        return title,'Ranking de atletas',['Nome','Equipe','Gols','Jogos','Amarelos','Vermelhos'],[[r[k] for k in ('nome','equipe','gols','jogos','amarelos','vermelhos')] for r in ranking_jogadores(c,cid)['jogadores']]
    if kind=='classificacao':
        all_rows=[]
        _,phases,_=sections(c,cid,cfg)
        for phase in phases:
            _,_,groups=sections(c,cid,cfg,phase)
            all_rows.extend([phase,g,r['nome'],r['j'],r['v'],r['e'],r['d'],r['pts'],r['gp']-r['gc']] for g,group in groups for r in group)
        return title,'Classificação',['Fase','Grupo','Equipe','J','V','E','D','P','Saldo'],all_rows
    if kind=='sumula':
        if not pid:raise ValueError('Selecione a partida')
        data=editor_get(c,{'cid':[str(cid)],'id':[str(pid)]})
        p=data['partida']; match=next(r for r in records(c,cid,'partidas') if r['id']==pid); x=match['extra']
        rows=[['Partida',p['nome']+' x '+p['adversario']],['Fase / rodada',str(p['fase'])+' / '+str(x.get('rodada',''))],['Data / hora',str(x.get('data',''))+' '+str(x.get('hora',''))],['Local',x.get('local','')],['Arbitragem',x.get('arbitro') or x.get('arbitragem') or '________________'],['Resultado',str(p['placar_a'])+' x '+str(p['placar_b']) if p['status']!='Agendado' else '___ x ___'],['Status',p['status']]]
        for team,players in data['elencos'].items():
            rows.append(['Equipe',team])
            for a in players:
                if not a.get('relacionado',True):continue
                rows.append(['Atleta',f"{a['numero']} - {a['nome']} | {a['situacao']} | Gols {a['gols']} | CA {a['amarelos']} | CV {a['vermelhos']}"])
        for ev in data['eventos']:
            rows.append(['Ocorrência',' | '.join(str(ev.get(k,'')) for k in ('tipo','equipe','jogador','minuto'))])
        rows.extend([['Observações','________________________________________________'],['Árbitro','________________________________________________'],['Responsável A','________________________________________________'],['Responsável B','________________________________________________']])
        return title,'Súmula da partida',['Campo','Informação'],rows
    raise ValueError('Relatório inválido')

def pdf(title,subtitle,headers,rows):
    # PDF 1.4 vetorial, paginado; fonte padrão WinAnsi.
    def literal(s):
        return b'('+str(s).encode('cp1252','replace').replace(b'\\',b'\\\\').replace(b'(',b'\\(').replace(b')',b'\\)').replace(b'\r',b' ').replace(b'\n',b' ')+b')'
    width=80
    lines=[]
    for row in rows:
        line=' | '.join(str(v or '') if v != 0 else '0' for v in row)
        lines.extend(textwrap.wrap(line,width=width,replace_whitespace=True) or [''])
    if not lines:lines=['Nenhum registro.']
    pages=[lines[i:i+42] for i in range(0,len(lines),42)]
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>']
    ids=[]
    for i,chunk in enumerate(pages,1):
        stream=b'0.06 0.12 0.24 rg 0 772 595 70 re f\n1 1 1 rg BT /F1 17 Tf 36 804 Td '+literal('CNBTV CAMPEONATOS — '+subtitle)+b' Tj ET\n0 0 0 rg\n'
        for y,s,font in [(752,title,12),(730,' | '.join(headers),9)]+[(710-15*j,s,9) for j,s in enumerate(chunk)]+[(35,f'Página {i}/{len(pages)}',9)]:
            stream+=b'BT /F1 '+str(font).encode()+b' Tf 36 '+str(y).encode()+b' Td '+literal(s)+b' Tj ET\n'
        pg=len(objects)+1; ids.append(pg)
        objects.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {pg+1} 0 R >>'.encode())
        objects.append(b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'endstream')
    objects[1]=f"<< /Type /Pages /Count {len(ids)} /Kids [{' '.join(str(i)+' 0 R' for i in ids)}] >>".encode()
    out=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'); offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(out)); out.extend(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    start=len(out);out.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for off in offsets[1:]:out.extend(f'{off:010d} 00000 n \n'.encode())
    out.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return bytes(out)

def office(title,subtitle,headers,rows,fmt):
    from xml.sax.saxutils import escape
    def xml(v):return escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(v if v is not None else '')))
    output=io.BytesIO()
    base='http://schemas.openxmlformats.org'
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        if fmt=='xlsx':
            main='xl/workbook.xml'; typ='spreadsheetml.sheet.main'; relationship='officeDocument'
            sheet=''.join('<row>'+''.join('<c t="inlineStr"><is><t xml:space="preserve">'+xml(x)+'</t></is></c>' for x in r)+'</row>' for r in [[title],[subtitle],headers]+rows)
            z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="{base}/spreadsheetml/2006/main"><sheetData>{sheet}</sheetData></worksheet>')
            z.writestr(main,f'<workbook xmlns="{base}/spreadsheetml/2006/main" xmlns:r="{base}/officeDocument/2006/relationships"><sheets><sheet name="Relatório" sheetId="1" r:id="rId1"/></sheets></workbook>')
            z.writestr('xl/_rels/workbook.xml.rels',f'<Relationships xmlns="{base}/package/2006/relationships"><Relationship Id="rId1" Type="{base}/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            extra='<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        else:
            main='word/document.xml';typ='wordprocessingml.document.main';extra=''
            def para(s):return '<w:p><w:r><w:t xml:space="preserve">'+xml(s)+'</w:t></w:r></w:p>'
            contents=para(title)+para(subtitle)+ '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr>'+''.join('<w:tr>'+''.join('<w:tc>'+para(x)+'</w:tc>' for x in r)+'</w:tr>' for r in [headers]+rows)+'</w:tbl>'
            z.writestr(main,f'<w:document xmlns:w="{base}/wordprocessingml/2006/main"><w:body>{contents}<w:sectPr/></w:body></w:document>')
        z.writestr('[Content_Types].xml',f'<Types xmlns="{base}/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/{main}" ContentType="application/vnd.openxmlformats-officedocument.{typ}+xml"/>{extra}</Types>')
        z.writestr('_rels/.rels',f'<Relationships xmlns="{base}/package/2006/relationships"><Relationship Id="rId1" Type="{base}/officeDocument/2006/relationships/officeDocument" Target="{main}"/></Relationships>')
    return output.getvalue()

def export(c,cid,kind,fmt,pid=None):
    title,subtitle,headers,rows=report(c,cid,kind,pid)
    if fmt=='pdf':return 'application/pdf',pdf(title,subtitle,headers,rows)
    if fmt in ('xlsx','docx'):
        mime='application/vnd.openxmlformats-officedocument.'+('spreadsheetml.sheet' if fmt=='xlsx' else 'wordprocessingml.document')
        return mime,office(title,subtitle,headers,rows,fmt)
    if fmt=='csv':
        out=io.StringIO();w=csv.writer(out,delimiter=';')
        def safe(v):
            s=str(v if v is not None else '')
            return "'"+s if s.lstrip().startswith(('=','+','-','@')) and not isinstance(v,(int,float)) else s
        w.writerow(headers);w.writerows([safe(v) for v in row] for row in rows)
        return 'text/csv; charset=utf-8',out.getvalue().encode('utf-8-sig')
    raise ValueError('Formato inválido')
