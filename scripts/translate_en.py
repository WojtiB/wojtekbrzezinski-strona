#!/usr/bin/env python3
"""Tłumaczy na angielski tytuły i leady nowych tekstów (bez wpisu w data/articles_en.json).

Bezkosztowo: GitHub Models (darmowy limit) przez wbudowany token GITHUB_TOKEN w GitHub Actions.
Workflow musi mieć `permissions: models: read`. Lokalnie: zmienna GITHUB_TOKEN z tokenem PAT (uprawnienie Models: read).

Teksty tłumaczone są paczkami (domyślnie 20 na zapytanie), żeby zmieścić się w dziennym limicie zapytań.
Błąd lub przekroczenie limitu nie przerywa budowy strony: nieprzetłumaczone teksty zostają na następny przebieg,
a w wersji EN pokazują się z oryginalnym tytułem. Ręczne poprawki w content/overrides.yml (title_en, lead_en)
mają pierwszeństwo i nie są nadpisywane.

Użycie: python scripts/translate_en.py [--limit 200] [--batch 20] [--model openai/gpt-4o-mini]
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLES = ROOT / "data" / "articles.json"
EN = ROOT / "data" / "articles_en.json"
ENDPOINT = "https://models.github.ai/inference/chat/completions"

RULES = """You translate headlines and standfirsts of Polish journalism into British English for an author's portfolio site.
Rules:
- Translate faithfully; do not add facts, context or explanations that are not in the Polish text. If the Polish text is cut off mid-sentence, translate only what is there.
- Keep proper names as they are. Do not translate titles of books (e.g. "Strefy cyberwojny", "Co to będzie?", "Krzemowa kompania") or series names ("WybierAI: algorytmy demokracji", "Algorytmy demokracji 2023", "Miłego antropocenu!"); keep them in Polish.
- Use British spelling and typographic conventions; keep it sober and concise, no clickbait.
- Drop bracketed section tags such as [Tematy Tygodnika] or [JAGIELSKI STORY #48].
Return only JSON: {"items": [{"id": <id>, "title_en": "...", "lead_en": "..."}]} with one entry per input item; lead_en is "" when the lead is empty."""


def call(items, model, token):
    payload = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": RULES},
            {"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)},
        ],
    }
    req = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode(), method="POST", headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        content = json.load(r)["choices"][0]["message"]["content"]
    return {int(x["id"]): x for x in json.loads(content).get("items", [])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200, help="najwyżej tyle tekstów w jednym przebiegu")
    ap.add_argument("--batch", type=int, default=20)
    ap.add_argument("--model", default=os.environ.get("TRANSLATE_MODEL", "openai/gpt-4o-mini"))
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("translate_en: brak GITHUB_TOKEN — pomijam tłumaczenie", file=sys.stderr)
        return 0
    data = json.loads(ARTICLES.read_text(encoding="utf-8"))
    store = json.loads(EN.read_text(encoding="utf-8")) if EN.exists() else {"_meta": {}, "items": {}}
    done = store.setdefault("items", {})
    todo = [a for a in data if a.get("url") not in done and a.get("kind") != "sponsored"
            and not a.get("hidden") and (a.get("lang") or "pl") == "pl" and a.get("title")][: args.limit]
    if not todo:
        print("translate_en: nic do tłumaczenia")
        return 0
    added = 0
    for i in range(0, len(todo), args.batch):
        chunk = todo[i:i + args.batch]
        items = [{"id": j, "title": re.sub(r"\s+", " ", a["title"]).strip(), "lead": (a.get("lead") or "").strip()}
                 for j, a in enumerate(chunk)]
        try:
            res = call(items, args.model, token)
        except Exception as ex:  # limit, sieć, zły JSON — reszta zostaje na kolejny przebieg
            print(f"translate_en: przerwano po {added} tekstach ({ex})", file=sys.stderr)
            break
        for j, a in enumerate(chunk):
            r = res.get(j)
            if r and r.get("title_en"):
                done[a["url"]] = {"title_en": r["title_en"].strip(), "lead_en": (r.get("lead_en") or "").strip() if a.get("lead") else "",
                                  "source": f"auto:{args.model}", "translated": dt.date.today().isoformat()}
                added += 1
    EN.write_text(json.dumps(store, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"translate_en: przetłumaczono {added} z {len(todo)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
