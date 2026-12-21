#!/usr/bin/env python3
"""Podsumowanie przebiegu (do $GITHUB_STEP_SUMMARY): import, tłumaczenia, częściowe awarie.
Wypisuje też ostrzeżenia ::warning dla GitHub Actions."""
import json
import os
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def load(name):
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


imp, tr = load("import_report.json"), load("translate_report.json")
out = ["## Aktualizacja strony", ""]
if imp:
    out.append(f"**Import:** {imp.get('count')} pozycji, nowych: {imp.get('added')}, przeniesionych pod nowy adres: {imp.get('moved', 0)}")
    for s in imp.get("sources", []):
        out.append(f"- {'✅' if s['ok'] else '❌'} {s['source']}" + (f": +{s.get('new', 0)}" if s["ok"] else f": {s.get('error')}"))
        if not s["ok"]:
            print(f"::warning title=Import::{s['source']}: {s.get('error')}")
if tr:
    out.append("")
    out.append(f"**Tłumaczenia:** w kolejce {tr.get('queued', 0)}, przetłumaczono {tr.get('translated', 0)}, niekompletne {tr.get('incomplete', 0)}"
               + (f", przerwano: {tr['stopped']}" if tr.get("stopped") else ""))
    for p in tr.get("problems", [])[:20]:
        out.append(f"- ⚠️ {p}")
    if tr.get("problems") or tr.get("stopped") and tr.get("queued"):
        print(f"::warning title=Tłumaczenia::{len(tr.get('problems', []))} problemów; {tr.get('stopped', '')}")
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
else:
    print("\n".join(out))
