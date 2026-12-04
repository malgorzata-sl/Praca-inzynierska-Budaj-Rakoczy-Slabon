const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const USE_MOCK = true // zmień na false, gdy backend będzie gotowy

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

// Przykładowa odpowiedź w formacie uzgodnionym z zespołem
const mockResponse = {
    ocr: { text: 'AQUA, GLYCERIN, CERAMIDE NP, ...', confidence: 0.94 },
    summary:
        'Produkt zawiera zrównoważoną kompozycję humektantów oraz emolientów odbudowujących płaszcz lipidowy naskórka. Wykryto 1 konserwant oraz śladowy składnik zapachowy.',
    ingredients: [
        { inci: 'Aqua', functions: ['Solvent'], color: 'green', reason: null, is_care: false, matched: true },
        { inci: 'Glycerin', functions: ['Humectant', 'Skin conditioning'], color: 'green', reason: null, is_care: true, matched: true },
        { inci: 'Ceramide NP', functions: ['Skin conditioning'], color: 'green', reason: null, is_care: true, matched: true },
        { inci: 'Sodium Hyaluronate', functions: ['Humectant'], color: 'green', reason: null, is_care: true, matched: true },
        { inci: 'Niacinamide', functions: ['Skin conditioning'], color: 'green', reason: null, is_care: true, matched: true },
        { inci: 'Squalane', functions: ['Emollient'], color: 'green', reason: null, is_care: true, matched: true },
        { inci: 'Tocopherol', functions: ['Antioxidant'], color: 'green', reason: null, is_care: true, matched: true },
        { inci: 'Panthenol', functions: ['Skin conditioning', 'Soothing'], color: 'green', reason: null, is_care: true, matched: true },
        { inci: 'Cetearyl Alcohol', functions: ['Emollient', 'Emulsifying'], color: 'green', reason: null, is_care: false, matched: true },
        { inci: 'Phenoxyethanol', functions: ['Preservative'], color: 'yellow', reason: 'Dopuszczalny do 1% w UE; przy bardzo wrażliwej skórze może podrażniać.', is_care: false, matched: true },
        { inci: 'Citric Acid', functions: ['Buffering'], color: 'yellow', reason: null, is_care: false, matched: true },
        { inci: 'Parfum', functions: ['Masking'], color: 'orange', reason: 'Częsta przyczyna podrażnień i alergii przy skórze wrażliwej.', is_care: false, matched: true },
        { inci: 'Hexylene Glycol', functions: ['Solvent'], color: null, reason: null, is_care: false, matched: true },
        { inci: 'Xyz Test Ingredient', functions: [], color: null, reason: null, is_care: false, matched: false },
    ],
}

// Kolor z bazy -> poziom w raporcie. Szary / brak koloru = rozpoznany, ale brak danych.
const colorToLevel = { green: 'safe', yellow: 'caution', orange: 'harmful', gray: 'nodata' }

// TYMCZASOWO: ocenę liczymy tu z kolorów. Gdy backend zwróci własną, użyj jej.
function computeScore(ingredients) {
    const known = ingredients.filter((i) => i.level !== 'unknown' && i.level !== 'nodata')
    if (known.length === 0) return 0
    const points = { safe: 1, caution: 0.5, harmful: 0 }
    const sum = known.reduce((acc, i) => acc + points[i.level], 0)
    return Math.round((sum / known.length) * 100)
}

function scoreLabel(score) {
    if (score >= 80) return 'Bardzo dobry skład'
    if (score >= 60) return 'Dobry skład'
    if (score >= 40) return 'Przeciętny skład'
    return 'Słaby skład'
}

// Zamienia odpowiedź backendu na format używany przez ekrany
function toReport(data) {
    const ingredients = data.ingredients.map((i) => ({
        name: i.inci,
        namePl: '',
        role:
            i.matched === false
                ? 'Brak w bazie'
                : (i.functions || []).map((f) => functionsPl[f] || f).join(', ') || 'Brak danych',
        description: i.reason || '',
        level: i.matched === false ? 'unknown' : colorToLevel[i.color] || 'nodata',
        active: Boolean(i.is_care),
    }))
    const score = computeScore(ingredients)

    return {
        score,
        scoreLabel: scoreLabel(score),
        confidence: Math.round((data.ocr?.confidence ?? 0) * 100),
        summary: data.summary || '',
        ingredients,
    }
}

export async function analyzeLabel({ imageUrl, category }) {
    if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300))
        return toReport(mockResponse)
    }

    const blob = await (await fetch(imageUrl)).blob()
    const form = new FormData()
    form.append('image', blob, 'etykieta.jpg')
    form.append('category', category || '')

    const response = await fetch(`${API_URL}/api/analyze`, { method: 'POST', body: form })
    if (!response.ok) throw new Error(`Błąd serwera (${response.status})`)
    return toReport(await response.json())
}