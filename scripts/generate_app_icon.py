import math, pathlib, struct, zlib

W = H = 512
raw = bytearray()

def dist_seg(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    c1 = vx * wx + vy * wy
    if c1 <= 0: return math.hypot(px - ax, py - ay)
    c2 = vx * vx + vy * vy
    if c2 <= c1: return math.hypot(px - bx, py - by)
    t = c1 / c2
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))

def in_shield(x, y):
    if y < 104 or y > 416: return False
    if y <= 152:
        hw = 132.0 * (0.45 + 0.55 * (y - 104.0) / 48.0)
    elif y <= 272:
        hw = 132.0
    else:
        t = (y - 272.0) / 144.0
        hw = 132.0 * max(0.0, 1.0 - t * t)
    return abs(x - 256.0) <= hw

for y in range(H):
    raw.append(0)
    for x in range(W):
        dx = max(abs(x - 255.5) - 144.0, 0.0)
        dy = max(abs(y - 255.5) - 144.0, 0.0)
        d = math.hypot(dx, dy) - 96.0
        if d > 1.5:
            raw.extend((0, 0, 0, 0))
            continue
        alpha = 255 if d < -0.5 else int(max(0.0, min(1.0, 0.75 - d * 0.5)) * 255)
        t = (x + y) / (W + H - 2.0)
        r = int(79 * (1 - t) + 6 * t)
        g = int(70 * (1 - t) + 182 * t)
        b = int(229 * (1 - t) + 212 * t)
        if in_shield(x, y):
            r, g, b = 255, 255, 255
            d_chk = min(dist_seg(x, y, 204, 262, 242, 302), dist_seg(x, y, 242, 302, 316, 218))
            if d_chk <= 16.5:
                r, g, b = 79, 70, 229
        raw.extend((r, g, b, alpha))

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
out = pathlib.Path("frontend-ui/src-tauri/icons/source-logo.png")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(png)
print(f"Generated {out} ({len(png)} bytes)")
