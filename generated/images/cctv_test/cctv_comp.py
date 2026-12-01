import random, sys
from PIL import Image, ImageFilter, ImageDraw, ImageFont, ImageEnhance, ImageOps
D = sys.argv[1]
plate = Image.open(D+'/canteen_cctv_plate.png').convert('RGBA')
W, H = plate.size

def cut(path):
    im = Image.open(path).convert('RGBA')
    return im.crop(im.getbbox())

def place(base, person, feet_xy, height):
    p = person.resize((int(person.width*height/person.height), height), Image.LANCZOS)
    # match lighting: slightly darker, cooler
    rgb = ImageEnhance.Brightness(p.convert('RGB')).enhance(0.82)
    rgb = ImageEnhance.Color(rgb).enhance(0.7)
    p = Image.merge('RGBA', (*rgb.split(), p.split()[3]))
    x, y = feet_xy[0]-p.width//2, feet_xy[1]-p.height
    sh = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sh)
    sw = int(p.width*0.9)
    d.ellipse([feet_xy[0]-sw//2, feet_xy[1]-height//22, feet_xy[0]+sw//2, feet_xy[1]+height//22], fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(height//25))
    base = Image.composite(Image.new('RGBA', (W, H), (0,0,0,255)), base, sh)
    base.alpha_composite(p, (x, y))
    return base, (x, y, x+p.width, y+p.height), p

nara = cut(D+'/nara_cutout.png'); boy = cut(D+'/boy_cutout.png')
comp = plate.copy()
comp, nbox, nimg = place(comp, nara, (1520, 930), 300)
comp, bbox, _ = place(comp, boy, (2150, 1290), 420)
comp.convert('RGB').save(D+'/canteen_cctv_composite_raw.png')

def cctv(img):
    g = img.convert('RGB')
    g = ImageEnhance.Color(g).enhance(0.25)
    g = ImageEnhance.Contrast(g).enhance(1.15)
    r, gg, b = g.split()
    g = Image.merge('RGB', (r.point(lambda v: v*0.92), gg, b.point(lambda v: v*0.95)))
    g = g.resize((W//2, H//2), Image.BILINEAR).resize((W, H), Image.BILINEAR)  # soften like low-res CCTV
    noise = Image.effect_noise((W, H), 28).convert('RGB')
    g = Image.blend(g, noise, 0.07)
    sl = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sl)
    for yy in range(0, H, 4): d.line([(0, yy), (W, yy)], fill=40)
    g = Image.composite(Image.new('RGB', (W, H), (0,0,0)), g, sl)
    vg = Image.new('L', (W, H), 0); d = ImageDraw.Draw(vg)
    d.ellipse([-W*0.15, -H*0.2, W*1.15, H*1.2], fill=255)
    vg = ImageOps.invert(vg.filter(ImageFilter.GaussianBlur(220))).point(lambda v: int(v*0.75))
    g = Image.composite(Image.new('RGB', (W, H), (0,0,0)), g, vg)
    return g

font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 46)
def hud(g):
    d = ImageDraw.Draw(g)
    for dx, dy, col in ((3,3,(0,0,0)), (0,0,(230,235,230))):
        d.text((60+dx, 50+dy), 'CAM 04  CANTEEN', font=font, fill=col)
        d.text((W-560+dx, 50+dy), 'WED  12:41:07', font=font, fill=col)
        d.text((60+dx, H-100+dy), 'FREE PERIOD 1', font=font, fill=col)
    d.ellipse([W-640, 62, W-610, 92], fill=(220, 40, 40))
    d.text((W-600, 50), 'REC', font=font, fill=(220,40,40)) if False else None
    return g

base = hud(cctv(comp))
base.save(D+'/canteen_cctv_composite.png')

# UI version: markers
ui = base.copy().convert('RGBA'); d = ImageDraw.Draw(ui)
teal = (110, 240, 215, 255)
# unknown boy: ? marker
cx = (bbox[0]+bbox[2])//2; top = bbox[1]-40
d.ellipse([cx-46, top-92, cx+46, top], outline=teal, width=6, fill=(10,30,30,200))
qf = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 70)
d.text((cx, top-46), '?', font=qf, fill=teal, anchor='mm')
# known Nara: face icon
fc = nara.crop((290, 130, 610, 450)); bg = Image.new('RGBA', fc.size, (30,40,40,255)); bg.alpha_composite(fc); face = bg.convert('RGB').resize((96, 96), Image.LANCZOS)
mask = Image.new('L', (96, 96), 0); ImageDraw.Draw(mask).ellipse([0,0,95,95], fill=255)
cx = (nbox[0]+nbox[2])//2; top = nbox[1]-30
ui.paste(face, (cx-48, top-96), mask)
d.ellipse([cx-52, top-100, cx+52, top+4], outline=(240, 190, 90, 255), width=6)
lf = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 34)
d.text((cx, top+26), 'Nara', font=lf, fill=(240,190,90,255), anchor='mm')
# object hotspot: water tank
d.ellipse([1800-38, 380-38, 1800+38, 380+38], outline=teal, width=6)
d.text((1800, 380), '?', font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 50), fill=teal, anchor='mm')
ui.convert('RGB').save(D+'/canteen_cctv_composite_ui.png')
for n in ['canteen_cctv_composite.png', 'canteen_cctv_composite_ui.png']:
    im = Image.open(D+'/'+n); im.thumbnail((1280,1280)); im.save(sys.argv[2]+'/'+n.replace('.png','_small.jpg'), quality=88)
print('ok', nbox, bbox)
