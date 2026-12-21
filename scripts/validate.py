#!/usr/bin/env python3
"""Walidacja danych przed budową i publikacją. Kod wyjścia 1 = nie publikować."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CONTENT, DATA, is_visible, load_articles, norm_url, visibility_rules  # noqa: E402

errors, warnings = [], []
items = load_articles()
rules = visibility_rules()
seen = {"id": {}, "slug": {}, "url": {}}
for a in items:
    where = a.get("url", "?")
    for k, typ in (("url", str), ("title", str), ("id", str), ("slug", str)):
        if not isinstance(a.get(k), typ) or not a.get(k):
            errors.append(f"{where}: brak lub zły typ pola {k}")
    if a.get("slug") and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a["slug"]):
        errors.append(f"{where}: niepoprawny slug {a['slug']!r}")
    if a.get("date"):
        try:
            dt.date.fromisoformat(str(a["date"])[:10])
        except ValueError:
            errors.append(f"{where}: zła data {a['date']!r}")
    for k in ("coauthors", "guests", "interviewees", "slug_aliases", "url_aliases"):
        if k in a and not isinstance(a[k], list):
            errors.append(f"{where}: pole {k} nie jest listą")
    for k, v in (("id", a.get("id")), ("slug", a.get("slug")), ("url", norm_url(a.get("url", "")))):
        if v in seen[k]:
            errors.append(f"duplikat {k}: {v} ({where} i {seen[k][v]})")
        seen[k][v] = where
    for s in a.get("slug_aliases") or []:
        if s in seen["slug"]:
            errors.append(f"{where}: dawny slug {s} koliduje z aktualnym")
visible = [a for a in items if is_visible(a, rules)]
if len(visible) < 400:
    errors.append(f"podejrzanie mało widocznych publikacji: {len(visible)}")
if not any(a.get("date") for a in visible):
    errors.append("brak dat w archiwum")
en_path = DATA / "articles_en.json"
if en_path.exists():
    en = json.loads(en_path.read_text(encoding="utf-8")).get("items", {})
    for u, v in en.items():
        if not isinstance(v, dict) or not isinstance(v.get("title_en"), str) or not isinstance(v.get("lead_en", ""), str):
            errors.append(f"articles_en: zły wpis {u}")
    missing = [a["url"] for a in visible if a["url"] not in en and (a.get("lang") or "pl") == "pl"]
    if missing:
        warnings.append(f"{len(missing)} publikacji bez tłumaczenia (pokażą się z polskim tytułem)")
for f in CONTENT.glob("*.yml"):
    try:
        yaml.safe_load(f.read_text(encoding="utf-8"))
    except yaml.YAMLError as ex:
        errors.append(f"{f.name}: błąd YAML: {ex}")
for w in warnings:
    print("UWAGA:", w)
for e in errors:
    print("BŁĄD:", e)
print(f"validate: {len(items)} pozycji, {len(visible)} widocznych, błędy: {len(errors)}, uwagi: {len(warnings)}")
sys.exit(1 if errors else 0)
