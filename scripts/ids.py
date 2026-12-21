#!/usr/bin/env python3
"""Nadaje brakujące trwałe id i slugi publikacjom w data/articles.json (raz nadane nie zmieniają się).
Zmiana sluga ręcznie: stary slug dopisz do slug_aliases — generator utworzy przekierowanie."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import assign_ids, load_articles, save_articles  # noqa: E402

items = load_articles()
n = assign_ids(items)
save_articles(items)
print(f"ids: nadano {n} nowych identyfikatorów; razem {len(items)}")
