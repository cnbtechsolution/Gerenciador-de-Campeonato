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
    from cnb_forms import html_doc as render
    return render(c,cid,kind,pid,visual)

def pdf_doc(c,cid,kind,pid,visual,load_image):
    from cnb_forms import pdf_doc as render
    return render(c,cid,kind,pid,visual,load_image)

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
