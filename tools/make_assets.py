"""Generate BiliDownloader (MGX Edition) icon and placeholder assets."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(ROOT, "icon")
RES_DIR = os.path.join(ROOT, "src", "resources")
os.makedirs(ICON_DIR, exist_ok=True)
os.makedirs(RES_DIR, exist_ok=True)


def font(size):
    for path in (
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/segoeuib.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def build_icon(size=256):
    """Modern rounded-square icon: indigo->teal diagonal gradient with a white
    circular download glyph (ring + arrow). Distinct from the original
    BiliDownloader pink-circle style on purpose."""
    SS = 4  # supersample
    big = size * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))

    # Diagonal gradient: deep indigo -> vivid teal
    c0 = (79, 70, 229)    # indigo
    c1 = (16, 185, 159)   # teal
    grad = Image.new("RGBA", (big, big))
    gd = ImageDraw.Draw(grad)
    for y in range(big):
        row = Image.new("RGBA", (big, 1))
        rd = ImageDraw.Draw(row)
        for x in range(big):
            t = (x + y) / (2.0 * (big - 1))
            rd.point((x, 0), fill=(int(c0[0] + (c1[0] - c0[0]) * t),
                                   int(c0[1] + (c1[1] - c0[1]) * t),
                                   int(c0[2] + (c1[2] - c0[2]) * t), 255))
        grad.paste(row, (0, y))
    # Rounded-square mask (app-icon style, not a circle like the original)
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [2 * SS, 2 * SS, big - 2 * SS, big - 2 * SS], radius=int(big * 0.225), fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)

    s = big / 256.0
    P = lambda v: int(round(v * s))
    W = (255, 255, 255, 255)
    cx, cy = 128, 128

    # Circular ring (download progress feel)
    r = 64
    d.ellipse([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], outline=W, width=int(16 * s))

    # Download arrow through the ring: shaft + head
    aw = 14  # shaft half-width
    d.rectangle([P(cx - aw), P(cy - 38), P(cx + aw), P(cy + 6)], fill=W)
    d.polygon([(P(cx - 30), P(cy + 0)), (P(cx + 30), P(cy + 0)), (P(cx), P(cy + 34))], fill=W)

    # Base tray under the ring (grounded download symbol)
    d.rounded_rectangle([P(cx - 40), P(cy + 80), P(cx + 40), P(cy + 94)], radius=int(7 * s), fill=W)

    return img.resize((size, size), Image.Resampling.LANCZOS)


def build_placeholder():
    w, h = 480, 300
    img = Image.new("RGB", (w, h), (246, 247, 251))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=(int(247 - 8 * t), int(241 - 6 * t), int(245 - 2 * t)))
    d.rounded_rectangle([24, 24, w - 24, h - 24], radius=18, outline=(236, 190, 204), width=3)
    d.ellipse([198, 92, 282, 176], fill=(251, 114, 153))
    d.polygon([(228, 122), (228, 148), (262, 135)], fill=(255, 255, 255))
    d.text((w // 2, 214), "VideoDownloader", font=font(20), fill=(150, 120, 132), anchor="mm")
    return img


def build_spin_arrows():
    """Tiny chevron icons for QSpinBox up/down buttons (supersampled)."""
    for direction in ("up", "down"):
        scale = 4
        w, h = 10 * scale, 6 * scale
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pts = ([(1 * scale, 5 * scale), (5 * scale, 1 * scale), (9 * scale, 5 * scale)]
               if direction == "up" else
               [(1 * scale, 1 * scale), (5 * scale, 5 * scale), (9 * scale, 1 * scale)])
        d.line(pts, fill=(138, 148, 170, 255), width=2 * scale, joint="curve")
        img.resize((10, 6), Image.Resampling.LANCZOS).save(os.path.join(RES_DIR, "arrow_{}.png".format(direction)))


if __name__ == "__main__":
    icon = build_icon()
    icon.save(os.path.join(ICON_DIR, "icon.png"))
    icon.save(os.path.join(ICON_DIR, "icon.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    build_placeholder().save(os.path.join(RES_DIR, "placeholder.png"))
    build_spin_arrows()
    print("assets generated")
