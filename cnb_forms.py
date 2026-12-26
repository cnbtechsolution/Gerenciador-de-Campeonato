"""Competition-issued print forms. The software's brand stays outside documents."""
import io
from xml.sax.saxutils import escape
from cnb_office import model,CHRONO,EVENT_GROUPS,contrast,val
from cnb_docs import good_photo
from cnb_ops import page_shell
from v5 import esc,table

def image_html(url,cls,alt):
    return f'<img class="{cls}" src="{esc(url)}" alt="{esc(alt)}">' if good_photo(url) else ''
def html_doc(c,cid,kind,pid,visual):
    m=model(c,cid,kind,pid);endpoint=f'/api/central/documento?cid={cid}&tipo={kind}&id={pid}'
    body='<div class="print-actions"><a class="op-link" href="/central?cid='+str(cid)+'&aba=documentos">← Documentos</a><button class="op-button" data-print>Imprimir / salvar PDF</button>'+''.join(f'<a class="op-link" href="{endpoint}&formato={ext}">{label}</a>' for ext,label in [('pdf','PDF'),('docx','Word (DOCX)'),('xlsx','Excel (XLSX)'),('csv','CSV')])+'</div>'
    if kind=='sumula':
        body+='<article class="doc-sheet"><header class="form-title">'+image_html(m['logo'],'form-logo','Escudo da competição')+'<div><h1>Súmula de partida</h1><p>'+esc(m['title'])+' · Jogo '+esc(m['match'])+'</p></div></header>'
        body+='<div class="doc-meta">'+''.join('<div><small>'+esc(k)+'</small><strong>'+esc(v or '—')+'</strong></div>' for k,v in m['metadata'])+'</div><div class="form-score">'
        for team in (m['a'],m['score'],m['b']):
            sty=m['team_styles'].get(team,{});bg=sty.get('primary','344454')
            body+=f'<div style="background:#{bg};color:#{contrast(bg)}">'+image_html(sty.get('escudo',''),'form-escudo','Escudo')+esc(team)+'</div>'
        body+='</div><h2>Arbitragem e mesa</h2>'+table(['Função','Responsável'],m['officials'])+'<h2>Cronologia da partida</h2>'+table(CHRONO,m['chronology'])+'<p>Parcial: '+esc(m['complement'][1][1])+' | Resultado final: '+esc(m['score'])+'</p><h2>Relação de jogadores</h2><div class="doc-rosters">'
        for team,coach,rows in m['rosters']:
            rr=[[r[0],r[1],r[2],r[6]] for r in rows];rr += [['']*4 for _ in range(max(0,12-len(rr)))]
            body+='<section><h2>'+esc(team)+'</h2>'+table(['Nº','Nome completo','Sit.','Assinatura'],rr)+'</section>'
        body+='</div><h2>Equipe técnica</h2>'+table(['Equipe','Função','Nome'],[[t,'Técnico',coach] for t,coach,_ in m['rosters']]+m['staff'])
        for k,title,heads in EVENT_GROUPS:
            rr=m['groups'][k]
            if k=='outros' and not rr:continue
            body+='<h2>'+esc(title)+'</h2>'+table(heads,rr+[['']*len(heads) for _ in range(max(0,2-len(rr)))])
        body+='<h2>Resumo e observações</h2><p>Faltas A: '+esc(m['complement'][5][1])+' · Faltas B: '+esc(m['complement'][6][1])+' · Extra/pênaltis: '+esc(m['complement'][4][1])+'</p><p class="preline">'+esc(m['complement'][7][1])+'</p><div class="doc-lines"></div><div class="doc-signatures">'+''.join('<span>'+esc(k)+'</span>' for k in ('Árbitro responsável','Representante A','Representante B','Mesário'))+'</div></article>'
    else:
        body+='<div class="id-grid">'
        for r in m['cards']:
            color=r['primary'];accent=r['secondary']
            body+=f'<article class="id-card" style="--team-primary:#{color};--team-secondary:#{accent};--team-ink:#{contrast(color)};--team-accent-ink:#{contrast(accent)}"><header class="team-card-head">'+image_html(r['escudo'],'team-escudo','Escudo da equipe')+'<div><strong>'+esc(r['equipe'] or 'Equipe não definida')+'</strong><span>CARTEIRA DE ATLETA</span></div></header><div class="id-content"><div class="id-photo">'+(image_html(r['foto'],'player-photo','Foto do atleta') or '<div class="id-photo-placeholder">FOTO</div>')+'</div><div><small>NOME DO ATLETA</small><b>'+esc(r['nome'])+'</b><span>Nasc.: '+esc(r['nascimento'])+' · Nº '+esc(r['camisa'])+'</span><span>'+esc(r['categoria'] or r['modalidade'])+' · '+esc(r['posicao'])+'</span><small>'+esc(m['title'])+'</small></div></div><footer>Registro '+esc(r['ident'])+' · Val.: '+esc(r['validade'])+'</footer></article>'
        body+='</div>'
        if not m['cards']:body+='<p>Nenhum atleta cadastrado.</p>'
    return page_shell('Súmula' if kind=='sumula' else 'Carteirinhas',body,visual.get('logo')).replace('</head>','<link rel="stylesheet" href="/assets/docs.css"></head>')

def pdf_doc(c,cid,kind,pid,visual,load_image):
    try:
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor,white
        from reportlab.lib.utils import ImageReader
        from reportlab.platypus import SimpleDocTemplate,Table,TableStyle,Paragraph,Spacer,PageBreak,Image
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_CENTER,TA_LEFT
    except ImportError as e:raise ValueError('Instale as dependências para exportar PDF.') from e
    m=model(c,cid,kind,pid);buf=io.BytesIO()
    gray=HexColor('#344454');ink=HexColor('#202B34');line=HexColor('#AEBBC5');pale=HexColor('#EFF2F4')
    def raw_image(url):
        if not good_photo(url):return None
        try:return load_image(url)
        except (OSError,ValueError):return None
    if kind=='sumula':
        story=[];width=190*mm
        normal=ParagraphStyle('Form',fontName='Helvetica',fontSize=8,leading=9.5,textColor=ink)
        small=ParagraphStyle('Compact',parent=normal,fontSize=7.1,leading=8.2)
        headerstyle=ParagraphStyle('Header',parent=small,fontName='Helvetica-Bold',textColor=white)
        title=ParagraphStyle('Title',parent=normal,fontName='Helvetica-Bold',fontSize=16,leading=18)
        label=ParagraphStyle('Label',parent=normal,fontName='Helvetica-Bold',fontSize=10,leading=12,spaceBefore=6,spaceAfter=3,keepWithNext=True)
        def par(v,style=normal):
            return Paragraph(escape(val(v)).replace('\n','<br/>') or '&#160;',style)
        def picture(url,w,h):
            raw=raw_image(url)
            if raw:
                try:
                    im=Image(io.BytesIO(raw));scale=min(w/im.imageWidth,h/im.imageHeight);im.drawWidth=im.imageWidth*scale;im.drawHeight=im.imageHeight*scale;return im
                except Exception:pass
            return ''
        def grid(heads,rows,widths,minimum=0,tight=False):
            rr=list(rows)+[['']*len(heads) for _ in range(max(0,minimum-len(rows)))]
            items=[[par(x,headerstyle) for x in heads]]+[[par(x,small if tight else normal) for x in r] for r in rr]
            t=Table(items,colWidths=[x*mm for x in widths],repeatRows=1,hAlign='LEFT',minRowHeights=[5.6*mm]*len(items))
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),gray),('GRID',(0,0),(-1,-1),.35,line),('ROWBACKGROUNDS',(0,1),(-1,-1),[white,pale]),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3),('TOPPADDING',(0,0),(-1,-1),2 if tight else 3),('BOTTOMPADDING',(0,0),(-1,-1),2 if tight else 3)]))
            return t
        def banner(t):
            tab=Table([[picture(m['logo'],20*mm,15*mm),[par(t,title),par(m['title']+' | Jogo '+m['match'])]]],colWidths=[25*mm,165*mm]);tab.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'MIDDLE'),('BACKGROUND',(0,0),(-1,-1),pale),('BOTTOMPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6)]));story.extend([tab,Spacer(1,4)])
        def section(t):story.append(par(t.upper(),label))
        roster=m['rosters'];nmax=max([len(r) for _,_,r in roster] or [0]);chunks=max(1,(nmax+15)//16)
        for n in range(chunks):
            if n:story.append(PageBreak())
            banner('SÚMULA DE PARTIDA'+(' — CONTINUAÇÃO' if n else ''))
            if not n:
                rows=[[par(m['metadata'][i][0]+': '+val(m['metadata'][i][1]),small),par(m['metadata'][i+1][0]+': '+val(m['metadata'][i+1][1]),small)] for i in range(0,8,2)]
                mt=Table(rows,colWidths=[95*mm]*2);mt.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.35,line),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2)]));story.append(mt)
                scorecells=[]
                for team in (m['a'],m['score'],m['b']):
                    style=m['team_styles'].get(team,{});bg=style.get('primary','344454')
                    st=ParagraphStyle('Score',parent=normal,fontSize=11,leading=13,fontName='Helvetica-Bold',alignment=TA_CENTER,textColor=HexColor('#'+contrast(bg)))
                    scorecells.append((([picture(style.get('escudo',''),9*mm,9*mm)] if style.get('escudo') else [])+[par(team,st)],HexColor('#'+bg)))
                t=Table([[x[0] for x in scorecells]],colWidths=[76*mm,38*mm,76*mm]);t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'MIDDLE'),('ALIGN',(0,0),(-1,-1),'CENTER')]+[('BACKGROUND',(i,0),(i,0),x[1]) for i,x in enumerate(scorecells)]));story.extend([Spacer(1,4),t])
                section('Arbitragem e mesa');story.append(grid(['Função','Responsável'],m['officials'],[62,128],tight=True))
                section('Cronologia da partida');story.append(grid(CHRONO,m['chronology'],[40,32,43,32,43],tight=True))
                story.append(par('Parcial: '+val(m['complement'][1][1])+' | Resultado final: '+m['score']))
            section('Relação de jogadores')
            pair=[]
            for team,coach,rows in roster[:2]:
                rr=[[r[0],r[1],r[2],r[6]] for r in rows[n*16:(n+1)*16]]
                pair.append([par(team,label),grid(['Nº','Nome completo','Sit.','Assinatura'],rr,[9,37,15,30],minimum=12 if n==0 else 0,tight=True),par('Técnico: '+val(coach),small)])
            while len(pair)<2:pair.append('')
            t=Table([pair],colWidths=[95*mm]*2,hAlign='LEFT');t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),1),('RIGHTPADDING',(0,0),(-1,-1),1)]));story.append(t)
        story.append(PageBreak());banner('REGISTRO DA PARTIDA')
        section('Equipe técnica');story.append(grid(['Equipe','Função','Nome'],[[t,'Técnico',coach] for t,coach,_ in roster]+m['staff'],[61,35,94],tight=True))
        widths={'gol':[19,17,12,23,69,50],'amarelo':[20,17,12,84,57],'vermelho':[20,17,12,84,57],'substituicao':[18,17,40,10,46,10,49],'outros':[20,17,34,45,74]}
        for k,t,heads in EVENT_GROUPS:
            rr=m['groups'][k]
            if k=='outros' and not rr:continue
            section(t);story.append(grid(heads,rr,widths[k],minimum=2,tight=True))
        section('Resumo e observações')
        story.append(par('Faltas A: '+val(m['complement'][5][1])+' | Faltas B: '+val(m['complement'][6][1])+' | Extra/pênaltis: '+val(m['complement'][4][1])))
        story.append(par(m['complement'][7][1] or '________________________________________________________________________________'))
        story.append(Spacer(1,44))
        sig=Table([[par('____________________',small)]*4,[par(x,small) for x in ['Árbitro responsável','Representante A','Representante B','Mesário']]],colWidths=[47.5*mm]*4);story.append(sig)
        def page_num(canvas,doc):
            canvas.setFont('Helvetica',7);canvas.setFillColor(ink);canvas.drawRightString(A4[0]-10*mm,7*mm,str(doc.page))
        doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=10*mm,leftMargin=10*mm,topMargin=9*mm,bottomMargin=12*mm,title='Súmula — '+m['title'],author=m['title'])
        doc.build(story,onFirstPage=page_num,onLaterPages=page_num)
    else:
        W,H=A4;p=Canvas(buf,pagesize=A4);p.setTitle('Carteiras de atletas — '+m['title']);p.setAuthor(m['title'])
        cw,ch=85.6*mm,54*mm;gap=5*mm;left=(W-2*cw-gap)/2
        def box(x,y,w,h,fill,stroke=None):
            p.setFillColor(fill);p.setStrokeColor(stroke or fill);p.rect(x,y,w,h,stroke=bool(stroke),fill=1)
        def txt(v,x,y,size=8,col=ink,bold=False,maxw=None):
            s=val(v).replace('\n',' ');font='Helvetica-Bold' if bold else 'Helvetica'
            if maxw:
                while size>5.5 and p.stringWidth(s,font,size)>maxw:size-=.35
                if p.stringWidth(s,font,size)>maxw:
                    while s and p.stringWidth(s+'…',font,size)>maxw:s=s[:-1]
                    s+='…'
            p.setFont(font,size);p.setFillColor(col);p.drawString(x,y,s)
        def pict(url,x,y,w,h):
            raw=raw_image(url)
            if raw:
                try:p.drawImage(ImageReader(io.BytesIO(raw)),x,y,width=w,height=h,preserveAspectRatio=True,anchor='c',mask='auto');return True
                except Exception:pass
            return False
        def heading():
            txt(m['title'],left,H-32,13,gray,True,W-2*left);txt('Carteirinhas de atletas',left,H-46,9,ink)
        cards=m['cards']
        if not cards:heading();txt('Nenhum atleta cadastrado.',left,H-75,10);p.showPage()
        for i,r in enumerate(cards):
            pos=i%8
            if pos==0:heading()
            x=left+(pos%2)*(cw+gap);y=H-63-ch-(pos//2)*(ch+gap)
            prim=HexColor('#'+r['primary']);accent=HexColor('#'+r['secondary']);fg=HexColor('#'+contrast(r['primary']));afg=HexColor('#'+contrast(r['secondary']))
            box(x,y,cw,ch,white,line);box(x,y+ch-35,cw,35,prim);box(x,y+ch-38,cw,3,accent)
            badge=pict(r['escudo'],x+6,y+ch-31,27,26);tx=x+(39 if badge else 8)
            txt(r['equipe'] or 'Equipe não definida',tx,y+ch-15,12,fg,True,x+cw-7-tx);txt('CARTEIRA DE ATLETA',tx,y+ch-28,8,fg,True,x+cw-7-tx)
            box(x+7,y+31,56,ch-77,pale,line)
            if not pict(r['foto'],x+8,y+32,54,ch-79):txt('FOTO',x+22,y+57,8,gray,True)
            tx=x+70;tw=cw-77
            txt('NOME DO ATLETA',tx,y+ch-48,7,gray,True,tw);txt(r['nome'],tx,y+ch-61,12,ink,True,tw)
            txt('Nasc.: '+val(r['nascimento'])+'  |  Nº '+val(r['camisa']),tx,y+ch-76,8,ink,maxw=tw)
            txt((r['categoria'] or r['modalidade'])+' · '+val(r['posicao']),tx,y+ch-89,8,ink,maxw=tw)
            txt(m['title'],tx,y+ch-102,7,gray,maxw=tw)
            box(x,y,cw,23,accent);txt('Registro '+r['ident']+'  |  Val.: '+val(r['validade']),x+7,y+8,8,afg,True,cw-14)
            if pos==7 or i==len(cards)-1:p.showPage()
        p.save()
    return buf.getvalue()
