import sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
def f(p, s): return ImageFont.truetype(p, s, index=1)
NAVY1, NAVY2 = (22, 48, 84), (36, 86, 140)
GOLD, NAVYT, WHITE = (245, 184, 65), (22, 48, 84), (255, 255, 255)
LIGHT = (205, 222, 240)

def grad(w, h, c1, c2):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    return im

def logo(size):
    s = 4
    im = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W = size * s
    d.rounded_rectangle([0, 0, W - 1, W - 1], radius=int(W * 0.22), fill=GOLD)
    fn = f(B, int(W * 0.34))
    tw = d.textlength("5060", font=fn)
    bb = d.textbbox((0, 0), "5060", font=fn)
    d.text(((W - tw) / 2, W * 0.36 - (bb[3] - bb[1]) / 2 - bb[1]), "5060", font=fn, fill=NAVYT)
    f2 = f(B, int(W * 0.17))
    tw = d.textlength("정보", font=f2)
    bb = d.textbbox((0, 0), "정보", font=f2)
    d.text(((W - tw) / 2, W * 0.70 - (bb[3] - bb[1]) / 2 - bb[1]), "정보", font=f2, fill=NAVYT)
    return im.resize((size, size), Image.LANCZOS)

def chip(d, x, y, text, fn, pad=22, h=50):
    tw = d.textlength(text, font=fn)
    d.rounded_rectangle([x, y, x + tw + pad * 2, y + h], radius=h // 2, fill=GOLD)
    bb = d.textbbox((0, 0), text, font=fn)
    d.text((x + pad, y + (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=fn, fill=NAVYT)
    return x + tw + pad * 2 + 16

# header 1600x400
im = grad(1600, 400, NAVY1, NAVY2)
d = ImageDraw.Draw(im)
for cx, cy, r in [(1450, 60, 120), (1540, 330, 100), (1300, 380, 60)]:
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(70, 120, 175), width=4)
im.paste(logo(180), (80, 110), logo(180))
d.text((300, 95), "About every", font=f(B, 76), fill=WHITE)
x = 300 + d.textlength("About every", font=f(B, 76)) + 18
d.text((x, 122), "세상 모든 정보", font=f(R, 40), fill=LIGHT)
d.text((302, 200), "50·60대 지원금·연금·건강·세금 정보를 쉽게 정리해 드려요", font=f(R, 36), fill=WHITE)
x = 302
for t in ["연금·노후", "지원금·복지", "건강·의료", "세금·절세"]:
    x = chip(d, x, 268, t, f(B, 28))
im.save(f"{OUT}/헤더-배너.png", optimize=True)

# logo / favicon
logo(512).save(f"{OUT}/로고.png", optimize=True)
logo(96).save(f"{OUT}/파비콘.png", optimize=True)
logo(48).save(f"{OUT}/파비콘.ico", sizes=[(48, 48), (32, 32), (16, 16)])

# sidebar intro 600x520
im = grad(600, 520, NAVY1, NAVY2)
d = ImageDraw.Draw(im)
lg = logo(110); im.paste(lg, (40, 36), lg)
d.text((172, 46), "About every", font=f(B, 40), fill=WHITE)
d.text((174, 100), "50·60대를 위한 생활 정보", font=f(R, 26), fill=LIGHT)
items = ["기초연금·국민연금 바뀌는 점", "정부 지원금·복지 신청 방법", "건강검진·예방접종 챙길 것", "연말정산·세금 절약"]
y = 172
for t in items:
    d.ellipse([44, y + 2, 84, y + 42], fill=GOLD)
    d.line([(54, y + 22), (62, y + 31), (76, y + 13)], fill=NAVYT, width=5)
    d.text((104, y), t, font=f(B, 30), fill=WHITE)
    y += 56
d.line([(40, 420), (560, 420)], fill=(70, 120, 175), width=2)
d.text((40, 440), "공식 발표 자료를 기준으로", font=f(R, 26), fill=LIGHT)
d.text((40, 476), "쉽고 정확하게 정리해요", font=f(R, 26), fill=LIGHT)
im.save(f"{OUT}/사이드바-소개.png", optimize=True)
