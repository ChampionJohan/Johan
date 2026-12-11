"""Make faint/soft lines crisp: steep tone curve (dark stays black, light-gray haze goes white)."""
import numpy as np
from PIL import Image
def harden(im, lo=110, hi=225):
    a = np.array(im.convert('L')).astype(float)
    t = np.clip((a-lo)/(hi-lo), 0, 1)
    t = t*t*(3-2*t)
    return Image.fromarray((t*255).astype('uint8')).convert('RGB')
