"""Lossless TIFF and sRGB JPEG for the print shop, 300 dpi (600 dpi below 1 m of width), plus a small preview to look at.
  TREE=<definition.json> python export.py [--preview-only]     (reads <definition>_<size>cm.pdf written by tree.py)"""
import os, re, sys, tempfile
import numpy as np
from PIL import Image, ImageCms
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from treedata import NAME, DIR
import tools

PDF = re.compile(re.escape(NAME) + r"_[\d.]+x[\d.]+cm(_bleed_[\d.]+mm)?\.pdf")
pdfs = [f for f in os.listdir(DIR) if PDF.fullmatch(f)]
if not pdfs: sys.exit("Run tree.py first.")
n = os.path.join(DIR, max(pdfs, key=lambda f: os.path.getmtime(os.path.join(DIR, f)))[:-4])      # the one tree.py wrote last
if "--preview-only" in sys.argv:
    tools.run(["pdftoppm", "-scale-to", "2400", "-jpeg", "-jpegopt", "quality=88", "-singlefile", n + ".pdf", n + "_preview"], "Making the preview")
    sys.exit(print(os.path.basename(n) + "_preview.jpg"))
W, H = map(float, re.search(r"_([\d.]+)x([\d.]+)cm", os.path.basename(n)).groups())
BLEED = float((re.search(r"_bleed_([\d.]+)mm", os.path.basename(n)) or [0, 0])[1])
DPI = 600 if W < 100 else 300
PX, PY = round((W + BLEED / 5) / 2.54 * DPI), round((H + BLEED / 5) / 2.54 * DPI)      # exact pixel size
Image.MAX_IMAGE_PIXELS = max(Image.MAX_IMAGE_PIXELS or 0, int(PX * PY * 1.1))          # the page is big on purpose, nothing more
with tempfile.TemporaryDirectory(prefix="_export_", dir=DIR) as d:
    tools.run(["pdftoppm", "-r", str(DPI), "-png", "-singlefile", n + ".pdf", os.path.join(d, "page")], "Rendering the PDF")
    with Image.open(os.path.join(d, "page.png")) as im:
        a = np.asarray(im.convert("RGB"))[:PY, :PX]
if PY - a.shape[0] > 4 or PX - a.shape[1] > 4:                     # the PDF is sized in points, a few pixels may be missing
    sys.exit(f"The rendered page is {a.shape[1]} x {a.shape[0]} px, expected {PX} x {PY} px.")
icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
Image.fromarray(a).save(n + ".tif", compression="tiff_lzw", dpi=(DPI, DPI), icc_profile=icc)
# faint noise against banding in the paper gradient; added in strips of rows so the page is never held as floats at once
# (the random numbers come in the same order as in one call, so the result does not depend on the strip height)
rng, out = np.random.default_rng(1), np.empty_like(a)
for y in range(0, a.shape[0], 256):
    noise = rng.normal(0, .7, (min(256, a.shape[0] - y), a.shape[1])).astype(np.float32)
    out[y:y + 256] = np.clip(np.rint(a[y:y + 256].astype(np.float32) + noise[..., None]), 0, 255)
im = Image.fromarray(out)
im.save(n + ".jpg", quality=93, subsampling=0, dpi=(DPI, DPI), icc_profile=icc)
pre = im.copy(); pre.thumbnail((2400, 2400)); pre.save(n + "_preview.jpg", quality=88)
edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
strip = bool((edge.min(axis=-1) >= 254).mean() > .5 and a[a.shape[0] // 2, 3].min() < 250)
print(os.path.basename(n), im.size, DPI, "dpi" + (" | WARNING: white strip along an edge, do not send to print" if strip else ""))
sys.exit(1 if strip else 0)
