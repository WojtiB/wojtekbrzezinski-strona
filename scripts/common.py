"""Wspólne funkcje: ścieżki, wczytywanie danych, automatyczne tematy."""
import json
import re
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


def save_articles(items: list[dict]) -> None:
    DATA.mkdir(exist_ok=True)
    items = sort_articles(items)
    ARTICLES.write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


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
