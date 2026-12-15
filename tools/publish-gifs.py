#!/usr/bin/env python3
"""Build pages for new GIFs and refresh the index, without a full `npm run build`.

usage: tools/publish-gifs.py [SLUG ...] [--jobs N]   (no slugs: every src/__gifs GIF git does not track yet)

For each slug, copies the GIF into build/__gifs and runs
build-page.js, retrying once when build/<slug>/index.html comes out missing (a known race).
Then rebuilds build/index.html and build/pwa/cache-details.js from the GIFs already committed
plus the slugs given, so a half-finished batch in src/__gifs never reaches the index.
Prints one line per slug and a summary; exits 1 if any page failed."""
import argparse, json, os, pathlib, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, BUILD = ROOT / "src" / "__gifs", ROOT / "build"
ENV = {**os.environ, "GIF_FOLDER_NAME": "__gifs", "BASE_URL": "https://brook.is"}


def slug_ok(name):
    return not re.search(r"-\d+$", name)  # build-site.js skips numbered duplicates too


def build(slug):
    (BUILD / "__gifs").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / f"{slug}.gif", BUILD / "__gifs" / f"{slug}.gif")
    for _ in range(2):
        subprocess.run(["node", "build-page.js"], cwd=ROOT, env={**ENV, "EMOTION": slug},
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if (BUILD / slug / "index.html").exists():
            return slug, True
    return slug, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "src/__gifs"], cwd=ROOT,
                               capture_output=True, text=True).stdout.split()
    slugs = a.slugs or sorted(pathlib.Path(p).stem for p in untracked if p.endswith(".gif") and slug_ok(pathlib.Path(p).stem))
    missing = [s for s in slugs if not (SRC / f"{s}.gif").exists()]
    if missing:
        sys.exit(f"no src/__gifs GIF for: {missing}")

    failed = []
    with ThreadPoolExecutor(a.jobs) as pool:
        for i, (slug, ok) in enumerate(pool.map(build, slugs), 1):
            print(f"[{i}/{len(slugs)}] {slug} {'ok' if ok else 'FAILED: no index.html'}", flush=True)
            if not ok:
                failed.append(slug)

    committed = subprocess.run(["git", "ls-files", "src/__gifs"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    emotions = sorted({pathlib.Path(p).stem for p in committed if p.endswith(".gif")} | (set(slugs) - set(failed)),
                      key=lambda e: e + ".gif")  # readdir order, as build-site.js lists them
    emotions = [e for e in emotions if slug_ok(e)]
    subprocess.run(["node", "build-index.js"], cwd=ROOT, env={**ENV, "EMOTIONS": ",".join(emotions)}, check=True,
                   stdout=subprocess.DEVNULL)
    assets = ["/", "/index.html", "/favicon.ico", "/offline.html"]
    assets += [x for e in emotions for x in (f"/{e}/", f"/__jpegs/{e}.jpg")]
    (BUILD / "pwa").mkdir(exist_ok=True)
    (BUILD / "pwa" / "cache-details.js").write_text(
        f'\n    const cacheName = "brook-is-v1";\n    const staticAssets = {json.dumps(assets, indent=2)};\n  ')

    print(f"built {len(slugs) - len(failed)}/{len(slugs)} pages; index lists {len(emotions)}"
          + (f"; FAILED: {' '.join(failed)}" if failed else ""))
    sys.exit(1 if failed else 0)


main()
