const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const USE_MOCK_SUMMARY = true // zmień na false, gdy będzie /api/summary

// Tłumaczenie funkcji z bazy (po angielsku) na polski. Brakujące zostają po angielsku.
const functionsPl = {
    'Abrasive': 'Ścierny', 'Absorbent': 'Wchłaniający', 'Anticaking': 'Przeciwzbrylający',
    'Anticorrosive': 'Przeciwkorozyjny', 'Antidandruff': 'Przeciwłupieżowy', 'Antifoaming': 'Przeciwpieniący',
    'Antimicrobial': 'Przeciwdrobnoustrojowy', 'Antioxidant': 'Antyoksydant', 'Antiperspirant': 'Antyperspirant',
    'Antiplaque': 'Przeciw płytce nazębnej', 'Antiseborrhoeic': 'Przeciwłojotokowy', 'Antistatic': 'Antystatyczny',
    'Astringent': 'Ściągający', 'Binding': 'Wiążący', 'Bleaching': 'Wybielający', 'Buffering': 'Regulator pH',
    'Bulking': 'Wypełniający', 'Chelating': 'Chelatujący', 'Cleansing': 'Oczyszczający',
    'Cosmetic colorant': 'Barwnik kosmetyczny', 'Denaturant': 'Denaturant', 'Deodorant': 'Dezodorujący',
    'Depilatory': 'Depilujący', 'Detangling': 'Ułatwiający rozczesywanie', 'Emollient': 'Emolient',
    'Emulsifying': 'Emulgujący', 'Emulsion stabilising': 'Stabilizator emulsji', 'Film forming': 'Tworzący film',
    'Foaming': 'Pieniący', 'Foam boosting': 'Wzmacniający pianę', 'Gel forming': 'Żelujący',
    'Hair conditioning': 'Odżywiający włosy', 'Hair dyeing': 'Koloryzujący włosy', 'Hair fixing': 'Utrwalający włosy',
    'Hair waving or straightening': 'Ondulacja lub prostowanie włosów', 'Humectant': 'Humektant',
    'Hydrotrope': 'Hydrotrop', 'Keratolytic': 'Złuszczający', 'Masking': 'Maskujący zapach',
    'Moisturising': 'Nawilżający', 'Nail conditioning': 'Odżywiający paznokcie', 'Opacifying': 'Zmętniający',
    'Oral care': 'Do jamy ustnej', 'Oxidising': 'Utleniający', 'Pearlescent': 'Perłowy', 'Plasticiser': 'Plastyfikator',
    'Preservative': 'Konserwant', 'Propellant': 'Propelent', 'Reducing': 'Redukujący', 'Refatting': 'Natłuszczający',
    'Refreshing': 'Odświeżający', 'Skin conditioning': 'Pielęgnujący skórę', 'Skin protecting': 'Ochronny dla skóry',
    'Smoothing': 'Wygładzający', 'Solvent': 'Rozpuszczalnik', 'Soothing': 'Łagodzący', 'Stabilising': 'Stabilizator',
    'Surfactant': 'Środek powierzchniowo czynny', 'Tanning': 'Opalający', 'Tonic': 'Tonizujący',
    'UV absorber': 'Pochłaniacz UV', 'UV filter': 'Filtr UV', 'Viscosity controlling': 'Regulator lepkości',
}

function errorMessage(status) {
    if (status === 400) return 'Plik jest pusty.'
    if (status === 413) return 'Zdjęcie jest za duże (maksymalnie 10 MB).'
    if (status === 422) return 'Nieprawidłowe dane lub plik nie jest zdjęciem.'
    if (status === 503) return 'Baza lub OCR są chwilowo niedostępne.'
    return `Błąd serwera (${status})`
}

async function request(path, options) {
    let response
    try {
        response = await fetch(`${API_URL}${path}`, options)
    } catch {
        throw new Error('Nie można połączyć się z serwerem. Sprawdź, czy backend jest uruchomiony.')
    }
    if (!response.ok) throw new Error(errorMessage(response.status))
    return response.json()
}

function postJson(path, body) {
    return request(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    })
}

// Krok 1: zdjęcie -> tekst + składniki
export async function readLabel(blob) {
    const form = new FormData()
    form.append('file', blob, 'etykieta.jpg')
    const data = await request('/api/ocr', { method: 'POST', body: form })
    return {
        text: data.text ?? '',
        recognitionPercent: data.recognition_percent ?? 0,
        ingredients: data.ingredients ?? [],
        matchedCount: data.matched_count ?? 0,
        totalCount: data.total_count ?? 0,
    }
}

// Krok 1: po poprawieniu tekstu przez użytkownika
export async function matchText(text) {
    const data = await postJson('/api/match', { text })
    return {
        ingredients: data.ingredients ?? [],
        matchedCount: data.matched_count ?? 0,
        totalCount: data.total_count ?? 0,
    }
}

function translateRole(role) {
    if (!role) return ''
    return role
        .split(/\s*[,;]\s*/)
        .map((f) => functionsPl[f] || f)
        .join(', ')
}

// Raport z backendu jest już w formacie ekranów. Tu tylko tłumaczymy funkcje i zamieniamy null na puste wartości.
export async function analyzeLabel({ ingredients, isLeaveOn, recognitionPercent }) {
    const data = await postJson('/api/analyze', {
        ingredients,
        is_leave_on: isLeaveOn ?? true,
        recognition_percent: recognitionPercent,
    })
    return {
        ...data,
        confidence: data.confidence ?? 0,
        ingredients: data.ingredients.map((i) => ({
            ...i,
            namePl: i.namePl ?? '',
            role: i.matched === false ? 'Brak w bazie' : translateRole(i.role) || 'Brak danych',
            description: i.description ?? '',
        })),
    }
}

const mockSummary =
    'Produkt zawiera zrównoważoną kompozycję humektantów oraz emolientów odbudowujących płaszcz lipidowy naskórka. Wykryto 1 konserwant oraz składnik zapachowy, na który warto zwrócić uwagę przy skórze wrażliwej.'

export async function fetchSummary({ category, report }) {
    if (USE_MOCK_SUMMARY) {
        await new Promise((resolve) => setTimeout(resolve, 1500))
        return mockSummary
    }
    const data = await postJson('/api/summary', { category, ingredients: report.ingredients })
    return data.summary
}