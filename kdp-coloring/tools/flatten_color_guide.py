import sys, numpy as np
from PIL import Image
from scipy.ndimage import label, distance_transform_edt, binary_dilation
base='/home/user/Johan/kdp-coloring/world/usa/'
for n in sys.argv[1:]:
    raw=np.array(Image.open(f'{base}color_guide/raw/{n}_raw.png').convert('RGB').resize((1264,1264)))
    line=np.array(Image.open(f'{base}pages/{n}.png').convert('L'))
    L=line<140
    Lt=binary_dilation(L,iterations=1)
    lab,k=label(~Lt)
    out=np.zeros_like(raw)
    gray=raw.mean(2)
    ok=gray>80
    corner=set([lab[2,2],lab[2,-3],lab[-3,2],lab[-3,-3]])-{0}
    order=np.bincount(lab.ravel())
    for i in range(1,k+1):
        m=lab==i
        if i in corner: out[m]=255; continue
        mm=m&ok
        if mm.sum()<20: mm=m
        out[m]=np.median(raw[mm],axis=0)
    # fill line pixels: set to dark, and pixels in dilated gap
    res=out.copy()
    res[Lt&~L]=0
    # remove corner outside lines: lines only inside frame already
    res[L]=[35,35,35]
    # unlabeled (dilated-line margin) pixels take nearest label color
    zero=(lab==0)&~L
    if zero.any():
        idx=distance_transform_edt(lab==0,return_distances=False,return_indices=True)
        res[zero]=out[idx[0][zero],idx[1][zero]]
    Image.fromarray(res).save(f'{base}color_guide/{n}_color.png')
    print(n,k)
