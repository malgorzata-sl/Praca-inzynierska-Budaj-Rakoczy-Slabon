# API skanowania etykiet (OCR, dopasowanie, ocena)

Serwer: `uvicorn app.main:app --reload` w folderze `backend` (domyślnie `http://localhost:8000`).
CORS jest ustawiony na `http://localhost:5173`. Interaktywna dokumentacja: `http://localhost:8000/docs`.

## Jak to się łączy z ekranami

| Ekran na froncie | Endpoint |
|---|---|
| Podgląd skanu: po wgraniu zdjęcia | `POST /api/ocr` |
| Podgląd skanu: po „Zapisz tekst” (edycja OCR) | `POST /api/match` |
| Zdefiniuj produkt: lista kategorii | `GET /api/categories` |
| Ładowanie, potem raport | `POST /api/analyze` |

## POST /api/ocr

Formularz `multipart/form-data`, pole **`file`** (zdjęcie, max 10 MB). Można wysłać `Blob` z przycinania (`onCropped`).

```js
const form = new FormData()
form.append('file', blob, 'etykieta.jpg')
const res = await fetch('http://localhost:8000/api/ocr', { method: 'POST', body: form })
```

Odpowiedź:

```json
{
  "recognition_percent": 94.5,
  "text": "Krem do twarzy 50 ml\nSKŁADNIKI: Aqua (Water), Glycerin, ...",
  "ingredients": [
    { "detected": "AQUA (WATER)", "matched_inci": "AQUA", "match_type": "exact", "confidence": 1.0 },
    { "detected": "NIACINAMYDE", "matched_inci": "NIACINAMIDE", "match_type": "fuzzy", "confidence": 0.91 },
    { "detected": "XYZ", "matched_inci": null, "match_type": "unknown", "confidence": null }
  ],
  "matched_count": 2,
  "total_count": 3
}
```

- `recognition_percent`: „Sukces (98% pewności)” w nagłówku modala.
- `text`: pole „Surowy tekst odczytany z etykiety”.
- `ingredients`: lista „Rozpoznane składniki w bazie”, `confidence` × 100 to procent przy kafelku. `matched_inci: null` to ramka przerywana bez procentu.
- `matched_count` / `total_count`: licznik „7/8 dopasowano”.

Kody błędów: 400 pusty plik, 413 za duży, 422 to nie jest obraz, 503 baza lub OCR niedostępne.

## POST /api/match

Po edycji tekstu wysyłamy **cały tekst** (nie dzielimy go na froncie po przecinkach, bo parser radzi sobie z nawiasami typu `Parfum (Fragrance, Limonene)`):

```json
{ "text": "Aqua, Glycerin, Parfum (Fragrance, Limonene)" }
```

Odpowiedź: `ingredients`, `matched_count`, `total_count` (jak w `/api/ocr`, bez `text` i `recognition_percent`).

## GET /api/categories

```json
[ { "name": "Krem do twarzy", "is_leave_on": true }, { "name": "Żel do mycia", "is_leave_on": false } ]
```

Lista kategorii pochodzi z bazy. Dobrze, żeby `ProductDefineModal` brał nazwy stąd zamiast ze stałej tablicy, bo `/api/analyze` rozpoznaje kategorię po nazwie.

## POST /api/analyze

```json
{
  "ingredients": [ ...dokładnie to, co front dostał z /api/ocr albo /api/match... ],
  "category": "Krem do twarzy",
  "recognition_percent": 94.5
}
```

- `ingredients`: można przesłać obiekty z `/api/ocr` bez zmian (najlepiej) albo same nazwy (stringi).
- `category` (nazwa z bazy) albo `is_leave_on` (true/false). Gdy są oba, wygrywa `is_leave_on`.
- `recognition_percent`: pewność OCR z kroku 1. Przy samym wpisanym tekście pomiń.

Odpowiedź ma kształt z `sampleReport.js`, więc w `Report.jsx` wystarczy `const report = response`:

```json
{
  "score": 74,
  "scoreLabel": "Dobry skład",
  "confidence": 85.8,
  "summary": null,
  "counts": { "green": 3, "yellow": 1, "orange": 1, "unknown": 1 },
  "ingredients": [
    { "name": "GLYCERIN", "namePl": null, "role": "Humectant", "description": null,
      "level": "safe", "active": true, "labelName": "GLYCERIN", "matched": true }
  ]
}
```

## Co trzeba zmienić na froncie

1. **`level: "unknown"`**: składniki bez koloru w bazie i nierozpoznane dostają poziom `unknown`. Trzeba dodać go do `levels` w `sampleReport.js` (np. „Brak danych”, szary). Bez tego `IngredientList` się wywróci (`levels[i.level]` będzie `undefined`).
2. **Wartości `null`**: `namePl`, `role`, `description`, `summary` i `score` mogą być `null`. Trzeba ukryć „(null)” przy nazwie, kropkę po roli, pusty `AiSummary` i pokazać „brak oceny”, gdy `score` jest `null`.
3. **`name`** to nazwa INCI dokładnie jak w bazie (wielkie litery, np. `AQUA`). Jeśli ma wyglądać jak `Aqua`, trzeba to sformatować na froncie.
4. **Stan między ekranami**: `ingredients` i `recognition_percent` z kroku 1 muszą trafić do `navigate('/analiza', { state })`, a `Loading.jsx` ma wołać `/api/analyze` zamiast timerów (animacja etapów może zostać jako dekoracja).
5. `namePl` (polska nazwa) i `summary` (podsumowanie AI) nie mają jeszcze źródła w bazie, więc na razie są puste.
