"""Editable CNB TV match sheets and athlete credentials from the live database."""
import csv
import io
from cnb_docs import data, players, meta, officials, complement, score, good_photo
from v5 import records

NAVY='344454'
BLUE='415667'
RED='647787'
INK='202B34'
MUTED='51677D'
PALE='EFF2F4'
WHITE='FFFFFF'

def val(v):
    return '' if v is None else str(v)

# These forms are issued by each competition/team, not by the software vendor.
CHRONO_FIELDS=[
    ('entrada_a_1','Entrada mandante — 1º período','time'),('atraso_a_1','Atraso mandante — 1º período','text'),
    ('entrada_b_1','Entrada visitante — 1º período','time'),('atraso_b_1','Atraso visitante — 1º período','text'),
    ('atraso_inicio_1','Atraso início — 1º período','text'),('termino_1','Término 1º período','time'),('acrescimo_1','Acréscimos 1º período','text'),
    ('entrada_a_2','Entrada mandante — 2º período','time'),('atraso_a_2','Atraso mandante — 2º período','text'),
    ('entrada_b_2','Entrada visitante — 2º período','time'),('atraso_b_2','Atraso visitante — 2º período','text'),
    ('atraso_inicio_2','Atraso início — 2º período','text'),('acrescimo_2','Acréscimos 2º período','text')]
import re
def color(s,default):
    return s.upper().lstrip('#') if isinstance(s,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',s) else default
def contrast(hexcolor):
    r,g,b=(int(hexcolor[i:i+2],16) for i in (0,2,4))
    return '17212A' if (299*r+587*g+114*b)/1000>155 else 'FFFFFF'
def date_br(v):
    from datetime import date
    try:return date.fromisoformat(v).strftime('%d/%m/%Y')
    except (TypeError,ValueError):return val(v)
def team_style(extra):
    return dict(primary=color(extra.get('cor_primaria'),'344454'), secondary=color(extra.get('cor_secundaria'),'AEBBC5'),escudo=extra.get('escudo',''))
def period(e):
    p=e.get('periodo')
    if p is None:return ''
    return {0:'1º',1:'2º',2:'Intervalo',3:'Prorrogação',4:'Pênaltis'}.get(p,val(p))
def model(c,cid,kind,pid):
    teams={r['nome']:r['extra'] for r in records(c,cid,'equipes')}
    if kind=='sumula':
        cfg,g,info=data(c,cid,pid); x=g['extra']; comp,notes=complement(x)
        lookup={r['id']:r['numero'] for rows in info['elencos'].values() for r in rows}
        def group_events():
            groups={k:[] for k in ('gol','amarelo','vermelho','substituicao','outros')}
            for e in info['eventos']:
                k=e.get('tipo','');t=val(e.get('minuto'));p=period(e)
                n=lookup.get(e.get('jogador_id'),'')
                row=[t,p,n,e.get('jogador',''),e.get('equipe','')]
                if k=='gol':groups[k].append(row[:3]+['Contra' if e.get('contra') else 'Normal']+row[3:])
                elif k=='amarelo':
                    groups[k].append(row)
                    if e.get('segundo_amarelo'):groups['vermelho'].append(row[:3]+[val(row[3])+' (2º amarelo)',row[4]])
                elif k=='vermelho':groups[k].append(row)
                elif k=='substituicao':groups[k].append([t,p,e.get('equipe',''),e.get('numero_entra',''),e.get('entra',''),e.get('numero_sai',''),e.get('sai','')])
                else:groups['outros'].append([t,p,'Falta' if k=='falta' else k,e.get('equipe',''),e.get('jogador','')])
            return groups
        chronology=[
          ('Entrada mandante',notes.get('entrada_a_1',''),notes.get('atraso_a_1',''),notes.get('entrada_a_2',''),notes.get('atraso_a_2','')),
          ('Entrada visitante',notes.get('entrada_b_1',''),notes.get('atraso_b_1',''),notes.get('entrada_b_2',''),notes.get('atraso_b_2','')),
          ('Início',comp[0],notes.get('atraso_inicio_1',''),comp[2],notes.get('atraso_inicio_2','')),
          ('Término',notes.get('termino_1',''),notes.get('acrescimo_1',''),comp[3],notes.get('acrescimo_2',''))]
        rosters=[(team,teams.get(team,{}).get('tecnico',''),[[r['numero'],r['nome'],r['situacao'],r['gols'],r['amarelos'],r['vermelhos'],''] for r in rows if r.get('relacionado',True)]) for team,rows in info['elencos'].items()]
        staff=[]
        for r in records(c,cid,'equipe_tecnica'):
            ex=r['extra'];team=ex.get('equipe','')
            if team in info['elencos']:staff.append([team,ex.get('funcao',''),r['nome']])
        return dict(title=cfg.get('titulo',''),logo=cfg.get('logo',''),match=str(pid),a=g['nome'],b=x.get('adversario',''),score=score(g),
            metadata=meta(cfg,g),rosters=rosters,team_styles={t:team_style(teams.get(t,{})) for t in info['elencos']},
            officials=officials(x),chronology=chronology,groups=group_events(),staff=staff,
            complement=list(zip(['Início real','Intervalo / parcial','Reinício','Final real','Prorrogação / pênaltis'],comp))+[('Faltas A',notes.get('faltas_a') or sum(1 for e in info['eventos'] if e.get('tipo')=='falta' and e.get('equipe')==g['nome'])),('Faltas B',notes.get('faltas_b') or sum(1 for e in info['eventos'] if e.get('tipo')=='falta' and e.get('equipe')==x.get('adversario'))),('Observações',notes.get('observacoes',''))])
    if kind=='carteirinhas':
        cfg,rows=players(c,cid,pid)
        return dict(title=cfg.get('titulo',''),logo=cfg.get('logo',''),cards=[dict(nome=r['nome'],equipe=r['extra'].get('equipe',''),camisa=r['extra'].get('camisa',''),posicao=r['extra'].get('posicao',''),categoria=cfg.get('categoria',''),modalidade=cfg.get('modalidade',''),validade=date_br(cfg.get('termino') or 'Até o fim da competição'),ident=f'{cid}-{r["id"]}',foto=r['extra'].get('foto',''),nascimento=date_br(r['extra'].get('nascimento','')),**team_style(teams.get(r['extra'].get('equipe',''),{}))) for r in rows])
    raise ValueError('Documento desconhecido')
ROSTER=['Nº','Atleta','Situação','G','CA','CV','Assinatura']
CHRONO=['Cronologia','1º período: hora','Atraso/acréscimo','2º período: hora','Atraso/acréscimo']
EVENT_GROUPS=[
 ('gol','Gols',['Tempo','Período','Nº','Tipo','Atleta','Equipe']),
 ('amarelo','Cartões amarelos',['Tempo','Período','Nº','Atleta','Equipe']),
 ('vermelho','Cartões vermelhos',['Tempo','Período','Nº','Atleta','Equipe']),
 ('substituicao','Substituições',['Tempo','Período','Equipe','Nº','Entrou','Nº','Saiu']),
 ('outros','Outras ocorrências',['Tempo','Período','Tipo','Equipe','Atleta'])]
CARDS=['Registro','Atleta','Equipe','Nascimento','Camisa','Posição','Categoria','Modalidade','Competição','Validade']
def sections(m,kind):
    if kind=='sumula':
        yield 'Partida',['Campo','Informação'],m['metadata']+[('Equipe A',m['a']),('Equipe B',m['b']),('Placar',m['score'])]+m['complement']
        yield 'Cronologia',CHRONO,m['chronology']
        yield 'Elencos',['Equipe','Técnico']+ROSTER,[[team,coach]+r for team,coach,rows in m['rosters'] for r in (rows or [['']*7])]
        yield 'Equipe técnica',['Equipe','Função','Nome'],[[t,'Técnico',coach] for t,coach,_ in m['rosters']]+m['staff']
        for k,title,headers in EVENT_GROUPS:yield title,headers,m['groups'][k]
        yield 'Arbitragem',['Função','Responsável'],m['officials']
    else:
        yield 'Carteirinhas',CARDS,[[r['ident'],r['nome'],r['equipe'],r['nascimento'],r['camisa'],r['posicao'],r['categoria'],r['modalidade'],m['title'],r['validade']] for r in m['cards']]

def csv_doc(m,kind):
    s=io.StringIO();w=csv.writer(s,delimiter=';')
    def safe(x):
        v=val(x)
        return "'"+v if v.lstrip().startswith(('=','+','-','@')) else v
    for title,heads,rows in sections(m,kind):
        w.writerow([title]);w.writerow(heads)
        w.writerows([[safe(x) for x in row] for row in rows]);w.writerow([])
    return s.getvalue().encode('utf-8-sig')

def xlsx_doc(m,kind):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font,PatternFill,Alignment
        from openpyxl.utils import get_column_letter
    except ImportError as e:raise ValueError('Instale as dependências para exportar Excel.') from e
    wb=Workbook();wb.remove(wb.active)
    for title,heads,rows in sections(m,kind):
        ws=wb.create_sheet(title);ws.sheet_view.showGridLines=False
        ws.append([m['title']+' | '+title.upper()]);ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(heads))
        ws.append(heads);ws.row_dimensions[1].height=28;ws.row_dimensions[2].height=23
        for row in rows:
            ws.append([v if isinstance(v,(int,float)) and not isinstance(v,bool) else val(v) for v in row])
            for cell in ws[ws.max_row]:
                if isinstance(cell.value,str):cell.data_type='s'
        for n,row in enumerate(ws.iter_rows(),1):
            for cell in row:
                color=NAVY if n==1 else RED if n==2 else PALE if n%2==1 else WHITE
                cell.fill=PatternFill('solid',fgColor=color)
                cell.font=Font(name='Calibri',size=14 if n==1 else 11,bold=n<=2,color=WHITE if n<=2 else INK)
                cell.alignment=Alignment(vertical='center',wrap_text=True)
            if n>2:ws.row_dimensions[n].height=max(24,min(180,14*max(1,max((len(val(c.value))//55+val(c.value).count('\n')+1 for c in row),default=1))))
        for i,h in enumerate(heads,1):
            longest=max([len(h)]+[len(val(r[i-1])) for r in rows])
            ws.column_dimensions[get_column_letter(i)].width=max(12,min(70,longest+4))
        ws.freeze_panes='A3';ws.auto_filter.ref=f'A2:{get_column_letter(len(heads))}{max(2,ws.max_row)}'
        ws.sheet_properties.pageSetUpPr.fitToPage=True;ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A4;ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0;ws.print_title_rows='1:2'
    b=io.BytesIO();wb.save(b);return b.getvalue()

def docx_doc(m,kind,visual,load_image):
    try:
        from docx import Document
        from docx.shared import Mm,Pt,RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT,WD_ROW_HEIGHT_RULE
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
    except ImportError as e:raise ValueError('Instale as dependências para exportar Word.') from e
    d=Document();s=d.sections[0];land=kind=='sumula'
    s.page_width=Mm(210);s.page_height=Mm(297)
    s.top_margin=Mm(9 if land else 12);s.bottom_margin=Mm(10);s.left_margin=s.right_margin=Mm(11)
    normal=d.styles['Normal'];normal.font.name='Calibri';normal.font.size=Pt(9);normal.font.color.rgb=RGBColor.from_string(INK)
    normal.paragraph_format.space_after=Pt(1);normal.paragraph_format.space_before=Pt(0)
    normal.paragraph_format.line_spacing=1.02
    d.core_properties.title=m['title']+' — '+('Súmula de partida' if land else 'Carteirinhas de atletas')
    d.core_properties.author=m['title']
    def shade(cell,color):
        tcPr=cell._tc.get_or_add_tcPr();sh=OxmlElement('w:shd');sh.set(qn('w:fill'),color);tcPr.append(sh)
    def put(p,t,size=9,bold=False,color=INK,center=False):
        if center:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        r=p.add_run(val(t));r.bold=bold;r.font.name='Calibri';r.font.size=Pt(size);r.font.color.rgb=RGBColor.from_string(color)
        return r
    def celltext(cell,t,**kw):
        p=cell.paragraphs[0];p.clear();put(p,t,**kw);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        return p
    def table(parent,widths,rows=1):
        t=parent.add_table(rows=rows,cols=len(widths)) if parent is d else parent.add_table(rows=rows,cols=len(widths))
        t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
        for col,w in zip(t.columns,widths):col.width=Mm(w)
        for row in t.rows:
            for cell,w in zip(row.cells,widths):cell.width=Mm(w)
            prop=row._tr.get_or_add_trPr();e=OxmlElement('w:cantSplit');prop.append(e)
        return t
    def spacer(parent=d,after=3):
        p=parent.add_paragraph();p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=Pt(after);put(p,' ',size=1)
    def trim(parent):
        # required paragraph after a nested table; minimize it
        p=parent.paragraphs[-1];p.paragraph_format.line_spacing=Pt(1);p.paragraph_format.space_after=Pt(0);put(p,' ',size=1)
    def image(p,url,width,maxheight):
        raw=load_image(url) if good_photo(url) else None
        if raw:
            try:
                from PIL import Image
                im=Image.open(io.BytesIO(raw));im.thumbnail((600,600));b=io.BytesIO();im.convert('RGBA').save(b,format='PNG');b.seek(0)
                w=min(width,maxheight*im.width/im.height);p.add_run().add_picture(b,width=Mm(w));return True
            except Exception:pass
        return False
    def banner(title,sub):
        t=table(d,[25,163]);a,b=t.rows[0].cells;shade(a,PALE);shade(b,NAVY)
        p=a.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if not image(p,m.get('logo',''),19,15):put(p,'JOGO '+m.get('match',''),8,True,MUTED,True)
        put(b.paragraphs[0],title,size=17,bold=True,color=WHITE)
        put(b.add_paragraph(),sub,size=9,color=WHITE);spacer(after=4)
    def grid(parent,widths,heads,rows,minimum=0,ht=5.8):
        rows=list(rows)+[['']*len(heads) for _ in range(max(0,minimum-len(rows)))]
        t=table(parent,widths,1+len(rows));t.style='Table Grid'
        th=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(th)
        for i,row in enumerate([heads]+rows):
            t.rows[i].height=Mm(ht);t.rows[i].height_rule=WD_ROW_HEIGHT_RULE.AT_LEAST
            for j,v in enumerate(row):
                cell=t.cell(i,j);shade(cell,NAVY if i==0 else PALE if i%2 else WHITE)
                celltext(cell,v,size=7.5 if i==0 else 8,bold=i==0,color=WHITE if i==0 else INK)
        return t
    def label(parent,t):
        p=parent.add_paragraph();p.paragraph_format.space_before=Pt(5);put(p,t,11,True,BLUE)
        p.paragraph_format.keep_with_next=True
    def signatures():
        spacer(after=44);t=table(d,[47]*4)
        for cell,label_ in zip(t.rows[0].cells,['Árbitro responsável','Representante A','Representante B','Mesário']):
            celltext(cell,'____________________',size=8,center=True);put(cell.add_paragraph(),label_,size=7,color=MUTED,center=True)
    if land:
        rosters=m['rosters'];maxrows=max([len(r) for _,_,r in rosters] or [0]);batches=max(1,(maxrows+15)//16)
        for n in range(batches):
            if n:d.add_page_break()
            banner('SÚMULA DE PARTIDA',m['title']+' | Jogo '+m['match']+(' | Continuação' if n else ''))
            t=table(d,[94]*2,4)
            for i,(k,v) in enumerate(m['metadata']):
                cell=t.cell(i//2,i%2);shade(cell,PALE);celltext(cell,k.upper(),size=7,bold=True,color=MUTED);put(cell.add_paragraph(),v or '—',size=9,bold=True)
            spacer();t=table(d,[76,36,76])
            for i,(cell,v) in enumerate(zip(t.rows[0].cells,[m['a'],m['score'],m['b']])):
                style=m['team_styles'].get(v,{})
                bg=style.get('primary',NAVY);shade(cell,bg)
                pp=cell.paragraphs[0];pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
                if i!=1 and image(pp,style.get('escudo',''),9,9):put(pp,' ',7)
                put(pp,v,12,True,contrast(bg),True)
            if n==0:
                label(d,'ARBITRAGEM E MESA')
                grid(d,[62,126],['Função','Responsável'],m['officials'],ht=4.8)
                label(d,'CRONOLOGIA DA PARTIDA')
                grid(d,[42,31,41,31,43],CHRONO,m['chronology'],ht=5.4)
                put(d.add_paragraph(),'Parcial: '+val(m['complement'][1][1])+'    |    Resultado final: '+m['score'],9,True)
            label(d,'RELAÇÃO DE JOGADORES')
            outer=table(d,[94,94])
            for i,(team,coach,rows) in enumerate(rosters[:2]):
                cell=outer.cell(0,i);celltext(cell,team,size=10,bold=True,color=INK)
                # compact print roster, with blank space for each athlete signature
                selected=rows[n*16:(n+1)*16]
                grid(cell,[8,38,14,27],['Nº','Nome completo','Sit.','Assinatura'],[[r[0],r[1],r[2],r[6]] for r in selected],minimum=12 if n==0 else 0,ht=5.6)
                put(cell.paragraphs[-1],'Técnico: '+val(coach),size=8,bold=True)
        d.add_page_break();banner('REGISTRO DA PARTIDA',m['title']+' | Jogo '+m['match'])
        label(d,'EQUIPE TÉCNICA')
        grid(d,[61,35,92],['Equipe','Função','Nome'],[[t,'Técnico',coach] for t,coach,_ in rosters]+m['staff'],ht=5.4)
        for k,title,heads in EVENT_GROUPS:
            rows=m['groups'][k]
            if k=='outros' and not rows:continue
            label(d,title.upper())
            widths={'gol':[19,17,12,23,68,49],'amarelo':[20,17,12,83,56],'vermelho':[20,17,12,83,56],'substituicao':[18,17,40,10,45,10,48],'outros':[20,17,34,45,72]}[k]
            grid(d,widths,heads,rows,minimum=2,ht=5.4)
        # preserve recorded totals even when direct score events are not attributed.
        label(d,'RESUMO E OBSERVAÇÕES')
        put(d.add_paragraph(),'Faltas A: '+val(m['complement'][5][1])+'  |  Faltas B: '+val(m['complement'][6][1])+'  |  Extra/pênaltis: '+val(m['complement'][4][1]),8,True)
        put(d.add_paragraph(),val(m['complement'][7][1]) or '________________________________________________________________________________',9)
        spacer(after=4);signatures()
    else:
        def make_card(parent,r):
            card=table(parent,[24,61.6],3);card.style='Table Grid'
            h=card.cell(0,0).merge(card.cell(0,1));shade(h,r['primary']);h.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=h.paragraphs[0]
            if image(p,r['escudo'],12,10):put(p,'  ',8)
            put(p,r['equipe'] or 'Equipe não definida',12,True,contrast(r['primary']))
            put(h.add_paragraph(),'CARTEIRA DE ATLETA',7,True,contrast(r['primary']))
            photo,info=card.rows[1].cells;shade(photo,PALE);p=photo.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            if not image(p,r['foto'],19,27):put(p,'FOTO',9,True,MUTED)
            photo.vertical_alignment=info.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            put(info.paragraphs[0],'NOME DO ATLETA',7,True,MUTED);put(info.add_paragraph(),r['nome'],11,True)
            put(info.add_paragraph(),'Nasc.: '+val(r['nascimento'])+'  |  Nº '+val(r['camisa']),8)
            put(info.add_paragraph(),(r['categoria'] or r['modalidade'])+'  |  '+val(r['posicao']),8)
            put(info.add_paragraph(),m['title'],7,color=MUTED)
            f=card.cell(2,0).merge(card.cell(2,1));shade(f,r['secondary']);celltext(f,'Registro '+r['ident']+'  |  Val.: '+val(r['validade']),size=7,bold=True,color=contrast(r['secondary']))
            for k,hgt in enumerate((12,33,9)):
                card.rows[k].height=Mm(hgt);card.rows[k].height_rule=WD_ROW_HEIGHT_RULE.AT_LEAST
            trim(parent)
        cards=m['cards']
        for start in range(0,max(1,len(cards)),8):
            if start:d.add_page_break()
            put(d.add_paragraph(),m['title'],14,True,BLUE);put(d.add_paragraph(),'Carteirinhas de atletas',10,color=MUTED);spacer()
            if not cards:put(d.add_paragraph(),'Nenhum atleta cadastrado.');break
            chunk=cards[start:start+8]
            for k in range(0,len(chunk),2):
                t=table(d,[89,89])
                for j,r in enumerate(chunk[k:k+2]):
                    p=t.cell(0,j).paragraphs[0];p.paragraph_format.line_spacing=Pt(1);put(p,' ',1)
                    make_card(t.cell(0,j),r)
                spacer(after=3)
    b=io.BytesIO();d.save(b);return b.getvalue()

def export(c,cid,kind,pid,fmt,visual,load_image):
    m=model(c,cid,kind,pid)
    if fmt=='docx':return 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',docx_doc(m,kind,visual,load_image)
    if fmt=='xlsx':return 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',xlsx_doc(m,kind)
    if fmt=='csv':return 'text/csv; charset=utf-8',csv_doc(m,kind)
    raise ValueError('Formato inválido. Use PDF, DOCX, XLSX ou CSV.')
