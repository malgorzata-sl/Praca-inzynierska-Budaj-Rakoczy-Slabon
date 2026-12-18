# System analizy składu kosmetyków INCI

Praca inżynierska, UKEN Kraków 2026/2027.

Aplikacja odczytuje skład kosmetyku ze zdjęcia etykiety, dopasowuje składniki do bazy
i pokazuje, co znajduje się w produkcie.

- Ewelina Rakoczy – OCR i parser INCI
- Małgorzata Słaboń – frontend
- Oliwia Budaj – baza danych, API, integracja z modelem językowym

## Backend

Python 3.12, FastAPI, PostgreSQL (Supabase). Polecenia uruchamiamy w katalogu `backend/`.

```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Skopiuj `.env.example` do `.env` i wpisz adres bazy z Supabase (Connect → Session pooler).

```
uvicorn app.main:app --reload
python -m pytest
```

## Baza danych

Migracje są w `supabase/migrations/`. Uruchamiamy je z głównego katalogu repo:

```
npx supabase migration new nazwa_migracji
npx supabase db push --remote="<DATABASE_URL>" --dry-run
npx supabase db push --remote="<DATABASE_URL>"
```

## Import nazw składników

Nazwy INCI pochodzą z Decyzji wykonawczej Komisji (UE) 2025/1175 (słownik wspólnych nazw
składników, Dz.U. L z 10.7.2025). PDF zamieniamy na tekst narzędziem `pdftotext`
(jest w Git for Windows), a potem uruchamiamy import w katalogu `backend/`:

```
pdftotext -enc UTF-8 -layout OJ_L_202501175_PL_TXT.pdf decyzja.txt
python -m app.import_ingredients decyzja.txt --dry-run
python -m app.import_ingredients decyzja.txt --accept-suspicious
```

`--dry-run` tylko pokazuje podsumowanie i niczego nie zapisuje. Import zatrzymuje się,
jeśli w dokumencie są błędy (np. zła numeracja albo niejasny tekst). Nazwy podejrzane
(nietypowe znaki, bardzo długie) trzeba najpierw przejrzeć i potwierdzić flagą
`--accept-suspicious`. Import można uruchomić ponownie – nazwy, które już są w bazie,
zostają pominięte.

## Import funkcji składników

Funkcje pochodzą z Decyzji Komisji 2006/257/WE (sekcja I wykazu składników, Dz.U. L 97
z 5.4.2006). Dane przygotowujemy poza repozytorium: tabelę odczytujemy trzema niezależnymi
sposobami (dwa odczyty wersji angielskiej i wersja polska), a do pliku CSV trafiają tylko
zgodne wyniki dla nazw z Decyzji 2025/1175. Plików CSV nie publikujemy w repozytorium.
Najpierw importujemy nazwy, potem funkcje (w katalogu `backend/`):

```
python -m app.import_functions gotowe_do_importu.csv dodatkowe_bezpieczne.csv --dry-run
python -m app.import_functions gotowe_do_importu.csv dodatkowe_bezpieczne.csv
```

Import zatrzymuje się i niczego nie zapisuje, jeśli w plikach jest funkcja spoza oficjalnej
listy 63 funkcji, powtórzona nazwa albo nazwa, której nie ma w bazie. Ponowne uruchomienie
nie tworzy duplikatów.

## Import kolorów składników

Kolory (green, yellow, orange) przypisujemy funkcjom i wybranym składnikom (reguły
indywidualne, np. alergeny zapachowe z Rozporządzenia 1223/2009). Dane przygotowujemy poza
repozytorium w dwóch plikach CSV (separator `;`). Po imporcie funkcji (w katalogu `backend/`):

```
python -m app.import_colors kolory_funkcji_propozycja.csv reguly_indywidualne_propozycja.csv --dry-run
python -m app.import_colors kolory_funkcji_propozycja.csv reguly_indywidualne_propozycja.csv
```

Import zatrzymuje się i niczego nie zapisuje, jeśli brakuje którejś z 63 funkcji, kolor jest
inny niż green/yellow/orange, reguła nie ma uzasadnienia albo składnika nie ma
w bazie. Ponowne uruchomienie nadpisuje istniejące reguły wartościami z pliku.

## Import nazw zamiennych

Nazwy zamienne (np. FRAGRANCE → PARFUM, SHEA BUTTER → BUTYROSPERMUM PARKII BUTTER) trafiają
do tabeli `ingredient_aliases`. Listę przygotowujemy poza repozytorium w pliku CSV
(separator `;`, kolumny `alias`, `inci_name`, `uzasadnienie`). W katalogu `backend/`:

```
python -m app.import_aliases aliasy.csv --dry-run
python -m app.import_aliases aliasy.csv
```

Import zatrzymuje się i niczego nie zapisuje, jeśli nazwa się powtarza, nazwy INCI nie ma
w bazie albo zamiennik jest już oficjalną nazwą INCI. Ponowne uruchomienie nie tworzy duplikatów.
Oficjalne nazwy INCI mają przy rozpoznawaniu pierwszeństwo przed zamiennikami.

## Analiza składu (API)

`POST /analysis` przyjmuje listę nazw z etykiety i rodzaj produktu (`is_leave_on`: `true` –
zostaje na skórze, `false` – spłukiwany). Zwraca dla każdego składnika nazwę INCI, funkcje,
kolor (green, yellow, orange, grey – brak danych) i uzasadnienie.
Po uruchomieniu backendu dokumentacja i formularz do testów są pod http://localhost:8000/docs.

```
{"ingredients": ["Aqua (Water)", "Glycerin", "Parfum"], "is_leave_on": true}
```

## Analiza zdjęcia etykiety

- `POST /api/ocr` - zdjęcie etykiety (pole `file`, multipart/form-data). Zwraca surowy tekst,
  pewność odczytu OCR i listę rozpoznanych składników z dopasowaniem do bazy.
- `POST /api/match` - ręcznie poprawiony tekst (`{"text": "..."}`). Zwraca samą listę składników.
- `GET /api/categories` - kategorie produktów z bazy (z informacją `is_leave_on`).
- `POST /api/analyze` - składniki i kategoria produktu. Zwraca kolory składników,
  ocenę 0-100 i pewność analizy.

Opis wszystkich pól: `API-skanowania.md`.

Ręczny test na zdjęciu z dysku, bez uruchamiania serwera:

python -m app.ocr.test_pipeline sciezka/do/zdjecia.jpg

Testy: python -m pytest tests/test_scan.py tests/test_scan_api.py tests/test_scorer.py
