#!/usr/bin/env python3
"""
Builds the animated media for the profile from two rain videos.

  python scripts/make_media.py hero  path/to/city-rain.mp4    -> assets/hero.webp
  python scripts/make_media.py cards path/to/glass-rain.mp4   -> assets/card-*.webp

Needs ffmpeg (with libwebp) and Pillow. Videos are looped seamlessly by
cross-fading the end into the start.
"""
import math, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONT_DIRS = ["/usr/share/fonts/opentype/inter", os.path.join(ROOT, "scripts", "fonts")]


def font(name, size):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def rounded_mask(w, h, r, path):
    s = 4
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=r * s, fill=255)
    m.resize((w, h), Image.LANCZOS).save(path)


def shadowed(img, txt, blur, strength):
    a = txt.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * strength))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 255))
    sh.putalpha(a)
    return Image.alpha_composite(Image.alpha_composite(img, sh), txt)


def loop_filter(start, length, fade):
    return (f"split[a][b];[a]trim=start={start}:end={start + length},setpts=PTS-STARTPTS[A];"
            f"[b]trim=start={start - fade}:end={start},setpts=PTS-STARTPTS[B];"
            f"[A][B]xfade=transition=fade:duration={fade}:offset={length - fade}")


def encode(args, out, quality):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-an", "-c:v", "libwebp_anim", "-quality", str(quality),
                    "-compression_level", "6", "-loop", "0", out], check=True)
    print("wrote", os.path.basename(out), os.path.getsize(out) // 1024, "KB")


# ── hero ───────────────────────────────────────────────────────────────────
HW, HH = 1200, 400
TAGS = [("lucide-server", "Backend"), ("lucide-binary", "Reverse engineering"), ("lucide-gamepad-2", "Game modding")]


def lucide(name, px, color):
    import cairosvg, io
    src = open(os.path.join(ROOT, "scripts", "icons", name + ".svg"), encoding="utf-8").read()
    src = src.replace("currentColor", color).replace('stroke-width="2"', 'stroke-width="1.75"')
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=src.encode(), output_width=px, output_height=px))).convert("RGBA")


def hero_overlays(tmp):
    s = 2
    W, H = HW * s, HH * s
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # soft darkening on the left + gentle vignette, so the text reads without a box
    shade = Image.new("L", (W, 1))
    for x in range(W):
        q = x / W
        shade.putpixel((x, 0), int(150 * max(0.0, 1 - q / 0.7) ** 1.5))
    dark = Image.new("RGBA", (W, H), (3, 5, 10, 255))
    dark.putalpha(shade.resize((W, H)))
    img = Image.alpha_composite(img, dark)
    vig = Image.new("L", (W, H), 90)
    ImageDraw.Draw(vig).ellipse([-W * 0.2, -H * 0.6, W * 1.2, H * 1.6], fill=0)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    v = Image.new("RGBA", (W, H), (2, 4, 8, 255))
    v.putalpha(vig)
    img = Image.alpha_composite(img, v)

    # name
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    d.text((70 * s, 98 * s), "Ajaxfnc", font=font("InterDisplay-Bold.otf", 96 * s), fill=(246, 248, 252, 255))
    img = shadowed(img, txt, 14 * s, 0.5)

    # glass pills
    f = font("Inter-Medium.otf", 16 * s)
    pm = Image.new("L", (W, H), 0)
    glass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd, md = ImageDraw.Draw(glass), ImageDraw.Draw(pm)
    x, y, ph = 74 * s, 236 * s, 40 * s
    for icon_name, label in TAGS:
        tw = gd.textlength(label, font=f)
        pw = int(16 * s + 18 * s + 10 * s + tw + 18 * s)
        box = [x, y, x + pw, y + ph]
        md.rounded_rectangle(box, radius=ph // 2, fill=255)
        gd.rounded_rectangle(box, radius=ph // 2, fill=(255, 255, 255, 22), outline=(255, 255, 255, 58), width=2)
        ic = lucide(icon_name, 18 * s, "#e9eef5")
        glass.alpha_composite(ic, (x + 16 * s, y + (ph - 18 * s) // 2))
        gd.text((x + 16 * s + 18 * s + 10 * s, y + ph // 2), label, font=f, fill=(236, 241, 247, 255), anchor="lm")
        x += pw + 12 * s
    img = Image.alpha_composite(img, glass)
    pm.resize((HW, HH), Image.LANCZOS).save(os.path.join(tmp, "panel_mask.png"))
    img.resize((HW, HH), Image.LANCZOS).save(os.path.join(tmp, "hero_over.png"))
    rounded_mask(HW, HH, 18, os.path.join(tmp, "hero_round.png"))


def hero(src):
    tmp = tempfile.mkdtemp()
    hero_overlays(tmp)
    fc = (f"[0:v]fps=24,crop=1920:640:0:250,scale={HW}:{HH}:flags=lanczos,{loop_filter(1.2, 8.5, 1.2)},split[base][bl];"
          f"[bl]gblur=sigma=10,eq=brightness=-0.04:saturation=1.1[blur];[1:v]format=gray[pm];[blur][pm]alphamerge[glass];"
          f"[base][glass]overlay=0:0[g];[g][2:v]overlay=0:0:shortest=1,format=rgba[v];[3:v]format=gray[rm];[v][rm]alphamerge")
    encode(["-i", src, "-loop", "1", "-i", os.path.join(tmp, "panel_mask.png"), "-loop", "1", "-i",
            os.path.join(tmp, "hero_over.png"), "-loop", "1", "-i", os.path.join(tmp, "hero_round.png"),
            "-filter_complex", fc, "-t", "8.5"], os.path.join(ROOT, "assets", "banner.webp"), 48)


# ── cards ──────────────────────────────────────────────────────────────────
CW, CH = 840, 266
CARDS = [
    # file, crop centre (x, y) on 3840x2160, mirror, tilt (degrees), title, lines, stack
    ("project-summitbl.webp", 1100, 520, False, 0, "SummitBL",
     ["Fortnite lobby bot and bot lobbies service,", "built on Epic Games APIs."], "TypeScript  ·  Rust  ·  Closed source"),
    ("project-onyx.webp", 2850, 420, True, 0, "Onyx",
     ["Co-developing an OGFN project to bring", "back Fortnite Chapter 3 Season 3."], "Fortnite  ·  Backend"),
    ("project-juicevault.webp", 1500, 1450, False, -7, "JuiceVault",
     ["Multi-platform app for archiving and playing", "unreleased Juice WRLD music."], "Web  ·  Desktop  ·  Mobile"),
    ("project-nex.webp", 2900, 1500, True, 7, "Nex",
     ["Discord bot for managing and using", "your Fortnite accounts."], "Node.js  ·  Discord"),
]
CROP_W = 1600
CROP_H = round(CROP_W * CH / CW)


def card_overlay(title, lines, stack, path):
    s = 2
    W, H = CW * s, CH * s
    shade = Image.new("L", (W, 1))
    for x in range(W):
        q = x / W
        shade.putpixel((x, 0), int(200 * max(0.0, 1 - q / 0.85) ** 1.3 + 35))
    dark = Image.new("RGBA", (W, H), (3, 7, 11, 255))
    dark.putalpha(shade.resize((W, H)))
    img = dark
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle([1, 1, W - 2, H - 2], radius=18 * s, outline=(255, 255, 255, 34), width=2)
    img = Image.alpha_composite(img, g)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    d.text((48 * s, 42 * s), title, font=font("InterDisplay-Bold.otf", 36 * s), fill=(244, 246, 250, 255))
    for k, ln in enumerate(lines):
        d.text((50 * s, (102 + k * 30) * s), ln, font=font("Inter-Regular.otf", 20 * s), fill=(208, 218, 226, 240))
    d.text((50 * s, (102 + len(lines) * 30 + 22) * s), stack, font=font("Inter-Medium.otf", 17 * s), fill=(150, 170, 180, 235))
    d.text(((CW - 44) * s, 44 * s), "↗", font=font("Inter-Regular.otf", 24 * s), fill=(225, 232, 238, 170), anchor="ra")
    img = shadowed(img, txt, 6 * s, 0.6)
    img.resize((CW, CH), Image.LANCZOS).save(path)


def cards(src):
    tmp = tempfile.mkdtemp()
    rounded_mask(CW, CH, 18, os.path.join(tmp, "round.png"))
    only = sys.argv[3:] if len(sys.argv) > 3 else None
    for fname, cx, cy, mirror, tilt, title, lines, stack in CARDS:
        if only and fname not in only:
            continue
        ov = os.path.join(tmp, fname + ".png")
        card_overlay(title, lines, stack, ov)
        th = math.radians(abs(tilt))
        bw = int(CROP_W * math.cos(th) + CROP_H * math.sin(th)) + 8
        bh = int(CROP_W * math.sin(th) + CROP_H * math.cos(th)) + 8
        bw, bh = bw + bw % 2, bh + bh % 2
        x, y = max(0, min(3840 - bw, cx - bw // 2)), max(0, min(2160 - bh, cy - bh // 2))
        geo = f"crop={bw}:{bh}:{x}:{y}"
        if mirror:
            geo += ",hflip"
        if tilt:
            geo += f",rotate={math.radians(tilt):.5f}:ow=iw:oh=ih"
        geo += f",crop={CROP_W}:{CROP_H}:(iw-{CROP_W})/2:(ih-{CROP_H})/2,scale={CW}:{CH}:flags=lanczos,fps=20"
        fc = (f"[0:v]{geo},{loop_filter(1.0, 7.0, 1.0)}[l];[l][1:v]overlay=0:0:shortest=1,format=rgba[v];"
              f"[2:v]format=gray[m];[v][m]alphamerge")
        encode(["-t", "8.5", "-i", src, "-loop", "1", "-i", ov, "-loop", "1", "-i", os.path.join(tmp, "round.png"),
                "-filter_complex", fc, "-t", "7"], os.path.join(ROOT, "assets", fname), 60)


if __name__ == "__main__":
    {"hero": hero, "cards": cards}[sys.argv[1]](sys.argv[2])  # cards: optional file names after the video to build only those
