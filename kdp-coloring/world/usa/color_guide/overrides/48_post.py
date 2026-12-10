# 48쪽 패니 얼굴(팬케이크색)·딸기(빨강): 영역이 크림과 합쳐져 있어 좌표로 칠함. flatten 후 실행.
import numpy as np
from PIL import Image
p='/home/user/Johan/kdp-coloring/world/usa/color_guide/48_color.png'
im=np.array(Image.open(p).convert('RGB')).astype(int)
H,W=im.shape[:2]; yy,xx=np.mgrid[0:H,0:W]
vx=(xx-450)/1.163; vy=(yy-450)/1.163
white=(im>225).all(2)
face=white&(vy>150)&(vy<258)&(vx>35)&(vx<305)
face&=((vx-170)/135)**2+((vy-205)/60)**2<1
im[face]=[245,190,80]
berry=white&(((vx-183)/34)**2+((vy-68)/30)**2<1)
im[berry]=[225,50,60]
Image.fromarray(im.astype('uint8')).save(p)
im=np.array(Image.open(p).convert('RGB')).astype(int)
H,W=im.shape[:2]; yy,xx=np.mgrid[0:H,0:W]
vx=(xx-450)/1.163; vy=(yy-450)/1.163
yel=(im[:,:,0]>200)&(im[:,:,2]<140)&(((vx-470)/45)**2+((vy-578)/32)**2<1)
im[yel]=[60,120,200]
Image.fromarray(im.astype('uint8')).save(p)
