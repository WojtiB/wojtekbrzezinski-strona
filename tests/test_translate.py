#!/usr/bin/env python3
"""Testy scripts/translate_en.py na kopii repozytorium, z atrapą API GitHub Models (lokalny serwer HTTP).

Uruchomienie: python tests/test_translate.py
"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MODE = {"mode": "ok", "calls": 0, "sizes": []}


class Fake(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        items = json.loads(body["messages"][1]["content"])["items"]
        MODE["calls"] += 1
        MODE["sizes"].append(len(items))
        m = MODE["mode"]
        if m == "plainok":
            b = b"OK\r\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if m == "500":
            return self.reply(500, {"error": "boom"})
        if m == "429":
            return self.reply(429, {"error": "rate limit"})
        if m == "413" and len(items) > 2:
            return self.reply(413, {"error": "request too large"})
        if m == "badjson":
            content = "{to nie jest json"
        elif m == "partial":
            out = [{"id": it["id"], "title_en": "EN " + it["title"], "lead_en": "EN lead"} for it in items[1:]]
            out[0]["title_en"] = 123                                  # zły typ
            out.append({"id": 999, "title_en": "obcy rekord", "lead_en": ""})  # nieznany id
            content = json.dumps({"items": out})
        elif m == "nolead":
            content = json.dumps({"items": [{"id": it["id"], "title_en": "EN " + it["title"], "lead_en": ""} for it in items]})
        else:
            content = json.dumps({"items": [{"id": it["id"], "title_en": "EN " + it["title"],
                                             "lead_en": ("EN " + it["lead"]) if it["lead"] else ""} for it in items]})
        self.reply(200, {"choices": [{"message": {"content": content}}]})

    def reply(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def setup(tmp):
    for d in ("scripts", "content", "data"):
        shutil.copytree(REPO / d, tmp / d, ignore=shutil.ignore_patterns("__pycache__"))
    arts = json.loads((tmp / "data/articles.json").read_text())
    # 5 nowych tekstów bez tłumaczenia + 1 ukryty rodzaj + 1 z ręcznym pustym lead_en
    for i in range(5):
        arts.append({"url": f"https://example.org/nowy-{i}", "title": f"Nowy tekst {i}", "lead": f"Lead {i}" if i != 4 else "",
                     "outlet": "Tygodnik Powszechny", "date": "2026-12-20", "kind": "article", "lang": "pl"})
    arts.append({"url": "https://example.org/sponsorowany", "title": "Sponsorowany", "lead": "x", "outlet": "Tygodnik Powszechny",
                 "date": "2026-12-20", "kind": "sponsored", "lang": "pl"})
    arts.append({"url": "https://example.org/reczny", "title": "Ręczny", "lead": "Lead ręczny", "outlet": "Tygodnik Powszechny",
                 "date": "2026-12-20", "kind": "article", "lang": "pl"})
    (tmp / "data/articles.json").write_text(json.dumps(arts, ensure_ascii=False))
    with open(tmp / "content/overrides.yml", "a", encoding="utf-8") as f:
        f.write('\nhttps://example.org/reczny:\n  title_en: "Manual title"\n  lead_en: ""\n')


def run(tmp, port, *args, token=True):
    env = dict(os.environ, TRANSLATE_ENDPOINT=f"http://127.0.0.1:{port}/", PYTHONPATH="")
    if token:
        env["GITHUB_TOKEN"] = "test"
    else:
        env.pop("GITHUB_TOKEN", None)
    r = subprocess.run([sys.executable, str(tmp / "scripts/translate_en.py"), *args], env=env, capture_output=True, text=True, cwd=tmp)
    assert r.returncode == 0, r.stderr
    return json.loads((tmp / "data/translate_report.json").read_text())


def en(tmp):
    return json.loads((tmp / "data/articles_en.json").read_text())["items"]


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    results = []

    def check(name, cond, detail=""):
        results.append((name, cond))
        print(("OK   " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        setup(tmp)
        before = en(tmp)
        q = json.loads(subprocess.run([sys.executable, str(tmp / "scripts/translate_en.py"), "--dry-run"], capture_output=True,
                                      text=True, cwd=tmp, env=dict(os.environ, PYTHONPATH="")).stdout)
        check("kolejka: tylko 5 nowych widocznych tekstów", sorted(q) == sorted(f"https://example.org/nowy-{i}" for i in range(5)), str(q))
        check("ukryte poradniki Logo poza kolejką", not any("logo24" in u for u in q))
        check("rodzaj sponsored poza kolejką", "https://example.org/sponsorowany" not in q)
        check("ręczne title_en + puste lead_en respektowane", "https://example.org/reczny" not in q)

        MODE.update(mode="plainok", calls=0, sizes=[])
        rep = run(tmp, port)
        check("usługa odpowiada „OK” zamiast JSON: dane bez zmian, przerwanie po 1 zapytaniu",
              en(tmp) == before and MODE["calls"] == 1 and "nie zwraca odpowiedzi modelu" in rep["stopped"], rep)
        for mode in ("500", "badjson", "429"):
            MODE.update(mode=mode, calls=0, sizes=[])
            rep = run(tmp, port)
            check(f"API {mode}: dane bez zmian", en(tmp) == before)
            check(f"API {mode}: problem w raporcie", bool(rep["problems"] or rep["stopped"]), json.dumps(rep)[:200])
        check("API 429: przerwanie po pierwszym zapytaniu", MODE["calls"] == 1)

        MODE.update(mode="partial", calls=0, sizes=[])
        rep = run(tmp, port)
        got = en(tmp)
        new = [u for u in got if u.startswith("https://example.org/nowy")]
        check("częściowa odpowiedź: poprawne rekordy zapisane (3 z 5)", len(new) == 3, str(new))
        check("częściowa odpowiedź: obcy id odrzucony", not any(v.get("title_en") == "obcy rekord" for v in got.values()))
        check("częściowa odpowiedź: problemy w raporcie", len(rep["problems"]) >= 2)
        check("stare tłumaczenia nienaruszone", all(got[u] == before[u] for u in before))

        MODE.update(mode="413", calls=0, sizes=[])
        rep = run(tmp, port, "--batch", "8")
        check("413: paczka zmniejszana aż do skutku", MODE["sizes"][:1] == [2] or 2 in MODE["sizes"], str(MODE["sizes"]))
        got = en(tmp)
        check("413: brakujące teksty dotłumaczone", all(f"https://example.org/nowy-{i}" in got for i in range(5)))
        check("status complete i source_hash", all(got[f"https://example.org/nowy-{i}"]["status"] == "complete"
                                                   and got[f"https://example.org/nowy-{i}"].get("source_hash") for i in range(5)))
        check("tekst bez leadu: lead_en pusty, complete", got["https://example.org/nowy-4"]["lead_en"] == ""
              and got["https://example.org/nowy-4"]["status"] == "complete")

        # zmiana oryginału → ponowne tłumaczenie; model bez leadu → incomplete
        arts = json.loads((tmp / "data/articles.json").read_text())
        for a in arts:
            if a["url"] == "https://example.org/nowy-0":
                a["lead"] = "Zmieniony lead"
        (tmp / "data/articles.json").write_text(json.dumps(arts, ensure_ascii=False))
        MODE.update(mode="nolead", calls=0, sizes=[])
        rep = run(tmp, port)
        g0 = en(tmp)["https://example.org/nowy-0"]
        check("zmiana oryginału wykryta (1 tekst w kolejce)", rep["queued"] == 1, str(rep))
        check("brak tłumaczenia leadu → status incomplete", g0["status"] == "incomplete")
        MODE.update(mode="ok", calls=0, sizes=[])
        rep = run(tmp, port)
        check("incomplete dotłumaczony w kolejnym przebiegu", en(tmp)["https://example.org/nowy-0"]["status"] == "complete")

        rep = run(tmp, port, token=False)
        check("brak tokenu: przebieg bez błędu, raport", rep["stopped"] == "brak GITHUB_TOKEN")
        check("plik po wszystkich testach poprawny JSON", isinstance(en(tmp), dict))
    srv.shutdown()
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} testów translatora zaliczonych")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
