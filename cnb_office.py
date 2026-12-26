"""Editable CNB TV match sheets and athlete credentials from the live database."""
import csv
import io
from cnb_docs import data, players, meta, officials, complement, score, good_photo
from v5 import records

NAVY='102542'
BLUE='19476D'
RED='BF2443'
INK='152C46'
MUTED='51677D'
PALE='E9F1F8'
WHITE='FFFFFF'

def val(v):
    return '' if v is None else str(v)

def model(c,cid,kind,pid):
    if kind=='sumula':
        cfg,g,info=data(c,cid,pid); x=g['extra']; comp,notes=complement(x)
        teams={r['nome']:r['extra'] for r in records(c,cid,'equipes')}
        return dict(title=cfg.get('titulo',''), match=str(pid), a=g['nome'], b=x.get('adversario',''), score=score(g),
            metadata=meta(cfg,g), rosters=[(team,teams.get(team,{}).get('tecnico',''),[[r['numero'],r['nome'],r['situacao'],r['gols'],r['amarelos'],r['vermelhos']] for r in rows]) for team,rows in info['elencos'].items()],
            officials=officials(x), events=[[e.get('minuto',''),e.get('tipo',''),e.get('equipe',''),e.get('jogador','')] for e in info['eventos']],
            complement=list(zip(['Início real','Intervalo / parcial','Reinício','Final real','Prorrogação / pênaltis'],comp))+[('Faltas A',notes.get('faltas_a','')),('Faltas B',notes.get('faltas_b','')),('Observações',notes.get('observacoes',''))])
    if kind=='carteirinhas':
        cfg,rows=players(c,cid,pid)
        return dict(title=cfg.get('titulo',''), cards=[dict(nome=r['nome'],equipe=r['extra'].get('equipe',''),camisa=r['extra'].get('camisa',''),posicao=r['extra'].get('posicao',''),categoria=cfg.get('categoria',''),modalidade=cfg.get('modalidade',''),validade=cfg.get('termino') or 'Até o fim da competição',ident=f'{cid}-{r["id"]}',foto=r['extra'].get('foto','')) for r in rows])
    raise ValueError('Documento desconhecido')

ROSTER=['Nº','Atleta','Situação','G','CA','CV']
EVENTS=['Minuto','Ocorrência','Equipe','Atleta']
CARDS=['ID CNB','Atleta','Equipe','Camisa','Posição','Categoria','Modalidade','Competição','Validade']

def sections(m,kind):
    if kind=='sumula':
        yield 'Partida',['Campo','Informação'],m['metadata']+[('Equipe A',m['a']),('Equipe B',m['b']),('Placar',m['score'])]+m['complement']
        yield 'Elencos',['Equipe','Técnico']+ROSTER,[[team,coach]+r for team,coach,rows in m['rosters'] for r in (rows or [['']*6])]
        yield 'Ocorrências',EVENTS,m['events']
        yield 'Arbitragem',['Função','Responsável'],m['officials']
    else:
        yield 'Carteirinhas',CARDS,[[r['ident'],r['nome'],r['equipe'],r['camisa'],r['posicao'],r['categoria'],r['modalidade'],m['title'],r['validade']] for r in m['cards']]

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
        ws.append(['CNB TV | '+title.upper()]);ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(heads))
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
    s.page_width=Mm(297 if land else 210);s.page_height=Mm(210 if land else 297)
    s.top_margin=Mm(9 if land else 12);s.bottom_margin=Mm(10);s.left_margin=s.right_margin=Mm(11)
    normal=d.styles['Normal'];normal.font.name='Calibri';normal.font.size=Pt(9);normal.font.color.rgb=RGBColor.from_string(INK)
    normal.paragraph_format.space_after=Pt(1);normal.paragraph_format.space_before=Pt(0)
    normal.paragraph_format.line_spacing=1.02
    d.core_properties.title='CNB TV — '+('Súmula de partida' if land else 'Carteirinhas de atletas')
    d.core_properties.author='CNB TV'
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
        t=table(d,[39,236]);a,b=t.rows[0].cells;shade(a,NAVY);shade(b,BLUE)
        p=a.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if not image(p,visual.get('logo',''),32,13):put(p,'CNB TV',size=18,bold=True,color=WHITE)
        put(b.paragraphs[0],title,size=21,bold=True,color=WHITE)
        put(b.add_paragraph(),sub,size=9,color=WHITE)
        bar=table(d,[275]);shade(bar.cell(0,0),RED);trim(bar.cell(0,0));spacer()
    def grid(parent,widths,heads,rows,minimum=0):
        rows=list(rows)+[['']*len(heads) for _ in range(max(0,minimum-len(rows)))]
        t=table(parent,widths,1+len(rows));t.style='Table Grid'
        for i,row in enumerate([heads]+rows):
            t.rows[i].height=Mm(6.8 if len(heads)==6 else 6.3)
            t.rows[i].height_rule=WD_ROW_HEIGHT_RULE.AT_LEAST
            for j,v in enumerate(row):
                cell=t.cell(i,j);shade(cell,NAVY if i==0 else PALE if i%2 else WHITE)
                celltext(cell,v,size=8 if i==0 else 9,bold=i==0,color=WHITE if i==0 else INK,center=(len(heads)==6 and j!=1))
        return t
    def label(parent,t): 
        p=parent.add_paragraph();p.paragraph_format.space_before=Pt(4);put(p,t,11,True,BLUE)
    def signatures():
        spacer(after=24);t=table(d,[68.75]*4)
        for cell,label_ in zip(t.rows[0].cells,['Árbitro responsável','Representante A','Representante B','Mesário']):
            celltext(cell,'____________________________',size=9,center=True);put(cell.add_paragraph(),label_,size=8,color=MUTED,center=True)
    if land:
        rosters=m['rosters'];maxrows=max([len(r) for _,_,r in rosters] or [0]);batches=max(1,(maxrows+11)//12)
        for n in range(batches):
            if n:d.add_page_break()
            banner('SÚMULA DE PARTIDA',m['title']+'  |  Jogo '+m['match']+('  |  Continuação' if n else ''))
            t=table(d,[68.75]*4,2)
            for i,(k,v) in enumerate(m['metadata']):
                cell=t.cell(i//4,i%4);shade(cell,PALE);celltext(cell,k.upper(),size=7,bold=True,color=MUTED);put(cell.add_paragraph(),v or '—',size=10,bold=True)
            spacer();t=table(d,[108,59,108])
            for cell,v,color in zip(t.rows[0].cells,[m['a'],m['score'],m['b']],[BLUE,RED,BLUE]):
                shade(cell,color);celltext(cell,v,size=17,bold=True,color=WHITE,center=True)
            spacer();outer=table(d,[137.5,137.5])
            for i,(team,coach,rows) in enumerate(rosters[:2]):
                cell=outer.cell(0,i);celltext(cell,team,size=12,bold=True,color=BLUE)
                grid(cell,[10,65,24,10,10,10],ROSTER,rows[n*12:(n+1)*12],minimum=12 if n==0 else 0)
                p=cell.paragraphs[-1];put(p,'Técnico: '+val(coach),size=9,bold=True)
            spacer();put(d.add_paragraph(),'G: gols  |  CA: cartões amarelos  |  CV: cartões vermelhos',size=8,color=MUTED)
        ev=m['events'];batches=[ev[i:i+10] for i in range(0,len(ev),10)] or [[]]
        for idx,rows in enumerate(batches):
            d.add_page_break();banner('ARBITRAGEM E OCORRÊNCIAS',m['title']+'  |  Jogo '+m['match'])
            label(d,'Equipe de arbitragem e mesa')
            t=table(d,[55]*5)
            for cell,(k,v) in zip(t.rows[0].cells,m['officials']):
                shade(cell,PALE);celltext(cell,k.upper(),size=7,bold=True,color=MUTED);put(cell.add_paragraph(),v or '________________',size=9)
            label(d,'Histórico de ocorrências')
            grid(d,[24,65,80,106],EVENTS,rows,minimum=8)
            if idx==len(batches)-1:
                label(d,'Horários, parciais e faltas')
                t=table(d,[55]*5)
                for cell,(k,v) in zip(t.rows[0].cells,m['complement'][:5]):
                    shade(cell,PALE);celltext(cell,k,size=8,bold=True,color=MUTED);put(cell.add_paragraph(),v or '__________',size=9)
                put(d.add_paragraph(),'FALTAS A: '+val(m['complement'][5][1])+'    |    FALTAS B: '+val(m['complement'][6][1]),size=9,bold=True)
                label(d,'Observações do mesário')
                obs=val(m['complement'][7][1]);put(d.add_paragraph(),obs or '________________________________________________________________________________________',size=9)
                put(d.add_paragraph(),'________________________________________________________________________________________________________',size=8,color=MUTED)
                signatures()
        p=s.footer.paragraphs[0];put(p,'CNB TV  •  A TV que tem a sua cara!  |  Documento editável da organização',size=8,color=MUTED)
    else:
        def make_card(parent,r):
            # 85.6 mm total; native Word cells, physical card height approximately 54 mm.
            card=table(parent,[24,61.6],3);card.style='Table Grid'
            h=card.cell(0,0).merge(card.cell(0,1));shade(h,NAVY);h.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER;p=h.paragraphs[0]
            if not image(p,visual.get('logo',''),20,8):put(p,'CNB TV',13,True,WHITE)
            put(p,'   |   CREDENCIAL DE ATLETA',8,True,WHITE)
            photo,info=card.rows[1].cells;shade(photo,PALE)
            p=photo.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            if not image(p,r['foto'],19,28):put(p,'\nFOTO\n',10,True,MUTED)
            put(info.paragraphs[0],m['title'],8,True,MUTED);put(info.add_paragraph(),r['nome'],12,True,INK)
            put(info.add_paragraph(),r['equipe'],10,True,RED);put(info.add_paragraph(),(r['categoria'] or r['modalidade'])+'  |  Nº '+val(r['camisa']),8)
            put(info.add_paragraph(),r['posicao'],8)
            for k,hgt in enumerate((9,36,9)):
                card.rows[k].height=Mm(hgt)
                card.rows[k].height_rule=WD_ROW_HEIGHT_RULE.AT_LEAST
            photo.vertical_alignment=info.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            # red accent beneath the navy brand header
            tcPr=h._tc.get_or_add_tcPr();border=OxmlElement('w:tcBorders');bottom=OxmlElement('w:bottom');bottom.set(qn('w:val'),'single');bottom.set(qn('w:sz'),'20');bottom.set(qn('w:color'),RED);border.append(bottom);tcPr.append(border)
            f=card.cell(2,0).merge(card.cell(2,1));shade(f,BLUE)
            celltext(f,'ID CNB '+r['ident']+'  |  Val.: '+val(r['validade']),size=7,bold=True,color=WHITE)
            trim(parent)
        cards=m['cards']
        for start in range(0,max(1,len(cards)),8):
            if start:d.add_page_break()
            put(d.add_paragraph(),'CNB TV  |  CARTEIRINHAS DE ATLETAS',18,True,BLUE);put(d.add_paragraph(),m['title'],10,color=MUTED);spacer()
            if not cards:put(d.add_paragraph(),'Nenhum atleta cadastrado.');break
            chunk=cards[start:start+8]
            for k in range(0,len(chunk),2):
                t=table(d,[89,89])
                for j,r in enumerate(chunk[k:k+2]):
                    p=t.cell(0,j).paragraphs[0];p.paragraph_format.line_spacing=Pt(1);put(p,' ',1)
                    make_card(t.cell(0,j),r)
                spacer(after=3)
        p=s.footer.paragraphs[0];put(p,'CNB TV  •  Credenciais esportivas  |  Impressão em tamanho real (100%)',size=8,color=MUTED)
    b=io.BytesIO();d.save(b);return b.getvalue()

def export(c,cid,kind,pid,fmt,visual,load_image):
    m=model(c,cid,kind,pid)
    if fmt=='docx':return 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',docx_doc(m,kind,visual,load_image)
    if fmt=='xlsx':return 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',xlsx_doc(m,kind)
    if fmt=='csv':return 'text/csv; charset=utf-8',csv_doc(m,kind)
    raise ValueError('Formato inválido. Use PDF, DOCX, XLSX ou CSV.')
