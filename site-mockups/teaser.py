from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H = 1920, 1080
INTER = "/home/shanerunham/homelab/inspect-bot/hq/Inter.ttf"
PINK, INK, DIM = (255, 45, 111), (244, 244, 246), (165, 165, 175)
def font(size, weight="Bold"):
    f = ImageFont.truetype(INTER, size)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f
def tracked(d, xy, text, f, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill); x += d.textlength(ch, font=f) + track
    return x
# background: near-black with a soft pink glow behind the devices
bg = Image.new("RGB", (W, H), (9, 9, 12))
glow = Image.new("RGB", (W, H), (0, 0, 0)); g = ImageDraw.Draw(glow)
g.ellipse((900, 120, 1900, 1020), fill=(140, 20, 60))
bg = Image.blend(bg, glow.filter(ImageFilter.GaussianBlur(260)), 0.75)
img = bg.convert("RGBA")
def shadow(img, box, r, blur=34, alpha=210, off=24):
    x0, y0, x1, y1 = box
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + off, x1, y1 + off), r, fill=(0, 0, 0, alpha))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
# --- laptop
scr = Image.open("teaser-pc.png").convert("RGB").resize((920, 575), Image.LANCZOS)
lx, ly, pad = 905, 190, 16
lid = (lx - pad, ly - pad, lx + 920 + pad, ly + 575 + pad)
shadow(img, (lid[0], lid[1], lid[2], lid[3] + 30), 22)
d = ImageDraw.Draw(img)
d.rounded_rectangle(lid, 22, fill=(22, 22, 27), outline=(58, 58, 66), width=2)
img.paste(scr, (lx, ly))
base = [(lid[0] - 50, lid[3] + 4), (lid[2] + 50, lid[3] + 4), (lid[2] + 26, lid[3] + 30), (lid[0] - 26, lid[3] + 30)]
d.polygon(base, fill=(34, 34, 40)); d.line(base[:2], fill=(70, 70, 80), width=2)
d.rounded_rectangle(((lid[0] + lid[2]) // 2 - 70, lid[3] + 4, (lid[0] + lid[2]) // 2 + 70, lid[3] + 12), 4, fill=(22, 22, 27))
# --- phones (full screens incl. the bottom bar)
def phone(path, h):
    shot = Image.open(path).convert("RGB")
    w = int(h * shot.width / shot.height)
    shot = shot.resize((w, h), Image.LANCZOS)
    bez, r = 11, 40
    fr = Image.new("RGBA", (w + 2 * bez, h + 2 * bez), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((0, 0, fr.width - 1, fr.height - 1), r + bez, fill=(20, 20, 25, 255), outline=(70, 70, 80, 255), width=2)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    fr.paste(shot, (bez, bez), m)
    ImageDraw.Draw(fr).rounded_rectangle((fr.width // 2 - 34, bez + 10, fr.width // 2 + 34, bez + 30), 10, fill=(8, 8, 10, 255))
    return fr
for path, h, x, y in (("teaser-home.png", 640, 800, 360), ("teaser-me.png", 600, 1565, 420)):
    fr = phone(path, h)
    shadow(img, (x, y, x + fr.width, y + fr.height), 50, blur=30, alpha=230, off=20)
    img.paste(fr, (x, y), fr)
# --- text
d = ImageDraw.Draw(img)
logo = Image.open("/home/shanerunham/homelab/inspect-bot/assets/server_icon.png").convert("RGBA").resize((76, 76), Image.LANCZOS)
lm = Image.new("L", (76, 76), 0); ImageDraw.Draw(lm).ellipse((0, 0, 75, 75), fill=255)
img.paste(logo, (110, 200), lm)
f = font(54, "Black"); d.text((204, 207), "DPGS", font=f, fill=INK); d.text((204 + d.textlength("DPGS ", font=f), 207), "HQ", font=f, fill=PINK)
tracked(d, (112, 340), "COMING SOON", font(26, "Bold"), PINK, 6)
hf = font(84, "Black")
d.text((106, 384), "The crew app", font=hf, fill=INK)
d.text((106, 482), "is almost here.", font=hf, fill=INK)
ff = font(34, "Medium")
for k, (t1, t2) in enumerate([("Your rider card", "and plate"), ("The weekly leaderboard,", "live"), ("Who's in voice,", "right now")]):
    y = 650 + k * 62
    d.rounded_rectangle((112, y + 13, 124, y + 25), 3, fill=PINK)
    x = 146; d.text((x, y), t1, font=font(34, "SemiBold"), fill=INK)
    d.text((x + d.textlength(t1 + " ", font=font(34, "SemiBold")), y), t2, font=ff, fill=DIM)
d.text((112, 880), "Phone, tablet and PC", font=font(28, "Medium"), fill=(120, 120, 130))
img.convert("RGB").save("teaser2.png", optimize=True)
print("ok")
