"""Wspólne funkcje: ścieżki, wczytywanie i bezpieczny zapis danych, widoczność publikacji,
trwałe identyfikatory i slugi, automatyczne tematy."""
import hashlib
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DATA = ROOT / "data"
ARTICLES = DATA / "articles.json"

# Imię i nazwisko autora strony — pomijane na liście współautorów
ORG_NAMES = {"tvn24", "tvn24.pl", "polsat news", "interia", "interia.pl", "tygodnik powszechny", "pap", "redakcja"}
SELF_NAMES = {"wojciech brzeziński", "wojtek brzeziński", "wojciech brzezinski"}

# Tematy przypisywane automatycznie na podstawie tytułu i leadu.
# Klucz -> (etykieta PL, etykieta EN, wzorce regex; wielkość liter bez znaczenia)
TOPICS = {
    "ai": ("Sztuczna inteligencja", "AI", [
        r"sztuczn\w* inteligencj", r"\bai\b", r"czat|chatgpt|doktora? chat", r"model\w* językow",
        r"pllum", r"algorytm", r"deepfake", r"robot", r"nvidi", r"grok", r"biokomputer", r"kwantow"]),
    "bigtech": ("Big Tech", "Big Tech", [
        r"big tech", r"google", r"facebook", r"\bmeta\b", r"microsoft", r"amazon", r"musk", r"thiel", r"gates",
        r"youtube", r"tiktok", r"platform", r"cyfrow\w* gigant", r"kolonizac", r"social medi", r"media społecznościow",
        r"cyfrow\w* higien", r"gry komputerow"]),
    "disinfo": ("Dezinformacja", "Disinformation", [
        r"dezinform", r"troll", r"propagand", r"wybor", r"kampani", r"radykaliz", r"dywersj",
        r"sabota", r"odpornoś", r"prowokacj", r"nienawiś"]),
    "cyber": ("Cyberbezpieczeństwo", "Cybersecurity", [
        r"cyber", r"haker", r"wyciek", r"szyfr", r"prywatnoś", r"dane medyczne", r"dane genetyczn"]),
    "space": ("Kosmos", "Space", [
        r"kosm", r"księżyc", r"satelit", r"artemis", r"perseid", r"orbit", r"\bufo\b", r"obc\w* cywiliz",
        r"gwiazd", r"uznański", r"ignis", r"obcych"]),
    "climate": ("Klimat i przyroda", "Climate & nature", [
        r"klimat", r"arktyk", r"koral", r"\braf", r"pożar", r"ptasia grypa", r"powodz", r"ociepl",
        r"prądów morskich", r"antarkty", r"zwierząt"]),
    "science": ("Nauka", "Science", [
        r"fizy", r"nobel", r"antymateri", r"ewolucj", r"\bnauk", r"światła", r"chemi", r"dna",
        r"archeogenet", r"naukowc", r"mastodonzaur", r"ig nobl"]),
    "world": ("Polityka i świat", "Politics & world", [
        r"trump", r"rosj", r"ukrain", r"chin", r"wojn", r"nord stream", r"grenland", r"konflikt",
        r"\bcła\b|cłami|cła ", r"tusk", r"europ", r"harvard", r"dron", r"rosyjsk", r"ukraińsk",
        r"armi", r"energi", r"prezydent"]),
}


def topics_for(text: str) -> list[str]:
    t = (text or "").lower()
    found = [k for k, (_, _, pats) in TOPICS.items() if any(re.search(p, t) for p in pats)]
    return found


def load_yaml(name: str):
    p = CONTENT / name
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_articles() -> list[dict]:
    if not ARTICLES.exists():
        return []
    return json.loads(ARTICLES.read_text(encoding="utf-8"))


def atomic_write_json(path: Path, obj) -> None:
    """Zapis przez plik tymczasowy w tym samym katalogu i os.replace — przy awarii zostaje poprzednia wersja."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        json.loads(Path(tmp).read_text(encoding="utf-8"))   # kontrola: plik da się odczytać
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


class DataLossError(RuntimeError):
    pass


def save_articles(items: list[dict], allow_shrink: bool = False) -> None:
    """Zapisuje archiwum. Odmawia zapisu, jeśli zniknęłoby więcej niż 2% dotychczasowych pozycji
    (np. awaria źródła albo błąd importera) — chyba że allow_shrink=True (świadome usunięcie)."""
    old = load_articles()
    old_urls = {norm_url(a["url"]) for a in old}
    new_urls = {norm_url(a["url"]) for a in items} | {norm_url(u) for a in items for u in a.get("url_aliases") or []}
    lost = old_urls - new_urls
    if lost and not allow_shrink and len(lost) > max(2, 0.02 * len(old_urls)):
        raise DataLossError(f"zapis wstrzymany: zniknęłoby {len(lost)} z {len(old_urls)} pozycji, np. {sorted(lost)[:3]}")
    atomic_write_json(ARTICLES, sort_articles(items))


def sort_articles(items: list[dict]) -> list[dict]:
    # Teksty bez daty: nowe z TP (czekające na uzupełnienie) na górze, pozostałe na końcu listy.
    return sorted(items, key=lambda a: a.get("date") or ("9999" if a.get("source") == "tp" else "0000"), reverse=True)


def norm_url(u: str) -> str:
    return (u or "").strip().split("#")[0].split("?")[0].rstrip("/")


def clean_people(names) -> list[str]:
    out = []
    for n in names or []:
        n = re.sub(r"^(dr|prof\.?|dr inż\.?|inż\.?)\s+", "", n.strip(), flags=re.I).strip()
        n = re.sub(r"^(tekst|text|autor|author)\s*:?\s+", "", n, flags=re.I).strip()
        low = n.lower()
        # siebie (także „Wojciech Brzeziński, Polsat News”) i nazwy redakcji nie są współautorami
        if not n or "brzezi" in low or low in ORG_NAMES:
            continue
        if n not in out:
            out.append(n)
    return out


# ---------------------------------------------------------------- widoczność (jedna reguła dla importera,
# translatora, generatora, RSS i mapy strony)

def visibility_rules():
    ov = load_yaml("overrides.yml") or {}
    outlets = load_yaml("outlets.yml") or []
    return {
        "hidden": {norm_url(k) for k, v in ov.items() if isinstance(v, dict) and v.get("hidden")},
        "kinds_hidden": set(ov.get("kinds_hidden") or []),
        "outlets_none": {o["name"] for o in outlets if o.get("listing") == "none"},
    }


def is_visible(a: dict, rules: dict | None = None) -> bool:
    """Czy publikacja ma się pojawić na stronie (lista, strona tekstu, RSS, mapa strony, tłumaczenie)."""
    r = rules or visibility_rules()
    if not a.get("url") or not a.get("title"):
        return False
    if a.get("kind") in r["kinds_hidden"] or a.get("hidden"):
        return False
    if norm_url(a["url"]) in r["hidden"]:
        return False
    if a.get("outlet") in r["outlets_none"]:
        return False
    # Academia: wyłącznie ręcznie zweryfikowane autorstwo, bez automatycznego importu.
    if a.get("outlet") == "Academia PAN" and a.get("authorship_verified") is not True:
        return False
    return True


# ---------------------------------------------------------------- trwałe identyfikatory i slugi

def slugify(s: str, limit: int = 70) -> str:
    s = unicodedata.normalize("NFKD", (s or "").replace("ł", "l").replace("Ł", "L")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s[:limit].rstrip("-")


def clean_title(title: str) -> str:
    """Tytuł bez dopisków cyklu i znaczników redakcji — podstawa sluga."""
    t = re.sub(r"\s*\[.*?\]\s*$", "", title or "")
    t = re.sub(r"^Miłego antropocenu! \(#\d+\)\s*", "", t)
    return t.strip()


def article_id(url: str) -> str:
    return "p-" + hashlib.sha1(norm_url(url).encode()).hexdigest()[:10]


def source_hash(title: str, lead: str) -> str:
    """Odcisk oryginalnego tytułu i leadu — wykrywa zmiany po stronie redakcji (np. dla tłumaczeń)."""
    norm = lambda x: re.sub(r"\s+", " ", x or "").strip()
    return hashlib.sha1((norm(title) + "\n" + norm(lead)).encode()).hexdigest()[:12]


def assign_ids(items: list[dict]) -> int:
    """Nadaje brakujące id i slug. Raz nadane NIE zmieniają się — także po zmianie tytułu lub adresu źródła
    (stary adres trafia do url_aliases, stary slug — do slug_aliases i dostaje przekierowanie).
    Kolizje: kolejne pozycje dostają -2, -3… Najstarsze teksty dostają slug bez sufiksu."""
    taken = set()
    for a in items:
        if a.get("slug"):
            taken.add(a["slug"])
        taken.update(a.get("slug_aliases") or [])
    ids = {a["id"] for a in items if a.get("id")}
    added = 0
    for a in sorted(items, key=lambda a: (a.get("date") or "9999", norm_url(a["url"]))):
        if not a.get("id"):
            i = article_id(a["url"])
            n = 2
            while i in ids:
                i = article_id(a["url"]) + f"-{n}"
                n += 1
            a["id"] = i
            ids.add(i)
            added += 1
        if not a.get("slug"):
            base = slugify(clean_title(a.get("title") or "")) or "tekst"
            slug, n = base, 2
            while slug in taken:
                slug = f"{base}-{n}"
                n += 1
            a["slug"] = slug
            taken.add(slug)
    return added


def find_moved(items: list[dict], new: dict):
    """Czy nowy wpis to stary tekst pod zmienionym adresem (ta sama redakcja, tytuł i data)?"""
    key = (new.get("outlet"), clean_title(new.get("title") or "").lower(), (new.get("date") or "")[:10])
    if not key[1] or not key[2]:
        return None
    for a in items:
        if (a.get("outlet"), clean_title(a.get("title") or "").lower(), (a.get("date") or "")[:10]) == key:
            return a
    return None
