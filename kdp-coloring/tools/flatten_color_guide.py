"""AI 채색본(raw/NN_raw.png)을 원본 선화(pages/NN.png) 영역별 대표색으로 평탄화해 NN_color.png 생성.
선은 원본 그대로이므로 색칠공부 책과 100% 같다. 사용: python3 -I flatten_color_guide.py 01 02 ..."""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import label, distance_transform_edt, binary_dilation, binary_erosion, find_objects
base='/home/user/Johan/kdp-coloring/world/usa/'
for n in sys.argv[1:]:
    raw=np.array(Image.open(f'{base}color_guide/raw/{n}_raw.png').convert('RGB').resize((1264,1264)))
    line=np.array(Image.open(f'{base}pages/{n}.png').convert('L'))
    L=line<140
    import os
    Lt=binary_dilation(L,iterations=int(os.environ.get("DIL","1")))
    lab,k=label(~Lt)
    out=np.zeros_like(raw)
    corner=set([lab[2,2],lab[2,-3],lab[-3,2],lab[-3,-3]])-{0}
    for i,sl in enumerate(find_objects(lab),1):
        if sl is None: continue
        m=lab[sl]==i
        if i in corner: out[sl][m]=255; continue
        core=binary_erosion(m,iterations=3)
        if core.sum()<15: core=binary_erosion(m,iterations=1)
        if core.sum()<5: core=m
        px=raw[sl][core]
        out[sl][m]=np.median(px,axis=0)
    res=out.copy()
    res[L]=[35,35,35]
    zero=(lab==0)&~L
    if zero.any():
        idx=distance_transform_edt(lab==0,return_distances=False,return_indices=True)
        res[zero]=out[idx[0][zero],idx[1][zero]]
    Image.fromarray(res).save(f'{base}color_guide/{n}_color.png')
