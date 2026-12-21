# Iteracja 3 — prototyp (Claude)

Responsywny, klikalny prototyp strony w kierunku **Kadr**, z rozwiązaniami funkcjonalnymi przejętymi z Pracowni i Laboratorium. Punkt wyjścia: `../kadr-propozycja.html` i `../README.md` (ChatGPT). Oba pliki pozostały bez zmian.

- Start: `index.html` (spis stron), strona: `pl/index.html`, wersja angielska: `en/index.html`, system projektowy: `system.html`.
- Podgląd w przeglądarce bez pobierania: https://raw.githack.com/WojtiB/wojtekbrzezinski-strona/projekt-graficzny/design/iteracja-3/prototyp/index.html
- Zrzuty ekranu (390 i 1440 px, obie palety): `../zrzuty/`.
- Generator prototypu i skrypty testowe: `../narzedzia/`. Właściwy generator strony (`scripts/`, `templates/`) jest nietknięty.

## Zakres

12 typów stron × PL/EN = 24 strony: strona główna, O mnie, archiwum tekstów, pojedyncza publikacja, katalog książek, pojedyncza książka, Nauka, strona kursu, Wystąpienia, Audio i wideo, cykl podcastowy, Kontakt. Do tego system projektowy i spis stron. Nawigacja, przełącznik PL/EN (prowadzi do odpowiednika strony), menu mobilne i paleta A/B (zapamiętywana między stronami; także `?p=b` w adresie) działają.

Domyślna paleta: B. Treści pochodzą z `content/*.yml` i `data/articles.json`. Wszystko niepotwierdzone ma przerywaną ramkę **przykład / sample**.

## Decyzje projektowe

1. **Mniejsza pierwsza sekcja.** Nazwisko w jednej linii, 48–92 px (płynnie), zdanie osobiste 18–21 px kursywą, portret 240 px (150 px na tablecie, 120 px na telefonie, nad nazwiskiem). Bez linii zawodów. Afiliacje jako jedna drobna linia.
2. **Równowaga obszarów.** „Najnowsze publikacje” i „Teraz i wkrótce” stoją obok siebie w dwóch równych kolumnach. Publikacje nie spychają więc reszty w dół. Na telefonie lista publikacji skraca się do trzech pozycji z odsyłaczem do archiwum.
3. **„Na pierwszym planie”** to jeden blok z etykietą rodzaju (Książka / Tekst / Projekt / Podcast). Redakcyjnie wybierana pozycja ma ten sam układ niezależnie od rodzaju.
4. **Nawigacja** jest klasyczna, górna, z 7 pozycjami. Bieżąca sekcja jest podkreślona także na podstronach (książka → Książki, kurs → Nauka). Poniżej 960 px jest przycisk „Menu” z listą w kroju szeryfowym; Esc zamyka.
5. **Archiwum tekstów** przejmuje układ Laboratorium: wyszukiwarka, rok, redakcja, rodzaj, język, tematy, współautorstwo, grupy lat, ładowanie po 30. Filtry działają na prawdziwych danych (117 pozycji, bez materiałów sponsorowanych i ukrytych poradników z Logo).
6. **Strona pojedynczej publikacji nie przedrukowuje tekstu.** Pokazuje lead, kontekst (cykl, nagroda, tematy), „W tym cyklu”, „Na podobny temat” i wyraźny przycisk do oryginału w redakcji. To uczciwe wobec wydawców i nie wymaga praw do przedruku.
7. **Nauka:** dydaktyka i badania na jednej stronie, w danych jako osobne kategorie (`teaching.yml`, `research.yml`). Kurs ma własną stronę: fakty, plan zajęć, lektury i boczny panel materiałów.
8. **Audio i wideo** rozdziela cykle autorskie (strony cykli z listą odcinków), gościnne występy i archiwum telewizyjne. Konferencje i debaty zostają w Wystąpieniach.
9. **Wystąpienia:** kalendarz (najbliższe / wcześniejsze), tematy wystąpień z `site.yml`, nagrania, blok „Dla organizatorów” (formaty, biogramy, zdjęcia prasowe, zaproszenia).
10. **Bez kart, ikon i zaokrągleń.** Hierarchię budują typografia, linie (tusz między sekcjami, jasna linia między pozycjami), światło i fotografie. Przyciski są prostokątne i rzadkie: zwykle jeden na stronie.

## Ocena palet

**A — oliwka.** Bezpieczna, spójna z dotychczasowymi makietami, bardzo czytelna (tekst 14,9:1, oliwka 6,4:1). Wada: oliwka na szarawym papierze jest dość chłodna i mało charakterystyczna, a stopka w kolorze tuszu wypada surowo. Dobrze się drukuje.

**B — butelkowa zieleń i mosiądz.** Moim zdaniem lepsza. Ciepła kość słoniowa i zieleń odsyłaczy (7,8:1) dają stronie wydawniczy, „bibliotekowy” charakter bez nadęcia. Ciemna zieleń stopki od razu wyróżnia markę. Mosiądz działa wyłącznie na zieleni (7,4:1). Na jasnym tle ma kontrast 1,4:1, więc **tam nie wolno go używać**, i w prototypie nie jest użyty. Bordo przeznaczyłem tylko dla nagród i cykli (np. „Grand Press 2023”), co pomaga je wyróżnić bez krzykliwości. Paleta B lepiej przeniesie się na podcast (okładka zieleń + mosiądz), prezentacje i wizytówki.

Ryzyko B: jeśli mosiądz zacznie pojawiać się poza ciemnymi powierzchniami albo w dużych płaszczyznach, zrobi się „luksusowo”. Reguła w systemie projektowym tego pilnuje.

## Testy

- Chromium (Playwright) z krojami Instrument, szerokości 320, 390, 768, 1024 i 1440 px, obie palety. Wynik: brak poziomego przewijania, brak błędów JS, brak niedziałających obrazów i odsyłaczy wewnętrznych.
- Interakcje: filtry archiwum (tematy, rok, rodzaj, współautorstwo, wyszukiwanie bez polskich znaków, np. „ksiezyc”), „Pokaż starsze”, menu z Esc, zapamiętanie palety, przełącznik języka.
- Kontrast WCAG 2.1: wszystkie kolory tekstu ≥ 4,5:1 (wyniki na stronie `system.html`). Polskie znaki są sprawdzone w obu krojach (zestaw latin-ext). Fokus jest widoczny, cele dotyku mają min. 44 px.
- Portret kadrowany 4:5 z punktem ostrości na twarzy; na telefonie mniejszy i nad nazwiskiem.
- Nie testowano: Safari/iOS, czytników ekranu, trybu wysokiego kontrastu.

## Decyzje autora (21.12.2026) — wprowadzone

- Paleta **B** jest domyślna; A zostaje w pasku prototypu do porównania.
- Kolejność sekcji strony głównej i „Teraz i wkrótce” — bez zmian.
- Strona pojedynczej publikacji opisuje i linkuje do oryginału.
- Afiliacje w dwóch rzędach: „Tygodnik Powszechny” · Academia PAN · Zielona Interia / Uniwersytet Civitas · Uniwersytet Jagielloński · Knight Science Journalism Fellow · Grand Press 2023.
- Kontakt: sam e-mail, bez formularza (strona Kontakt ma skróty dla redakcji, organizatorów, studentów i partnerów).
- Fakty: debata w Sejmie 7 września 2026; „Krzemowa Kompania” — https://wydawnictwoport.pl/ksiazki/krzemowa-kompania/, ISBN 978-83-68380-56-9; nazwa cyklu „WybierAI: algorytmy demokracji”. Autorzy zdjęć: przy biurku — Rafał Meszka; postać i zbliżenie na jasnym tle — Grażyna Makara; zdjęcie na ciemnym tle (Knight Science Journalism) — bez podpisu, prawa przekazane autorowi.
- Nowe zdjęcia: `assets/portret-postac.jpg` (nagłówek „O mnie”), `assets/portret-ciemne-tlo.jpg` (nagłówek „Wystąpienia”), `assets/portret-jasne-tlo.jpg`; wszystkie cztery w sekcji zdjęć prasowych do pobrania.

**Do przeniesienia do `content/` przy wdrożeniu** (w prototypie poprawione w generatorze, pliki źródłowe nietknięte): data debaty w `talks.yml`, adres i ISBN w `books.yml`, nazwa cyklu w `site.yml` i `awards.yml`, cudzysłów w `research.yml`, kontakt bez formularza.

## Do akceptacji przed wdrożeniem (stan z pierwszej wersji iteracji 3)

1. Paleta: A czy B (rekomenduję B).
2. Kolejność sekcji na stronie głównej i pozycje „Teraz i wkrótce” (dziś: UJ, Civitas, Forcepoint, przekład KSJ + jedno miejsce przykładowe).
3. Czy strona pojedynczej publikacji ma tylko opisywać i linkować (jak w prototypie), czy pokazywać więcej.
4. Linia afiliacji pod nazwiskiem: skład i kolejność.
5. Formularz kontaktowy czy sam adres e-mail (formularz wymaga usługi wysyłki, np. Netlify Forms lub Formspree).
6. Fakty do potwierdzenia: daty tekstów z „Tygodnika Powszechnego” (uzupełni import), data debaty w Sejmie, adres strony wydawcy „Krzemowej Kompanii”, ISBN, podpis autora zdjęcia, nazwa cyklu („WybierAI: algorytm demokracji” vs „Algorytmy demokracji 2023” w tytułach tekstów), dosłowne tłumaczenia tytułów książek w EN.
7. Materiały do dostarczenia: drugie zdjęcie prasowe, okładka podcastu, sylabus „Media a nauka”, ewentualne gościnne występy w radiu i telewizji, projekty badawcze, jeśli mają się pojawić.
8. **Błąd w danych:** w `content/research.yml` przecinek w „Regulacja AI i platform (AI Act, DSA)” rozcina wpis (YAML), przez co na stronie zostaje „(AI Act”. W prototypie poprawiłem tekst w generatorze; plik źródłowy trzeba poprawić przy wdrożeniu (wziąć wartość w cudzysłów).
9. W danych pole `people` miesza współautorów i rozmówców (np. Jakub Zakrzewski). Prototyp pokazuje jako współautorkę tylko Agatę Kaźmierską; importer warto rozdzielić na `coauthors` i `interviewees`.
