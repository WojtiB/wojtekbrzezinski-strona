#!/usr/bin/env python3
"""Tłumaczy na angielski tytuły i leady publikacji, które ich jeszcze nie mają albo których oryginał się zmienił.

Bezkosztowo: GitHub Models w darmowym limicie, wbudowanym tokenem GITHUB_TOKEN w GitHub Actions
(workflow: `permissions: models: read`). Skrypt NIE korzysta z płatnego rozliczania — nie włączaj
„paid usage” dla GitHub Models w ustawieniach konta; po przekroczeniu darmowego limitu skrypt kończy pracę
i resztę zostawia na następny przebieg.

Zasady:
- wybór tekstów: ta sama reguła widoczności co generator (common.is_visible), tylko publikacje po polsku;
- ręczne poprawki z content/overrides.yml (title_en, lead_en — także celowo puste "") mają pierwszeństwo:
  takiego pola skrypt nie tłumaczy i nie nadpisuje;
- każdy wpis ma source_hash oryginalnego tytułu i leadu; zmiana oryginału = ponowne tłumaczenie;
- odpowiedź modelu jest walidowana (typy, identyfikatory, kompletność); błędny rekord jest pomijany, nie psuje reszty;
- status: complete (tytuł + lead albo brak leadu w oryginale) / incomplete (brak tłumaczenia leadu);
- zapis atomowy; przy awarii zostają poprzednie poprawne dane;
- zbyt duże zapytanie (413 / limit tokenów) → paczka dzielona na pół; limit zapytań (429) → koniec przebiegu;
- wynik przebiegu trafia do data/translate_report.json (także częściowe awarie).

Użycie: python scripts/translate_en.py [--limit 200] [--batch 20] [--model openai/gpt-4o-mini] [--dry-run]
Zmienne:
  GITHUB_TOKEN        token Actions (GitHub Models, domyślnie)
  TRANSLATE_API_KEY   klucz innego dostawcy zgodnego z OpenAI Chat Completions (ma pierwszeństwo przed GITHUB_TOKEN)
  TRANSLATE_ENDPOINT  adres API (domyślnie GitHub Models), np. Gemini:
                      https://generativelanguage.googleapis.com/v1beta/openai/chat/completions
  TRANSLATE_MODEL     model, np. openai/gpt-4o-mini (GitHub Models) albo gemini-flash-latest (Gemini; zapasowe: TRANSLATE_FALLBACK_MODELS)
"""
import argparse
import datetime as dt
import json
import time
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, atomic_write_json, is_visible, load_articles, load_yaml, norm_url, source_hash, visibility_rules  # noqa: E402

EN = DATA / "articles_en.json"
REPORT = DATA / "translate_report.json"
ENDPOINT = os.environ.get("TRANSLATE_ENDPOINT", "https://models.github.ai/inference/chat/completions")
MAX_FIELD = 2000

RULES = """You translate headlines and standfirsts of Polish journalism into British English for an author's portfolio site.
Strict rules:
- Translate faithfully and only what is in the Polish text. Do not add facts, names, numbers, context, explanations or conclusions.
- Do not strengthen or soften claims and do not change the degree of certainty (e.g. "może", "prawdopodobnie", "podobno" must stay hedged; a question stays a question).
- If the Polish text is cut off mid-sentence, translate only what is there and end with "…". Never complete an unfinished sentence.
- Each item is independent: never move information from one item to another.
- Keep proper names as they are. Do not translate titles of books ("Strefy cyberwojny", "Co to będzie?", "Krzemowa kompania") or series names ("WybierAI: algorytmy demokracji", "Algorytmy demokracji 2023", "Miłego antropocenu!"); keep them exactly in Polish.
- Write fluent, idiomatic British English as a professional news editor would: concise headlines and readable standfirsts, natural collocations and rhythm. Avoid word-for-word Polish syntax, bureaucratic jargon, unnecessary abstractions and generic promotional language. Prefer concrete verbs, active voice and sentence case where natural. Do not introduce clickbait or add emphasis.
- Reread each translation against the original before returning it; preserve ambiguity, qualifications, quoted speech and the author's tone. Keep deliberate wordplay when possible; choose a natural equivalent only if it preserves meaning.
- Drop bracketed section tags such as [Tematy Tygodnika] or [JAGIELSKI STORY #48].
Return only JSON: {"items": [{"id": <id>, "title_en": "...", "lead_en": "..."}]} with exactly one entry per input id; lead_en is "" when the input lead is empty."""


class RateLimited(Exception):
    pass


class TooLarge(Exception):
    pass


class ServiceDown(Exception):
    """Usługa odpowiada, ale nie zwraca odpowiedzi modelu (np. GitHub Models: HTTP 200, text/plain „OK”)."""


RETRY_WAITS = (10, 30)   # sekundy między ponowieniami przy 500/502/503/504 (przeciążenie dostawcy)


# Modele zapasowe (po przecinku), próbowane, gdy główny model jest trwale przeciążony.
FALLBACK_MODELS = [m.strip() for m in os.environ.get(
    "TRANSLATE_FALLBACK_MODELS",
    "gemini-3.5-flash,gemini-3.1-flash-lite,gemini-3.5-flash-lite" if "googleapis.com" in ENDPOINT else "").split(",") if m.strip()]
USED_MODEL = {}


def call(items, model, token):
    """Zwraca odpowiedź; model, który faktycznie odpowiedział, zapisuje w USED_MODEL['last']."""
    last = None
    for m in [model] + [x for x in FALLBACK_MODELS if x != model]:
        for wait in RETRY_WAITS + (None,):
            try:
                out = _call_once(items, m, token)
                USED_MODEL["last"] = m
                return out
            except ModelUnavailable as ex:
                last = ex
                print(f"  model {m} niedostępny, próbuję następnego", flush=True)
                break
            except Transient as ex:
                last = ex
                if wait is None:
                    print(f"  model {m} przeciążony po {len(RETRY_WAITS)} ponowieniach", flush=True)
                    break
                print(f"  chwilowy błąd dostawcy ({m}), ponawiam za {wait} s", flush=True)
                time.sleep(wait)
    raise RuntimeError(f"żaden model nie odpowiedział (modele: {', '.join([model] + FALLBACK_MODELS)}): {last}")


class Transient(Exception):
    pass


class ModelUnavailable(Exception):
    pass


def _call_once(items, model, token):
    payload = {"model": model, "temperature": 0.1, "response_format": {"type": "json_object"},
               "messages": [{"role": "system", "content": RULES},
                            {"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)}]}
    req = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode(), method="POST", headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "wojtekbrzezinski-strona",
        **({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"} if "models.github.ai" in ENDPOINT
           else {"Accept": "application/json"}),
        **({"x-goog-api-key": token} if "googleapis.com" in ENDPOINT else {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                raise ServiceDown(f"odpowiedź API nie jest JSON (HTTP {r.status}, {r.headers.get('Content-Type')}, adres {r.geturl()}): {raw[:200]!r}")
    except (TimeoutError, ConnectionError) as ex:
        raise Transient(f"{type(ex).__name__}: {ex}")
    except urllib.error.HTTPError as ex:
        text = ex.read().decode(errors="replace")[:300]
        if ex.code == 429:
            raise RateLimited(text)
        if ex.code in (500, 502, 503, 504):
            raise Transient(f"HTTP {ex.code}: {text}")
        if ex.code == 404 and "model" in text.lower():
            raise ModelUnavailable(f"HTTP 404: {text}")
        if ex.code == 413 or "too large" in text.lower() or "maximum context" in text.lower() or "tokens" in text.lower():
            raise TooLarge(text)
        raise RuntimeError(f"HTTP {ex.code}: {text}")
    except urllib.error.URLError as ex:
        raise Transient(f"URLError: {ex.reason}")
    return parse_content(body)


def parse_content(body):
    """Treść odpowiedzi modelu → dict. Toleruje blok ```json … ``` i tekst wokół obiektu JSON."""
    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ValueError(f"nieoczekiwana odpowiedź API: {json.dumps(body)[:200]}")
    if not isinstance(content, str) or not content.strip():
        raise ValueError(f"pusta treść odpowiedzi; finish_reason={body['choices'][0].get('finish_reason')}")
    text = content.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.S)
    if fence:
        text = fence.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        i, j = text.find("{"), text.rfind("}")
        if i >= 0 and j > i:
            return json.loads(text[i:j + 1])
        raise ValueError(f"treść nie jest JSON: {text[:160]!r}")


def validate(resp, chunk):
    """Zwraca {id: (title_en, lead_en|None)} tylko dla poprawnych rekordów; lead_en=None = brak tłumaczenia leadu."""
    out, problems = {}, []
    if not isinstance(resp, dict) or not isinstance(resp.get("items"), list):
        return out, ["odpowiedź bez listy items"]
    want = {i: a for i, a in enumerate(chunk)}
    for r in resp["items"]:
        if not isinstance(r, dict) or not isinstance(r.get("id"), int) or r["id"] not in want:
            problems.append(f"nieznany lub błędny id: {str(r)[:80]}")
            continue
        t, l = r.get("title_en"), r.get("lead_en", "")
        if not isinstance(t, str) or not t.strip() or len(t) > MAX_FIELD:
            problems.append(f"id {r['id']}: brak/niepoprawny title_en")
            continue
        if not isinstance(l, str) or len(l) > MAX_FIELD:
            l = None
        src_lead = (want[r["id"]].get("lead") or "").strip()
        if src_lead and not (l or "").strip():
            l = None
        if not src_lead:
            l = ""
        out[r["id"]] = (" ".join(t.split()), None if l is None else " ".join(l.split()))
    missing = set(want) - set(out)
    if missing:
        problems.append(f"brak odpowiedzi dla id: {sorted(missing)}")
    return out, problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--batch", type=int, default=20)
    ap.add_argument("--model", default=os.environ.get("TRANSLATE_MODEL", "openai/gpt-4o-mini"))
    ap.add_argument("--dry-run", action="store_true", help="tylko lista tekstów do tłumaczenia")
    ap.add_argument("--out", default=str(EN), help="plik z tłumaczeniami (testy)")
    args = ap.parse_args(argv)
    out_path = Path(args.out)

    report = {"started": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "model": args.model,
              "translated": 0, "incomplete": 0, "skipped_manual": 0, "problems": [], "stopped": ""}
    rules = visibility_rules()
    ov = load_yaml("overrides.yml") or {}
    ov = {norm_url(k): v for k, v in ov.items() if isinstance(v, dict)}
    store = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {"_meta": {}, "items": {}}
    done = store.setdefault("items", {})

    todo = []
    for a in load_articles():
        if not is_visible(a, rules) or (a.get("lang") or "pl") != "pl":
            continue
        man = ov.get(norm_url(a["url"]), {})
        need_title, need_lead = "title_en" not in man, "lead_en" not in man and bool((a.get("lead") or "").strip())
        if not need_title and not need_lead:
            report["skipped_manual"] += 1
            continue
        h = source_hash(a.get("title"), a.get("lead"))
        cur = done.get(a["url"])
        if cur and cur.get("source_hash") == h and cur.get("status") == "complete":
            continue
        if cur and not cur.get("source_hash") and cur.get("title_en"):   # starsze wpisy bez odcisku: dopisz odcisk
            cur["source_hash"] = h
            cur.setdefault("status", "complete" if (cur.get("lead_en") or not (a.get("lead") or "").strip()) else "incomplete")
            if cur["status"] == "complete":
                continue
        todo.append(a)
    todo = todo[:args.limit]
    report["queued"] = len(todo)

    if args.dry_run:
        print(json.dumps([a["url"] for a in todo], ensure_ascii=False, indent=1))
        return 0
    token = (os.environ.get("TRANSLATE_API_KEY") or os.environ.get("GITHUB_TOKEN") or "").strip()
    report["endpoint"] = ENDPOINT.split("/")[2]
    if not token:
        report["stopped"] = "brak GITHUB_TOKEN"
    else:
        batch = max(1, args.batch)
        i = 0
        while i < len(todo):
            chunk = todo[i:i + batch]
            items = [{"id": j, "title": " ".join((a.get("title") or "").split()), "lead": " ".join((a.get("lead") or "").split())}
                     for j, a in enumerate(chunk)]
            try:
                resp = call(items, args.model, token)
            except TooLarge as ex:
                if batch > 1:
                    batch = max(1, batch // 2)
                    report["problems"].append(f"zapytanie za duże — paczka zmniejszona do {batch}")
                    continue
                report["problems"].append(f"pojedynczy tekst za duży, pominięty: {chunk[0]['url']} ({ex})")
                i += 1
                continue
            except RateLimited as ex:
                report["stopped"] = f"limit zapytań: {str(ex)[:120]}"
                break
            except ServiceDown as ex:
                report["stopped"] = f"usługa tłumaczenia nie zwraca odpowiedzi modelu: {str(ex)[:160]}"
                break
            except Exception as ex:  # noqa: BLE001 — sieć, zły JSON, błąd serwera: paczka zostaje na kolejny przebieg
                report["problems"].append(f"paczka od {chunk[0]['url']}: {type(ex).__name__}: {str(ex)[:160]}")
                i += len(chunk)
                continue
            ok, problems = validate(resp, chunk)
            report["problems"] += [f"{chunk[0]['url']}…: {p}" for p in problems]
            for j, (t, l) in ok.items():
                a = chunk[j]
                prev = done.get(a["url"], {})
                entry = {"title_en": t, "lead_en": l if l is not None else prev.get("lead_en", ""),
                         "status": "complete" if l is not None else "incomplete",
                         "source_hash": source_hash(a.get("title"), a.get("lead")),
                         "source": f"auto:{USED_MODEL.get('last', args.model)}", "translated": dt.date.today().isoformat()}
                done[a["url"]] = entry
                report["translated"] += 1
                report["incomplete"] += entry["status"] == "incomplete"
            i += len(chunk)
            # zapis po każdej paczce: awaria w połowie nie traci tego, co już przetłumaczone
            atomic_write_json(out_path, store)
    store.setdefault("_meta", {})["updated"] = dt.date.today().isoformat()
    atomic_write_json(out_path, store)
    report["finished"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    atomic_write_json(Path(os.environ.get("TRANSLATE_REPORT", REPORT)), report)
    print(f"translate_en: przetłumaczono {report['translated']} z {len(todo)} (niekompletne: {report['incomplete']}); "
          f"problemy: {len(report['problems'])}; {report['stopped']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
