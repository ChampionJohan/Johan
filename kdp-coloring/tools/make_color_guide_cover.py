"""컬러 가이드 이북 전용 표지(1600x2560). 사용: python3 -I tools/make_color_guide_cover.py world/usa USA"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
w, country = sys.argv[1], sys.argv[2]
pg = int(sys.argv[3]) if len(sys.argv) > 3 else 11
names = sys.argv[4] if len(sys.argv) > 4 else 'Kapi · Coco · Kimmy · Bana · Jjinny · Rami · Panny'
root='/home/user/Johan/kdp-coloring/'
art_p=root+w+'/cover/art_final.png'; cg=root+w+'/color_guide/'
def F(wt,sz): return ImageFont.truetype(f'{root}fonts/Fredoka-{wt}.ttf' if wt in(500,600,700) else f'{root}fonts/Fredoka-700.ttf',sz)
INK=(40,35,50); NAVY=(30,70,140); RED=(225,60,60); YEL=(255,214,80); CREAM=(255,243,214)
W,H=1600,2560
im=Image.new('RGB',(W,H),CREAM); d=ImageDraw.Draw(im)
def center(y,t,f,fill,stroke=0,sf=None):
    b=d.textbbox((0,0),t,font=f); d.text(((W-(b[2]-b[0]))//2,y),t,font=f,fill=fill,stroke_width=stroke,stroke_fill=sf)
# 상단 띠
d.rectangle([0,0,W,330],fill=NAVY)
center(30,'COLOR GUIDE',F(700,190),YEL,6,INK)
center(245,"The full-color companion to the coloring book",F(600,50),(255,255,255))
# 그림
art=Image.open(art_p).convert('RGB').resize((1440,1440))
im.paste(art,(80,380)); d.rounded_rectangle([80,380,1520,1820],30,outline=INK,width=8)
# 리본: 색칠책 아님
d.rounded_rectangle([170,1740,1430,1850],45,fill=RED,outline=INK,width=6)
center(1752,'NOT a coloring book — a color reference',F(600,54),(255,255,255))
# 전/후 비교
x0,y0,s=210,1900,300
line=Image.open(f'{root}{w}/color_guide/line/{pg:02d}.png' if os.path.exists(f'{root}{w}/color_guide/line/{pg:02d}.png') else f'{root}{w}/pages/{pg:02d}.png').convert('RGB').resize((s,s)); col=Image.open(cg+f'{pg:02d}_color.png').convert('RGB').resize((s,s))
im.paste(line,(x0,y0)); im.paste(col,(x0+s+190,y0))
for xx in (x0,x0+s+190): d.rounded_rectangle([xx,y0,xx+s,y0+s],18,outline=INK,width=5)
ax=x0+s+25; d.polygon([(ax,y0+120),(ax+110,y0+120),(ax+110,y0+85),(ax+160,y0+150),(ax+110,y0+215),(ax+110,y0+180),(ax,y0+180)],fill=RED,outline=INK)
# 오른쪽 글
tx=x0+2*s+260-20
bul=['50 full-color scenes','Color swatches with names','Meet-the-friends color charts']
d.text((x0+2*s+235,y0+10),'Your page,',font=F(700,46),fill=NAVY); 
d.text((x0+2*s+235,y0+68),'in every color',font=F(700,46),fill=NAVY)
sw=[(225,60,60),(255,214,80),(80,160,225),(120,200,100),(245,160,190),(170,110,60)]
for i,c in enumerate(sw):
    d.ellipse([x0+2*s+235+i*58,y0+150,x0+2*s+235+i*58+48,y0+198],fill=c,outline=INK,width=4)
d.text((x0+2*s+235,y0+225),'+ names & hex codes',font=F(500,34),fill=INK)
# 하단 정보
yy=2250
for i,t in enumerate(bul):
    d.ellipse([330,yy+i*70+14,370,yy+i*70+54],fill=YEL,outline=INK,width=5); d.text((395,yy+i*70),t,font=F(600,52),fill=INK)
center(2480,names+"     Ages 8–14",F(600,40),NAVY)
im.save(cg+'cover_guide.jpg',quality=92); print('ok')
