"""컬러 가이드 이북 빌더 (Kindle 고정 레이아웃 EPUB3 + 미리보기 PDF + 표지 JPG).
사용: python3 -I tools/build_color_guide_ebook.py world/usa "USA"
입력: world/<나라>/color_guide/NN_color.png, world/<나라>/pages/NN.png, world/<나라>/scenes.md
출력: world/<나라>/color_guide/ebook/{*.epub, *.pdf, cover.jpg, pages/*.jpg}
"""
import sys, re, zipfile, os, html
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'fonts')
world = sys.argv[1]
country = sys.argv[2] if len(sys.argv) > 2 else 'USA'
W, H = 1400, 1600
base = os.path.join(ROOT, world)
cg = os.path.join(base, 'color_guide')
out = os.path.join(cg, 'ebook')
pgdir = os.path.join(out, 'pages')
os.makedirs(pgdir, exist_ok=True)
F = lambda w, s: ImageFont.truetype(os.path.join(FONTS, f'Fredoka-{w}.ttf'), s)
INK, CREAM, RED, NAVY = (45, 45, 55), (255, 249, 236), (226, 74, 66), (38, 70, 130)

NAMES = {
 'Red': (220, 50, 47), 'Dark red': (150, 30, 30), 'Orange': (245, 140, 40), 'Yellow': (250, 215, 60), 'Cream': (252, 240, 210),
 'Light green': (150, 205, 100), 'Green': (70, 160, 80), 'Dark green': (40, 100, 60), 'Sky blue': (130, 200, 245),
 'Blue': (50, 120, 210), 'Navy': (30, 50, 110), 'Teal': (60, 190, 190), 'Purple': (140, 100, 190), 'Pink': (245, 160, 190),
 'Hot pink': (230, 90, 140), 'Light brown': (200, 140, 90), 'Brown': (150, 95, 55), 'Dark brown': (95, 60, 35),
 'White': (255, 255, 255), 'Light gray': (210, 210, 215), 'Gray': (140, 140, 150), 'Dark gray': (80, 80, 90), 'Peach': (250, 205, 170),
 'Tan': (225, 190, 140), 'Black': (35, 35, 35)}
def cname(rgb):
    a = np.array(rgb, float)
    return min(NAMES, key=lambda k: ((np.array(NAMES[k]) - a) ** 2).sum())

def palette(n, k=6):
    img = np.array(Image.open(f'{cg}/{n:02d}_color.png').convert('RGB'))
    lp = f'{cg}/line/{n:02d}.png'
    if not os.path.exists(lp): lp = f'{base}/pages/{n:02d}.png'
    line = np.array(Image.open(lp).convert('L').resize((img.shape[1], img.shape[0]))) < 140
    px = img[~line].reshape(-1, 3)
    q = (px // 24) * 24 + 12
    keys, cnt = np.unique(q, axis=0, return_counts=True)
    order = np.argsort(-cnt)
    chosen = []
    for i in order:
        c = keys[i]
        if cnt[i] < 0.004 * len(px):
            break
        if all(((c.astype(int) - d) ** 2).sum() > 40 ** 2 for d in chosen):
            chosen.append(c.astype(int))
        if len(chosen) >= k:
            break
    res = []
    for c in chosen:
        m = np.all(q == c, axis=1)
        res.append(tuple(int(v) for v in np.median(px[m], axis=0)))
    return res

def center(d, y, text, font, fill, w=W):
    tw = d.textlength(text, font=font)
    d.text(((w - tw) / 2, y), text, font=font, fill=fill)

def wrap(d, text, font, maxw):
    lines, cur = [], ''
    for wd in text.split():
        t = (cur + ' ' + wd).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def hexs(c): return '#%02X%02X%02X' % c

def chip(d, x, y, c, label, w=190, h=110):
    d.rounded_rectangle([x, y, x + w, y + h], 18, fill=c, outline=INK, width=4)
    lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    d.text((x + w / 2, y + h + 8), label, font=F(500, 26), fill=INK, anchor='ma')
    d.text((x + w / 2, y + h + 40), hexs(c), font=F(500, 22), fill=(110, 110, 120), anchor='ma')

# ---------- 장면 제목 ----------
titles = {}
for ln in open(f'{base}/scenes.md', encoding='utf-8'):
    m = re.match(r'\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([^|]+)\|', ln)
    if m: titles[int(m.group(1))] = (m.group(2).strip(), m.group(3).strip())
EN = {1:'Flying to America',2:'Welcome at the Airport',3:'Statue of Liberty',4:'Yellow Taxi',5:'Picnic in the Park',6:'New York Pizza',
 7:'Brooklyn Bridge',8:'Dinosaur Museum',9:'The Football',10:'Super Bowl Stadium',11:'Touchdown!',12:'Halftime Show',13:'Victory Party',
 14:'The White House',15:'Easter Egg Roll',16:'The Capitol',17:'Hollywood Movie Set',18:'Red Carpet',19:'Popcorn at the Movies',20:'Cartoon Studio',
 21:'Grand Canyon',22:'River Rafting',23:'Geyser',24:'Bison Herd',25:'Camping & S\'mores',26:'Park Ranger',27:'Giant Sequoias',28:'Golden Gate Bridge',
 29:'Surfing Beach',30:'Route 66',31:'Corn Maze',32:'Christmas Carols',33:'Thanksgiving Dinner',34:'Fireworks Night',35:'Christmas Tree',36:'Yellow School Bus',
 37:'Milkshake Diner',38:'Maple Syrup',39:'Space Center',40:'Washington Monument',41:'Jazz Parade',42:'Apple Pie',43:'Bald Eagle',44:'Manatee',
 45:'Souvenir Shop',46:'Postcard to Korea',47:'Sunset Beach',48:'Goodbye at the Airport',49:'Next Stop: Korea',50:'Dreaming of Korea'}
EN_KO = {1:'Flying to Korea',2:'Bechu Meets Us at Incheon',3:'The Money Exchange',4:'Learning to Bow',5:'Riding the Subway',6:'Gyeongbokgung Palace',7:'Trying on Hanbok',8:'Royal Guard Ceremony',9:'Bukchon Hanok Village',10:'Namsan Cable Car',11:'Ramen Picnic by the Han River',12:'Christmas Tree Street',13:'Christmas Presents',14:'King Sejong and Hangul',15:'Making Kimchi',16:'Bibimbap',17:'Korean Table and Thanks',18:'Spoons and Chopsticks',19:'Tteokbokki Cart',20:'Kimbap Picnic',21:'Hotteok Shop',22:'Patbingsu',23:'Korean BBQ',24:'Taekwondo Gym',25:'Breaking Boards',26:'Taekwondo Show',27:'Follow the Kick',28:'Taegukgi Flag',29:'Yut Game',30:'Kite Flying',31:'Mask Dance',32:'Bullet Train to Gyeongju',33:'Cheomseongdae',34:'Temple on the Hill',35:'Dawn Prayer',36:'Sandcastle Beach',37:'Colorful Hillside Village',38:'Fish Market',39:'Bridge Fireworks',40:'Taiyaki by the Sea',41:'Flying to Jeju',42:'Stone Grandpa Statue',43:'Sea Diver Grandma',44:'Tangerine Orchard',45:'Hiking Hallasan',46:'Sunrise Rock',47:'Airport Goodbye',48:'Waving Banners',49:'Next Stop: England',50:'Dreaming of London'}
if country == 'Korea': EN = EN_KO
NP = 50
ART = 26 if country == 'Korea' else 5
NEXT = {'USA': 'Korea', 'Korea': 'England'}.get(country, 'the next country')
FRIENDS = 'Kapi · Coco · Kimmy · Bana · Jjinny · Rami · Panny' + (' · Bechu' if country == 'Korea' else '')

pages = []  # (filename, alt)
def save(img, name, alt):
    p = f'{pgdir}/{name}.jpg'
    img = img.convert('RGB')
    sc = float(os.environ.get('SCALE', '1'))
    if sc != 1: img = img.resize((int(W * sc), int(H * sc)), Image.LANCZOS)
    img.save(p, quality=int(os.environ.get('JQ', '90')), optimize=True)
    pages.append((name, alt))

# ---------- 표지 (1600x2560) ----------
import os
cw, ch = 1600, 2560
cov = Image.new('RGB', (cw, ch), (255, 236, 190))
d = ImageDraw.Draw(cov)
d.rectangle([0, 0, cw, 520], fill=(40, 90, 160))
center(d, 70, "Kapi's World Trip", F(700, 150), (255, 255, 255), cw)
center(d, 250, f'{country} Color Guide', F(700, 120), (255, 214, 80), cw)
center(d, 400, 'See exactly which colors to use on every page!', F(500, 52), (255, 255, 255), cw)
art = Image.open(f'{cg}/{ART:02d}_color.png').convert('RGB').resize((1440, 1440))
cov.paste(art, (80, 600))
d.rounded_rectangle([80, 600, 1520, 2040], 30, outline=INK, width=8)
d.rounded_rectangle([200, 2110, 1400, 2290], 40, fill=RED, outline=INK, width=6)
center(d, 2140, 'Full-color guide to the coloring book', F(600, 58), (255, 255, 255), cw)
center(d, 2215, f'All 50 scenes  •  Color swatches  •  Ages 8–14', F(500, 44), (255, 240, 220), cw)
center(d, 2370, FRIENDS, F(600, 54 if country != 'Korea' else 46), NAVY, cw)
center(d, 2450, 'A companion e-book for the Kapi\'s World Trip coloring book', F(500, 38), INK, cw)
cov.save(f'{out}/cover.jpg', quality=92)
import shutil
if os.path.exists(f'{cg}/cover_guide.jpg'): shutil.copy(f'{cg}/cover_guide.jpg', f'{out}/cover.jpg')  # tools/make_color_guide_cover.py 로 만든 전용 표지

# ---------- 제목 / 사용법 / 캐릭터 색 ----------
def textpage(title, body_lines, name, alt):
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 190], fill=NAVY)
    center(d, 40, title, F(700, 100), (255, 255, 255))
    y = 270
    for kind, t in body_lines:
        if kind == 'h':
            d.text((110, y), t, font=F(700, 56), fill=RED); y += 90
        else:
            for l in wrap(d, t, F(500, 44), W - 220):
                d.text((110, y), l, font=F(500, 44), fill=INK); y += 66
            y += 24
    save(im, name, alt)

im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 1600], fill=(255, 236, 190))
center(d, 120, "Kapi's World Trip", F(700, 150), NAVY)
center(d, 300, f'{country} Color Guide', F(700, 130), RED)
a2 = Image.open(f'{cg}/{ART:02d}_color.png').convert('RGB').resize((1000, 1000))
im.paste(a2, (200, 480)); d.rounded_rectangle([200, 480, 1200, 1480], 24, outline=INK, width=6)
center(d, 1510, 'A companion to the Kapi\'s World Trip coloring book', F(500, 40), INK)
save(im, 'p000_title', 'Title page')

textpage('How to use this guide', [
 ('h', 'What is this book?'),
 ('p', f"This is the full-color companion to the Kapi's World Trip: {country} coloring book. Every picture here matches a page in the coloring book line for line, so you can see one way to color it."),
 ('h', 'How to use it'),
 ('p', '1. Find the same scene in your coloring book (the scene numbers match).'),
 ('p', '2. Look at the color swatches under each picture. They show the main colors used and their names.'),
 ('p', '3. Color your page the same way — or make your own choices! There is no wrong way to color.'),
 ('h', 'Tip'),
 ('p', 'Start with the big areas (sky, ground, walls), then the friends, then the small details. Use light colors first and darker colors last.'),
 ('p', 'Colors on a screen can look a little different from your crayons, pencils or markers. Treat the swatches as a guide, not a rule.'),
], 'p001_howto', 'How to use this guide')

# 캐릭터 색 키
CHARS = [
 ('Kapi', [('Fur', (170, 110, 60)), ('Cap', (225, 60, 55)), ('Jacket', (60, 120, 200)), ('Shirt star', (250, 215, 60)), ('Pants', (60, 100, 180)), ('Sneakers', (255, 255, 255))]),
 ('Coco', [('Fur', (170, 110, 60)), ('Cap', (245, 160, 190)), ('Dress', (150, 205, 240)), ('Shirt', (250, 200, 215)), ('Shoes', (245, 160, 190)), ('Heart bag', (230, 90, 140))]),
 ('Kimmy', [('Rice', (255, 255, 255)), ('Seaweed', (35, 40, 40)), ('Bow', (225, 55, 60)), ('Skirt', (245, 170, 195)), ('Shoes', (215, 50, 55))]),
 ('Bana', [('Body', (255, 238, 150)), ('Roof hat', (60, 110, 190)), ('Straw', (250, 215, 60)), ('Hanbok top', (255, 255, 255)), ('Skirt', (245, 170, 195)), ('Shoes', (240, 130, 165))]),
 ('Jjinny', [('Body', (255, 255, 255)), ('Steam', (235, 235, 240)), ('Eyes', (35, 35, 40)), ('Left shoe', (225, 55, 60)), ('Right shoe', (60, 120, 210))]),
 ('Rami', [('Noodle curls', (250, 215, 110)), ('Beret', (250, 215, 60)), ('Egg pin', (255, 255, 255)), ('Overalls', (60, 120, 200)), ('Sleeves', (250, 225, 110)), ('Sneakers', (60, 120, 200))]),
 ('Panny', [('Pancake', (245, 190, 80)), ('Cream', (255, 255, 255)), ('Strawberry', (225, 50, 60)), ('Outfit', (255, 255, 255)), ('Trim & skirt', (60, 120, 210)), ('Pom-poms', (250, 215, 60))]),
]
BECHU = ('Bechu', [('Face', (235, 235, 140)), ('Headband', (255, 255, 255)), ('Left leaf', (150, 205, 100)), ('Right leaf', (240, 105, 50)), ('Uniform', (255, 255, 255)), ('Belt', (35, 35, 35)), ('Sneakers', (225, 55, 60))])
if country == 'Korea':
    CHARS.append(BECHU); GROUPS = [CHARS[:4], CHARS[4:]]
else:
    GROUPS = [CHARS[:4], CHARS[4:]]
for pi, grp in enumerate(GROUPS):
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 170], fill=NAVY)
    center(d, 30, 'Meet the Friends — Their Colors', F(700, 90), (255, 255, 255))
    y = 210
    rh = 340 if len(grp) == 4 else 420
    if len(grp) == 4 and country == 'Korea' and pi == 1: rh = 340
    for nm, cols in grp:
        d.rounded_rectangle([60, y, W - 60, y + rh - 20], 28, fill=(255, 255, 255), outline=INK, width=4)
        d.text((100, y + 28), nm, font=F(700, 64), fill=RED)
        x = 100
        for lab, c in cols:
            cw_ = 185 if len(cols) <= 6 else 160
            chip(d, x, y + 130, c, lab, w=cw_, h=100); x += cw_ + 20
        y += rh
    save(im, f'p00{2+pi}_friends', 'Character color guide')

# ---------- 본문 50쪽 ----------
for n in range(1, NP + 1):
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 130], fill=NAVY)
    d.ellipse([30, 15, 130, 115], fill=RED, outline=(255, 255, 255), width=5)
    d.text((80, 66), str(n), font=F(700, 52), fill=(255, 255, 255), anchor='mm')
    d.text((165, 65), EN.get(n, f'Scene {n}'), font=F(700, 62), fill=(255, 255, 255), anchor='lm')
    art = Image.open(f'{cg}/{n:02d}_color.png').convert('RGB').resize((1180, 1180))
    im.paste(art, (110, 160)); d.rounded_rectangle([110, 160, 1290, 1340], 26, outline=INK, width=5)
    pal = palette(n, 6)
    d.text((80, 1362), 'Colors to use', font=F(600, 34), fill=RED)
    gap = (W - 160 - 6 * 190) // 5 if len(pal) > 1 else 0
    x = 80
    for c in pal:
        chip(d, x, 1404, c, cname(c), w=190, h=70); x += 190 + max(gap, 8)
    save(im, f'p{10+n:03d}_scene{n:02d}', f'Scene {n}: {EN.get(n, "")}')

# ---------- 마지막 ----------
textpage('Thank you!', [
 ('p', f"We hope this guide helped you color the {country} adventure. Thank you for traveling with Kapi and friends!"),
 ('h', f'Next stop: {NEXT}'),
 ('p', f"Kapi and friends are packing their bags for {NEXT}. Look for the next book in the Kapi's World Trip series and its color guide!"),
 ('h', 'Share your pages'),
 ('p', 'Finished a page? Show a grown-up, hang it on the wall, or send it to a friend. Every colorful page makes the world trip brighter.'),
], 'p999_end', 'Thank you')

# ---------- EPUB ----------
title = f"Kapi's World Trip: {country} Color Guide — Full-Color Companion to the Coloring Book"
uid = f'urn:uuid:kapi-world-trip-{country.lower()}-color-guide'
oebps = {}
items, spine = [], []
items.append('<item id="cover-img" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>')
for i, (nm, alt) in enumerate(pages):
    items.append(f'<item id="img{i}" href="images/{nm}.jpg" media-type="image/jpeg"/>')
    items.append(f'<item id="pg{i}" href="text/{nm}.xhtml" media-type="application/xhtml+xml"/>')
    spine.append(f'<itemref idref="pg{i}"/>')
    oebps[f'text/{nm}.xhtml'] = f'''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en"><head><title>{html.escape(alt)}</title>
<meta name="viewport" content="width={W}, height={H}"/><style>html,body{{margin:0;padding:0}}img{{width:{W}px;height:{H}px;display:block}}</style></head>
<body><img src="../images/{nm}.jpg" alt="{html.escape(alt)}"/></body></html>'''
nav_items = ''.join(f'<li><a href="text/{nm}.xhtml">{html.escape(alt)}</a></li>' for nm, alt in pages)
oebps['nav.xhtml'] = f'''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en"><head><title>Contents</title></head>
<body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol>{nav_items}</ol></nav></body></html>'''
opf = f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">{uid}</dc:identifier>
<dc:title>{html.escape(title)}</dc:title>
<dc:creator>Kapi's World Trip</dc:creator>
<dc:language>en</dc:language>
<dc:publisher>Kapi's World Trip</dc:publisher>
<dc:description>A full-color companion guide showing how to color every page of the Kapi's World Trip: {country} coloring book.</dc:description>
<meta property="dcterms:modified">2026-12-10T00:00:00Z</meta>
<meta property="rendition:layout">pre-paginated</meta>
<meta property="rendition:orientation">portrait</meta>
<meta property="rendition:spread">none</meta>
<meta name="cover" content="cover-img"/>
<meta name="original-resolution" content="{W}x{H}"/>
</metadata>
<manifest>
<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
{chr(10).join(items)}
</manifest>
<spine>{chr(10).join(spine)}</spine>
</package>'''
epub = f'{out}/Kapis_World_Trip_{country}_Color_Guide.epub'
with zipfile.ZipFile(epub, 'w') as z:
    z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
    z.writestr('META-INF/container.xml', '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    z.writestr('OEBPS/content.opf', opf)
    for k, v in oebps.items(): z.writestr(f'OEBPS/{k}', v)
    z.write(f'{out}/cover.jpg', 'OEBPS/images/cover.jpg')
    for nm, _ in pages: z.write(f'{pgdir}/{nm}.jpg', f'OEBPS/images/{nm}.jpg')

# 미리보기 PDF
ims = [Image.open(f'{pgdir}/{nm}.jpg').convert('RGB') for nm, _ in pages]
ims[0].save(f'{out}/Kapis_World_Trip_{country}_Color_Guide_preview.pdf', save_all=True, append_images=ims[1:], resolution=150)
print('pages', len(pages), 'epub', os.path.getsize(epub) // 1024, 'KB')
