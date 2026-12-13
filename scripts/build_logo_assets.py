"""Tách logo Cá Về (xanh trên nền trắng, JPEG) thành bộ PNG nền trong suốt + biểu tượng app."""
import sys
from collections import deque
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], sys.argv[2]
BLUE = (0, 112, 158)
im = Image.open(SRC).convert("RGB"); W, H = im.size
L = im.convert("L"); lp = L.load()
LB = 84
alpha = L.point(lambda v: max(0, min(255, round((255 - v) * 255 / (255 - LB)))))
# nhãn mảng liền trên mặt nạ ngưỡng
mask = [[lp[x, y] < 170 for x in range(W)] for y in range(H)]
lab = [[0] * W for _ in range(H)]; boxes = {}; n = 0
for y in range(H):
    for x in range(W):
        if mask[y][x] and not lab[y][x]:
            n += 1; q = deque([(x, y)]); lab[y][x] = n; x0 = x1 = x; y0 = y1 = y
            while q:
                cx, cy = q.popleft()
                x0, x1, y0, y1 = min(x0, cx), max(x1, cx), min(y0, cy), max(y1, cy)
                for nx, ny in ((cx+1, cy), (cx-1, cy), (cx, cy+1), (cx, cy-1)):
                    if 0 <= nx < W and 0 <= ny < H and mask[ny][nx] and not lab[ny][nx]:
                        lab[ny][nx] = n; q.append((nx, ny))
            boxes[n] = (x0, y0, x1, y1)
TEXT_TOP = 785
word_ids = {i for i, b in boxes.items() if b[1] >= TEXT_TOP}
def part(ids):
    m = Image.new("L", (W, H), 0); mp = m.load()
    for y in range(H):
        row = lab[y]
        for x in range(W):
            if row[x] in ids: mp[x, y] = 255
    m = m.filter(ImageFilter.MaxFilter(5))  # ôm cả viền khử răng cưa
    from PIL import ImageChops
    return ImageChops.multiply(alpha, m)
def colored(a, rgb):
    img = Image.new("RGBA", (W, H), rgb + (0,)); img.putalpha(a); return img.crop(a.getbbox())
def square(img, size, pad, bg=None):
    s = round(size * (1 - 2 * pad)); w, h = img.size; k = s / max(w, h)
    r = img.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    c = Image.new("RGBA", (size, size), bg or (0, 0, 0, 0))
    c.alpha_composite(r, ((size - r.width) // 2, (size - r.height) // 2)); return c
all_ids = set(boxes); mark_ids = all_ids - word_ids
parts = {"full": part(all_ids), "mark": part(mark_ids), "wordmark": part(word_ids)}
for name, a in parts.items():
    for suffix, rgb in (("", BLUE), ("-white", (255, 255, 255))):
        img = colored(a, rgb)
        if name == "wordmark":
            img.save(f"{OUT}/logo-{name}{suffix}.png", optimize=True)
        else:
            square(img, 1024, 0.04).save(f"{OUT}/logo-{name}{suffix}.png", optimize=True)
full = colored(parts["full"], BLUE); mark = colored(parts["mark"], BLUE)
WHITE = (255, 255, 255, 255)
square(full, 512, 0.08, WHITE).convert("RGB").save(f"{OUT}/icon-512.png", optimize=True)
square(full, 192, 0.08, WHITE).convert("RGB").save(f"{OUT}/icon-192.png", optimize=True)
square(full, 512, 0.16, WHITE).convert("RGB").save(f"{OUT}/icon-maskable-512.png", optimize=True)
square(full, 180, 0.08, WHITE).convert("RGB").save(f"{OUT}/apple-touch-icon.png", optimize=True)
fav = square(mark, 256, 0.04)
fav.save(f"{OUT}/favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
square(mark, 64, 0.02).save(f"{OUT}/favicon-64.png", optimize=True)
mark_160 = Image.new("RGBA", (160, 160), BLUE + (0,))
mark_160.putalpha(square(mark, 160, 0.04).getchannel("A"))
mark_160.save(f"{OUT}/logo-mark-160.png", optimize=True)
og = Image.new("RGBA", (1200, 630), WHITE); f = square(full, 560, 0.0)
og.alpha_composite(f, ((1200 - 560) // 2, (630 - 560) // 2)); og.convert("RGB").save(f"{OUT}/og-image.png", optimize=True)
print("components", n, "word", len(word_ids))
