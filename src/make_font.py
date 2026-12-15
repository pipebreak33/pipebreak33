"""
Run once, locally: subsets Schibsted Grotesk Medium for the README cards.

Writes fonts/schibsted-500.woff (embedded in every card) and
fonts/metrics.json (advance widths, so render.py can measure text
without fontTools). Needs fontTools and the full .ttf.

Author: André Gaudet, 2026-12-15
"""
import json, sys
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

src = Path(sys.argv[1])
out = Path(__file__).parent / "fonts"
out.mkdir(exist_ok=True)

# Latin-1 plus the punctuation a blog title is likely to use.
codes = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [
    0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2192]

opts = subset.Options()
opts.flavor = "woff"
opts.layout_features = ["kern", "liga"]
opts.name_IDs = ["*"]
font = TTFont(src)
sub = subset.Subsetter(opts)
sub.populate(unicodes=codes)
sub.subset(font)
font.flavor = "woff"
font.save(out / "schibsted-500.woff")

cmap = font.getBestCmap()
hmtx = font["hmtx"]
metrics = {
    "upm": font["head"].unitsPerEm,
    "advance": {str(c): hmtx[g][0] for c, g in cmap.items()},
}
(out / "metrics.json").write_text(json.dumps(metrics, separators=(",", ":")))

names = font["name"]
notice = "\n".join(filter(None, [
    str(names.getDebugName(0) or ""),
    str(names.getDebugName(13) or ""),
    str(names.getDebugName(14) or ""),
]))
(out / "NOTICE").write_text(
    "fonts/schibsted-500.woff is a subset of Schibsted Grotesk Medium,\n"
    "embedded in the README cards.\n\n" + notice + "\n")
print("ok", (out / "schibsted-500.woff").stat().st_size, "bytes")
