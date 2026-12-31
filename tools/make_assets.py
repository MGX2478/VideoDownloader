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
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Gradient rounded background
    grad = Image.new("RGBA", (size, size))
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / max(1, size - 1)
        r = int(251 + (255 - 251) * t)
        g = int(114 + (150 - 114) * t)
        b = int(153 + (176 - 153) * t)
        gd.line([(0, y), (size, y)], fill=(r, g, b, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([6, 6, size - 6, size - 6], radius=int(size * 0.22), fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)

    s = size / 256.0
    P = lambda v: int(round(v * s))
    # TV body
    box = [P(48), P(66), P(208), P(186)]
    d.rounded_rectangle(box, radius=P(26), outline=(255, 255, 255, 255), width=max(1, P(11)))
    # Antennas
    d.line([(P(92), P(66)), (P(74), P(36))], fill=(255, 255, 255, 255), width=max(1, P(10)))
    d.line([(P(164), P(66)), (P(182), P(36))], fill=(255, 255, 255, 255), width=max(1, P(10)))
    # Eyes
    d.rounded_rectangle([P(92), P(106), P(108), P(130)], radius=P(7), fill=(255, 255, 255, 255))
    d.rounded_rectangle([P(148), P(106), P(164), P(130)], radius=P(7), fill=(255, 255, 255, 255))
    # Download arrow
    d.line([(P(128), P(126)), (P(128), P(170))], fill=(255, 255, 255, 255), width=max(1, P(11)))
    d.polygon(
        [(P(104), P(150)), (P(152), P(150)), (P(128), P(180))],
        fill=(255, 255, 255, 255),
    )
    # MGX badge
    badge = [P(90), P(202), P(166), P(232)]
    d.rounded_rectangle(badge, radius=P(12), fill=(255, 255, 255, 235))
    d.text((P(128), P(217)), "MGX", font=font(max(10, P(18))), fill=(233, 78, 121, 255), anchor="mm")
    return img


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
    d.text((w // 2, 214), "BiliDownloader  ·  MGX", font=font(20), fill=(150, 120, 132), anchor="mm")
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
