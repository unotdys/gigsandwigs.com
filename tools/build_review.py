"""Build gigsandwigs.com/reviewvideos/ and /reviewshorts/ from the production review pages on amd-ai.
Episodes become unlisted-YouTube embeds (from youtube/uploads.json); shorts are copied web encodes.
Run from the repo root: python3 tools/build_review.py"""
import json, re, shutil
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
PROD = Path('/mnt/work/videos/gigsandwigs/_production')
RV, RS = REPO / 'reviewvideos', REPO / 'reviewshorts'
for d in (RV, RS / 'media'): d.mkdir(parents=True, exist_ok=True)

# ---- videos page: review/index.html with episode <video> tags swapped for YouTube embeds ----
up = json.loads((PROD / 'youtube' / 'uploads.json').read_text())
ids = {int(k): re.search(r'([\w-]{11})$', v['url']).group(1) for k, v in up.items() if v.get('url')}
s = (PROD / 'review' / 'index.html').read_text()
def emb(m):
    n = int(m.group(1)); vid = ids.get(n)
    if not vid: return m.group(0)
    return (f'<div style="position:relative;aspect-ratio:16/9;background:#000"><iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0" '
            f'title="Episode {n}" loading="lazy" style="position:absolute;inset:0;width:100%;height:100%;border:0" '
            f'allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>')
s = re.sub(r'<video[^>]*src="ep(\d\d)-preview\.mp4"[^>]*>\s*</video>', emb, s)
# status labels: drop internal "(preview)/not uploaded" wording; every episode is on YouTube now
s = re.sub(r' · ADDENDUM-[^<·]*', '', s)
for n, vid in ids.items():
    s = s.replace(f'<span class="label meta">S01:E{n:02d}', f'<span class="label meta">S01:E{n:02d}', 1)
s = re.sub(r'\s*·\s*not uploaded', '', s)
s = re.sub(r'(\d)· ', r'\1 · ', s)
s = s.replace('href="shorts.html"', 'href="/reviewshorts/"')
if 'name="robots"' not in s: s = s.replace('<head>', '<head><meta name="robots" content="noindex,nofollow">', 1)
(RV / 'index.html').write_text(s)
for f in sorted(set(re.findall(r'(?:src|poster|href)="([^"#:/]+\.(?:jpg|png|webp|mp4))"', s))):
    src = PROD / 'review' / f
    if src.exists() and src.stat().st_size < 40_000_000: shutil.copy2(src.resolve(), RV / f)
    elif src.exists(): print('skipped large', f)

# ---- shorts page ----
t = (PROD / 'review-shorts' / 'index.html').read_text()
t = t.replace('Tell Ryo which ones you like', 'Tell Ryo which ones you like')
(RS / 'index.html').write_text(t)
need = set(re.findall(r'media/([^"]+\.(?:mp4|jpg))', t))
for f in need:
    src = PROD / 'review-shorts' / 'media' / f; dst = RS / 'media' / f
    if src.exists() and (not dst.exists() or dst.stat().st_size != src.stat().st_size): shutil.copy2(src, dst)
for f in (RS / 'media').iterdir():
    if f.name not in need: f.unlink()
print('episodes embedded:', sorted(ids), '| shorts files:', len(need))
