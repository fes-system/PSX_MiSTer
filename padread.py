"""Read the eight 16-bit rows FES Pad View draws, at any whole scale and position."""
import subprocess
def rgb(path, crop=None):
    size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout.strip().split(",")
    w, h = int(size[0]), int(size[1]); vf = ["-vf", "crop=%d:%d:0:0" % crop] if crop else []
    if crop: w, h = crop
    d = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), *vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    assert len(d) == w * h; return d, w, h
def read(path, crop=None):
    d, w, h = rgb(path, crop)
    top = next((y for y in range(h) if sum(v > 200 for v in d[y * w:(y + 1) * w]) >= w // 20), None)
    if top is None: return None
    line = d[(top + 2) * w:(top + 3) * w]; lit = [x for x, v in enumerate(line) if v > 200]
    left, right = lit[0], lit[-1]; sx = (right - left + 1) / 236
    n = top
    while n < h and d[n * w + left + 2] > 200: n += 1
    sy = (n - top) / 16
    if not (.7 < sx < 4.5 and .7 < sy < 4.5): return None
    rows = []
    for k in range(8):
        v = 0
        for i in range(16):
            x = int(left + (15 * i + 5.5) * sx); y = int(top + (22 * k + 8) * sy)
            if y >= h or x >= w: return None
            p = d[y * w + x]
            if p > 200: v = v << 1 | 1
            elif 40 < p < 100: v <<= 1
            else: return None
        rows.append(v)
    return rows if rows[0] == 0xA5C3 else None
