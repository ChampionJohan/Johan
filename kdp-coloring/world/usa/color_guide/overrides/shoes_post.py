# 찌니 신발: 왼쪽 빨강, 오른쪽 파랑 (flatten 후 실행). 좌표 700px 기준 (cx,cy,색).
# 선화 영역 중 신발 상자 안에 대부분 들어가는 조각을 칠하되, 가장 아래 조각(밑창)은 흰색 유지.
import numpy as np
from PIL import Image
from scipy.ndimage import label
B='/home/user/Johan/kdp-coloring/world/usa/'
R=(225,50,60); Bl=(60,120,200)
J={'19':[(154,584,R),(242,589,Bl)],'32':[(518,626,R),(607,631,Bl)],'34':[(448,592,R),(541,586,Bl)],
   '39':[(471,620,R),(582,625,Bl)],'45':[(367,620,R),(445,615,Bl)]}
s=1264/700
for n,L in J.items():
    im=np.array(Image.open(B+'color_guide/'+n+'_color.png').convert('RGB')).astype(int)
    line=np.array(Image.open(B+'pages/'+n+'.png').convert('L'))<140
    lab,k=label(~line)
    H,W=lab.shape; yy,xx=np.mgrid[0:H,0:W]
    for cx,cy,c in L:
        box=(abs(xx/s-cx)<32)&(yy/s>cy-24)&(yy/s<cy+22)&(xx/s-cx>-40)
        ids=[i for i in np.unique(lab[box]) if i and ((lab==i)&box).sum()>0.6*(lab==i).sum() and (lab==i).sum()>150]
        if not ids: continue
        cy_of={i:yy[lab==i].mean() for i in ids}
        low=max(cy_of,key=cy_of.get)
        for i in ids:
            if i==low: continue
            im[lab==i]=c
    Image.fromarray(im.astype('uint8')).save(B+'color_guide/'+n+'_color.png')
