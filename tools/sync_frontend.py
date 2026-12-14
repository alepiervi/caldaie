"""Copia il gestionale (prototipo/index.html) nel frontend dell'app aggiungendo shim.js.

Uso:  python tools/sync_frontend.py
Il prototipo resta identico a quello pubblicato su Claude; il frontend ha in più
<script src="shim.js"> che lo collega al backend /api.
"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent
src = (root / "prototipo" / "index.html").read_text(encoding="utf-8")
tag = '<meta charset="utf-8">'
assert tag in src, "meta charset non trovato"
out = src.replace(tag, tag + '\n<script src="shim.js"></script>', 1)
(root / "frontend" / "public" / "index.html").write_text(out, encoding="utf-8")
print("frontend/public/index.html aggiornato")
