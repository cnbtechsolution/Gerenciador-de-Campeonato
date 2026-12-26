"""Modelos autorais CNB TV: documentos de jogo, credenciais e imagem de resultado."""
import io
import re
from datetime import date
from v5 import esc, table, records, championship
from cnb_ops import one, page_shell
from resultado_editor import editor_get

def data(c,cid,pid):
    cfg=championship(c,cid)
    if not cfg:raise ValueError('Competição não encontrada')
    g=one(c,cid,'partidas',pid)
    return cfg,g,editor_get(c,{'cid':[str(cid)],'id':[str(pid)]})
def players(c,cid,pid=0):
    cfg=championship(c,cid)
    if not cfg:raise ValueError('Competição não encontrada')
    rows=[one(c,cid,'jogadores',pid)] if pid else records(c,cid,'jogadores')
    return cfg,rows
def good_photo(s):
    return isinstance(s,str) and re.fullmatch(r'/uploads/[a-f0-9]{32}\.(?:png|jpg|webp)',s)
def score(g):
    x=g['extra'];return '___ × ___' if x.get('status')=='Agendado' else f"{x.get('gols1',0)} × {x.get('gols2',0)}"
def complement(x):
    d=x.get('sumula_cnb') or {}
    return [d.get(k,'') for k in ('inicio_real','intervalo','reinicio','final_real','extra_penaltis')],d

def officials(x):
    a=x.get('arbitragem_cnb') or {}
    return [(label,a.get(key,'') or (x.get('arbitro','') if key=='arbitro1' else '')) for key,label in [('arbitro1','Árbitro 1'),('arbitro2','Árbitro 2'),('anotador','Anotador'),('cronometrista','Cronometrista'),('delegado','Delegado')]]
def meta(cfg,g):
    x=g['extra']
    return [('Competição',cfg.get('titulo')),('Categoria',cfg.get('categoria','')),('Modalidade',cfg.get('modalidade','')),('Fase / rodada',str(x.get('fase',''))+' / '+str(x.get('rodada',''))),('Jogo',str(g['id'])),('Data / hora prevista',str(x.get('data',''))+' '+str(x.get('hora',''))),('Local',x.get('local','')),('Status',x.get('status',''))]
def html_doc(c,cid,kind,pid,visual):
    title='Súmula' if kind=='sumula' else 'Carteirinhas'
    body='<div class="print-actions"><a class="op-link" href="/central?cid='+str(cid)+'&aba=documentos">← Documentos</a><button class="op-button" data-print>Imprimir / salvar PDF</button></div>'
    endpoint=f'/api/central/documento?cid={cid}&tipo={kind}&id={pid}'
    body=body.replace('</div>', ''.join(f'<a class="op-link" href="{endpoint}&formato={ext}">{label}</a>' for ext,label in [('pdf','PDF'),('docx','Word (DOCX)'),('xlsx','Excel (XLSX)'),('csv','CSV')])+'</div>',1)
    brand='<img class="doc-logo" src="'+esc(visual['logo'])+'" alt="CNB TV">' if good_photo(visual.get('logo')) else '<strong class="doc-wordmark">CNB<span>TV</span></strong>'
    if kind=='sumula':
        cfg,g,info=data(c,cid,pid);x=g['extra'];comp,notes=complement(x)
        def blanks(n):return ['']*n
        body+='<article class="doc-sheet"><header class="doc-header">'+brand+'<div><h1>Súmula de partida</h1><p>CNB TV · Controle da competição</p></div></header>'
        body+='<div class="doc-meta">'+''.join('<div><small>'+esc(k)+'</small><strong>'+esc(v or '—')+'</strong></div>' for k,v in meta(cfg,g))+'</div><div class="doc-score"><strong>'+esc(g['nome'])+'</strong><b>'+esc(score(g))+'</b><strong>'+esc(x['adversario'])+'</strong></div>'
        body+='<div class="doc-rosters">'
        for team,rows in info['elencos'].items():
            roster=[[a['numero'],a['nome'],a['situacao'],a['gols'],a['amarelos'],a['vermelhos']] for a in rows]+[blanks(6) for _ in range(max(2,12-len(rows)))]
            teamrec=next((r for r in records(c,cid,'equipes') if r['nome']==team),None)
            body+='<div><h2>'+esc(team)+'</h2>'+table(['Nº','Atleta','Sit.','G','CA','CV'],roster)+'<p>Técnico: '+esc((teamrec or {}).get('extra',{}).get('tecnico',''))+' ____________________</p></div>'
        body+='</div><h2>Arbitragem e mesa</h2>'+table(['Função','Responsável'],officials(x))+'<h2>Ocorrências</h2>'+table(['Minuto','Ocorrência','Equipe','Atleta'],[[e.get('minuto',''),e.get('tipo',''),e.get('equipe',''),e.get('jogador','')] for e in info['eventos']]+[blanks(4) for _ in range(4)])+'<h2>Horários e parciais</h2>'+table(['Início','Intervalo / parcial','Reinício','Final','Pênaltis / extra'],[comp])+'<p>Faltas A: '+esc(notes.get('faltas_a',''))+' · Faltas B: '+esc(notes.get('faltas_b',''))+'</p><h2>Observações</h2><p class="preline">'+esc(notes.get('observacoes',''))+'</p><div class="doc-lines"></div><div class="doc-signatures">'+''.join('<span>'+esc(k)+'</span>' for k in ('Árbitro responsável','Representante A','Representante B','Mesário'))+'</div></article>'
    elif kind=='carteirinhas':
        cfg,rows=players(c,cid,pid);body+='<div class="id-grid">'
        for r in rows:
            x=r['extra'];photo='<img src="'+esc(x['foto'])+'" alt="Foto do atleta">' if good_photo(x.get('foto')) else '<div class="id-photo-placeholder">FOTO</div>'
            body+='<article class="id-card"><header>'+brand+'<span>CREDENCIAL DE ATLETA</span></header><div class="id-content"><div class="id-photo">'+photo+'</div><div><small>'+esc(cfg.get('titulo'))+'</small><b>'+esc(r['nome'])+'</b><span>'+esc(x.get('equipe',''))+'</span><span>'+esc(cfg.get('categoria') or cfg.get('modalidade'))+' · Nº '+esc(x.get('camisa','—'))+'</span><span>'+esc(x.get('posicao',''))+'</span></div></div><footer>ID CNB '+str(cid)+'-'+str(r['id'])+' · Validade: '+esc(cfg.get('termino') or 'competição')+'</footer></article>'
        body+='</div>'
        if not rows:body+='<p>Nenhum atleta cadastrado.</p>'
    else:raise ValueError('Documento desconhecido')
    return page_shell(title,body,visual.get('logo')).replace('</head>','<link rel="stylesheet" href="/assets/docs.css"></head>')
def pdf_doc(c,cid,kind,pid,visual,load_image):
    try:
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.lib.pagesizes import A4,landscape
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor,white
        from reportlab.lib.utils import ImageReader
    except ImportError as e:
        raise ValueError('Para PDF direto, instale as dependências locais ou use Visualizar / imprimir.') from e
    navy=HexColor('#102542');blue=HexColor('#19476d');red=HexColor('#bf2443');ink=HexColor('#142b48');gray=HexColor('#5c7089');line=HexColor('#cdd8e4');light=HexColor('#e9eff7')
    buf=io.BytesIO();page=landscape(A4) if kind=='sumula' else A4;W,H=page
    p=Canvas(buf,pagesize=page);p.setTitle('CNB TV - '+kind)
    def text(s,x,y,size=9,color=ink,font='Helvetica',width=None):
        s=str(s if s is not None else '').replace('\n',' ').replace('\r',' ')
        p.setFont(font,size);p.setFillColor(color)
        if width:
            if p.stringWidth(s,font,size)>width:
                while size>6 and p.stringWidth(s,font,size)>width:size-=.5
                original=s
                while s and p.stringWidth(s+'…',font,size)>width:s=s[:-1]
                if s!=original:s+='…'
                p.setFont(font,size)
        p.drawString(x,y,s)
    def box(x,y,w,h,color,stroke=None):
        p.setFillColor(color);p.setStrokeColor(stroke or color);p.rect(x,y,w,h,stroke=bool(stroke),fill=1)
    def logo(x,y,w,h,color=white):
        raw=load_image(visual.get('logo','')) if good_photo(visual.get('logo')) else None
        if raw:
            try:p.drawImage(ImageReader(io.BytesIO(raw)),x,y,width=w,height=h,preserveAspectRatio=True,anchor='c',mask='auto');return
            except Exception:pass
        text('CNB TV',x,y+h/2-5,min(16,h/2),color,'Helvetica-Bold',w)
    def header(title,sub=''):
        box(0,H-62,W,62,blue);box(0,H-62,116,62,navy);box(0,H-65,W,3,red);logo(24,H-51,90,38)
        text(title,130,H-28,19,white,'Helvetica-Bold',W-160);text(sub,130,H-45,9,white,width=W-160)
    def footer(page_num):
        p.setStrokeColor(line);p.line(24,23,W-24,23);text('CNB TV · A TV que tem a sua cara! · Documento da organização',24,10,7,gray);text(str(page_num),W-40,10,8,gray)
    def grid(x,top,width,headers,rows,col_widths,row_h=16):
        box(x,top-row_h,width,row_h,navy)
        off=x
        for j,v in enumerate(headers):text(v,off+4,top-row_h+5,7,white,'Helvetica-Bold',col_widths[j]-8);off+=col_widths[j]
        yy=top-row_h
        for i,row in enumerate(rows):
            yy-=row_h;box(x,yy,width,row_h,light if i%2==0 else white,line)
            off=x
            for j,v in enumerate(row):text(v,off+4,yy+5,8,ink,width=col_widths[j]-8);off+=col_widths[j]
        return yy
    if kind=='sumula':
        cfg,g,info=data(c,cid,pid);x=g['extra'];comp,notes=complement(x);rosters=list(info['elencos'].items());max_count=max([len(r) for _,r in rosters] or [0]);chunks=max(1,(max_count+15)//16)
        for pg in range(chunks):
            header('SÚMULA DE PARTIDA',cfg.get('titulo',''))
            top=H-82;col=(W-48)/4
            for i,(k,v) in enumerate(meta(cfg,g)):
                xx=24+(i%4)*col;yy=top-(i//4)*32;text(k.upper(),xx,yy,7,gray,'Helvetica-Bold');text(v or '—',xx,yy-13,10,ink,'Helvetica-Bold',col-6)
            yy=top-76;box(24,yy-39,W-48,39,blue);box(W/2-55,yy-39,110,39,red);text(g['nome'],35,yy-24,13,white,'Helvetica-Bold',(W-100)/3);text(score(g),W/2-32,yy-26,19,white,'Helvetica-Bold',80);text(x.get('adversario'),W/2+77,yy-24,13,white,'Helvetica-Bold',W/2-112)
            yy-=59;half=(W-60)/2
            for n,(team,rows) in enumerate(rosters):
                xx=24+n*(half+12)
                text(team,xx,yy,11,ink,'Helvetica-Bold',half)
                rr=[[r['numero'],r['nome'],r['situacao'],r['gols'],r['amarelos'],r['vermelhos']] for r in rows[pg*16:(pg+1)*16]]
                if pg==0:rr.extend([['']*6 for _ in range(max(0,12-len(rr)))])
                low=grid(xx,yy-8,half,['Nº','Atleta','Sit.','G','CA','CV'],rr,[28,half-142,56,18,20,20],15)
                teamrec=next((r for r in records(c,cid,'equipes') if r['nome']==team),None)
                text('Técnico: '+str((teamrec or {}).get('extra',{}).get('tecnico','') or '________________'),xx,low-15,8,gray,width=half)
            footer(pg+1);p.showPage()
        events=[[e.get('minuto',''),e.get('tipo',''),e.get('equipe',''),e.get('jogador','')] for e in info['eventos']]
        chunks=[events[i:i+12] for i in range(0,len(events),12)] or [[]]
        for j,rows in enumerate(chunks):
            header('SÚMULA · ARBITRAGEM E OCORRÊNCIAS',cfg.get('titulo','')+' / Jogo '+str(pid))
            top=H-84;text('ARBITRAGEM E MESA',24,top,10,ink,'Helvetica-Bold')
            cell=(W-48)/5
            for i,(k,v) in enumerate(officials(x)):
                xx=24+i*cell;text(k.upper(),xx,top-18,7,gray,'Helvetica-Bold');text(v or '________________',xx,top-33,9,ink,width=cell-6)
            yy=top-52;text('OCORRÊNCIAS / LANCES',24,yy,10,ink,'Helvetica-Bold')
            rr=rows+[ ['']*4 for _ in range(max(2 if j==len(chunks)-1 else 0,10-len(rows)))]
            bottom=grid(24,yy-8,W-48,['Minuto','Ocorrência','Equipe','Atleta'],rr,[75,190,220,W-48-485],14)
            if j==len(chunks)-1:
                yy=bottom-16;text('HORÁRIOS / PARCIAIS / PÊNALTIS',24,yy,9,ink,'Helvetica-Bold')
                for k,label in enumerate(['Início','Intervalo','Reinício','Final','Extra / pênaltis']):
                    xx=24+k*cell;text(label,xx,yy-13,7,gray);p.setStrokeColor(line);p.line(xx,yy-28,xx+cell-8,yy-28);text(comp[k],xx,yy-25,8,ink,width=cell-8)
                yy-=42;text('FALTAS A: '+str(notes.get('faltas_a',''))+'  |  FALTAS B: '+str(notes.get('faltas_b','')),24,yy,8,ink,width=W-48);yy-=13;text('OBSERVAÇÕES',24,yy,9,ink,'Helvetica-Bold');p.setStrokeColor(line);p.line(24,yy-16,W-24,yy-16);text(notes.get('observacoes',''),24,yy-13,8,ink,width=W-48)
                for k,label in enumerate(['Árbitro responsável','Representante A','Representante B','Mesário']):
                    xx=24+k*(W-48)/4;p.line(xx,55,xx+(W-48)/4-12,55);text(label,xx,44,7,gray)
            footer(pg+j+2);p.showPage()
    elif kind=='carteirinhas':
        cfg,rows=players(c,cid,pid);cw,ch=85.6*mm,54*mm;gap=5*mm;left=(W-2*cw-gap)/2
        if not rows:header('CARTEIRINHAS',cfg.get('titulo',''));text('Nenhum atleta cadastrado.',24,H-95,12);p.showPage()
        for i,r in enumerate(rows):
            index=i%8
            if index==0:header('CARTEIRINHAS DE ATLETAS',cfg.get('titulo',''))
            xx=left+(index%2)*(cw+gap);yy=H-83-ch-(index//2)*(ch+gap);x=r['extra']
            box(xx,yy,cw,ch,white,line);box(xx,yy+ch-31,cw,31,navy);box(xx,yy+ch-33,cw,2,red)
            logo(xx+8,yy+ch-27,56,23);text('CREDENCIAL DE ATLETA',xx+72,yy+ch-18,8,white,'Helvetica-Bold',cw-80)
            box(xx+9,yy+28,57,ch-68,light,line)
            raw=load_image(x.get('foto','')) if good_photo(x.get('foto')) else None
            if raw:
                try:p.drawImage(ImageReader(io.BytesIO(raw)),xx+10,yy+29,width=55,height=ch-70,preserveAspectRatio=True,anchor='c',mask='auto')
                except Exception:text('FOTO',xx+22,yy+55,8,gray)
            else:text('FOTO',xx+22,yy+55,8,gray)
            tx=xx+74;tw=cw-82
            text(cfg.get('titulo'),tx,yy+ch-46,7,gray,width=tw);text(r['nome'],tx,yy+ch-61,11,ink,'Helvetica-Bold',tw)
            text(x.get('equipe',''),tx,yy+ch-74,9,red,'Helvetica-Bold',tw);text(cfg.get('categoria') or cfg.get('modalidade'),tx,yy+ch-87,8,ink,width=tw)
            text('Camisa '+str(x.get('camisa','—'))+' · '+str(x.get('posicao','')),tx,yy+ch-100,8,ink,width=tw)
            box(xx,yy,cw,20,blue);text('ID CNB '+str(cid)+'-'+str(r['id']),xx+8,yy+8,7,white,'Helvetica-Bold',cw/2-8);text('Val.: '+str(cfg.get('termino') or 'competição'),xx+cw/2,yy+8,7,white,width=cw/2-8)
            if index==7 or i==len(rows)-1:footer(i//8+1);p.showPage()
    else:raise ValueError('Documento desconhecido')
    p.save();return buf.getvalue()

def result_art(c,cid,pid,visual,load_image):
    try:
        from PIL import Image,ImageDraw,ImageFont
    except ImportError as e:raise ValueError('Instale Pillow para gerar artes') from e
    cfg,g,_=data(c,cid,pid)
    if g['extra'].get('status')!='Encerrado':raise ValueError('Partida ainda não encerrada')
    size=1080
    im=Image.new('RGB',(size,size),'#081a35');d=ImageDraw.Draw(im)
    # Reflective diagonal stripes and blue/red light; not a third-party graphic.
    for y in range(size):
        v=y/size;d.line((0,y,size,y),fill=(int(10+13*v),int(27+22*v),int(57+24*v)))
    d.polygon([(0,0),(1080,0),(1080,180),(0,450)],fill='#143b68')
    d.polygon([(1080,0),(1080,380),(910,430),(780,0)],fill='#b42c46')
    d.rounded_rectangle((55,270,1025,850),radius=34,fill='#102744',outline='#49749c',width=3);d.line((80,272,1000,272),fill='#bdd4ed',width=2)
    def font(s,bold=False):
        names=['DejaVuSans-Bold.ttf','Arial.ttf'] if bold else ['DejaVuSans.ttf','Arial.ttf']
        for n in names:
            try:return ImageFont.truetype(n,s)
            except OSError:pass
        return ImageFont.load_default(size=s)
    def center(t,y,s,limit=900,bold=True,fill='white'):
        t=str(t or '')
        while s>18:
            f=font(s,bold)
            if d.textbbox((0,0),t,font=f)[2]<=limit:break
            s-=2
        d.text((540,y),t,font=f,fill=fill,anchor='mt')
    raw=load_image(visual.get('logo','')) if good_photo(visual.get('logo')) else None
    if raw:
        try:
            logo=Image.open(io.BytesIO(raw)).convert('RGBA');logo.thumbnail((200,110));im.paste(logo,(60,52),logo)
        except Exception: d.text((65,63),'CNB TV',font=font(44,True),fill='white')
    else:d.text((65,63),'CNB TV',font=font(44,True),fill='white')
    center(cfg.get('titulo'),175,42);center(cfg.get('categoria') or cfg.get('modalidade'),235,25,fill='#c0d4ef')
    center('RESULTADO FINAL',310,30,fill='#ff677b')
    center(g['nome'],385,55);center(score(g),505,128);center(g['extra']['adversario'],690,55)
    center(g['extra'].get('fase',''),875,29,fill='#b9cde8');center('A TV que tem a sua cara!',970,28,fill='#d1e3f7')
    out=io.BytesIO();im.save(out,format='PNG');return out.getvalue()
