#!/usr/bin/env python3
"""Fetches Apple's firmware for a model's release or catalog build from a private location, and checks its SHA-256.

    python3 fetch_stock.py [--model ipod-4g-mono] [--url URL] [--out build/stock/Firmware-4.3.1.1]

Apple's firmware is never in any repository, so the workflows fetch it from wherever the RAINBOS_STOCK_URL secret
points: a private repository's release asset, a private bucket's signed URL, or any URL Python can open. When
RAINBOS_STOCK_TOKEN is set, it goes with the request as a bearer token, as a private GitHub asset needs (with the
asset's API URL and Accept: application/octet-stream, which this sends). Without a URL it copies the file
RAINBOW_STOCK names, for a run on a developer's machine; a file:// URL works too. --model picks the model, by its id in
models.py (default ipod-4g-mono), and so the file and the SHA-256 it must have; another file is deleted and the run
fails. Write it under build/, which git ignores, or outside the repository, such as $RUNNER_TEMP; it is never part of
a release.
"""

import argparse
import hashlib
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from models import DEFAULT, MODELS, model  # noqa: E402


def fetch(url, out, sha256, token=None, name="Apple's firmware"):
    """Downloads url to out, or raises ValueError, leaving nothing at out, when it doesn't hash to sha256."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"Accept": "application/octet-stream"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    partial = out.with_name(out.name + ".part")
    digest = hashlib.sha256()
    try:
        with urllib.request.urlopen(request) as response, open(partial, "wb") as f:
            while chunk := response.read(1 << 16):
                digest.update(chunk)
                f.write(chunk)
        if digest.hexdigest() != sha256:
            raise ValueError(f"the file at the URL has SHA-256 {digest.hexdigest()}, not {name} ({sha256})")
        partial.replace(out)
    finally:
        partial.unlink(missing_ok=True)


def source(url=None, local=None):
    """Where to fetch from: the URL, else the local file as a file:// URL, else None."""
    return url or (Path(local).expanduser().resolve().as_uri() if local else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--model", default=DEFAULT, choices=MODELS, help=f"the model (default {DEFAULT})")
    ap.add_argument("--url", default=os.environ.get("RAINBOS_STOCK_URL"), help="where the firmware is")
    ap.add_argument("--out", type=Path, help="where to write it (default build/stock/<Apple's file name>)")
    a = ap.parse_args()
    m = model(a.model)
    out = a.out or Path("build") / "stock" / m.stock
    url = source(a.url, os.environ.get("RAINBOW_STOCK"))
    if not url:
        sys.exit("No URL for Apple's firmware: pass --url or set RAINBOS_STOCK_URL (and RAINBOS_STOCK_TOKEN if it "
                 "needs one), or set RAINBOW_STOCK to a local copy")
    try:
        fetch(url, out, m.stock_sha256, os.environ.get("RAINBOS_STOCK_TOKEN"), f"Apple's {m.stock}")
    except (ValueError, OSError) as e:
        sys.exit(f"Apple's firmware not fetched: {e}")
    print(f"Fetched Apple's {m.stock} to {out}")


if __name__ == "__main__":
    main()
