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
// Przykładowa odpowiedź w formacie backendu (AnalysisResponse)
const mockResponse = {
    recognition_percent: 94,
    ingredients: [
        { label_name: 'AQUA', inci: 'Aqua', matched: true, functions: ['Solvent'], color: 'green', reason: null },
        { label_name: 'GLYCERIN', inci: 'Glycerin', matched: true, functions: ['Humectant', 'Skin conditioning'], color: 'green', reason: null },
        { label_name: 'CERAMIDE NP', inci: 'Ceramide NP', matched: true, functions: ['Skin conditioning'], color: 'green', reason: null },
        { label_name: 'SODIUM HYALURONATE', inci: 'Sodium Hyaluronate', matched: true, functions: ['Humectant'], color: 'green', reason: null },
        { label_name: 'NIACINAMIDE', inci: 'Niacinamide', matched: true, functions: ['Skin conditioning'], color: 'green', reason: null },
        { label_name: 'SQUALANE', inci: 'Squalane', matched: true, functions: ['Emollient'], color: 'green', reason: null },
        { label_name: 'TOCOPHEROL', inci: 'Tocopherol', matched: true, functions: ['Antioxidant'], color: 'green', reason: null },
        { label_name: 'PANTHENOL', inci: 'Panthenol', matched: true, functions: ['Skin conditioning', 'Soothing'], color: 'green', reason: null },
        { label_name: 'CETEARYL ALCOHOL', inci: 'Cetearyl Alcohol', matched: true, functions: ['Emollient', 'Emulsifying'], color: 'green', reason: null },
        { label_name: 'PHENOXYETHANOL', inci: 'Phenoxyethanol', matched: true, functions: ['Preservative'], color: 'yellow', reason: 'Dopuszczalny do 1% w UE; przy bardzo wrażliwej skórze może podrażniać.' },
        { label_name: 'CITRIC ACID', inci: 'Citric Acid', matched: true, functions: ['Buffering'], color: 'yellow', reason: null },
        { label_name: 'PARFUM', inci: 'Parfum', matched: true, functions: ['Masking'], color: 'orange', reason: 'Częsta przyczyna podrażnień i alergii przy skórze wrażliwej.' },
        { label_name: 'HEXYLENE GLYCOL', inci: 'Hexylene Glycol', matched: true, functions: ['Solvent'], color: 'gray', reason: null },
        { label_name: 'XYZ TEST INGREDIENT', inci: null, matched: false, functions: [], color: 'gray', reason: null },
    ],
}

// Kolor z bazy -> poziom w raporcie. Szary = rozpoznany, ale brak danych.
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
        name: i.inci ?? i.label_name,
        namePl: '',
        role:
            i.matched === false
                ? 'Brak w bazie'
                : (i.functions || []).map((f) => functionsPl[f] || f).join(', ') || 'Brak danych',
        description: i.reason || '',
        level: i.matched === false ? 'unknown' : colorToLevel[i.color] || 'nodata',
    }))
    const score = computeScore(ingredients)

    return {
        score,
        scoreLabel: scoreLabel(score),
        confidence: data.recognition_percent ?? 0,
        summary: '',
        raw: data.ingredients,
        ingredients,
    }
}

export async function analyzeLabel({ ingredients, isLeaveOn }) {
    if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300))
        return toReport(mockResponse)
    }

    const response = await fetch(`${API_URL}/api/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ingredients, is_leave_on: isLeaveOn ?? true }),
    })
    if (!response.ok) throw new Error(`Błąd serwera (${response.status})`)
    return toReport(await response.json())
}

const mockSummary =
    'Produkt zawiera zrównoważoną kompozycję humektantów oraz emolientów odbudowujących płaszcz lipidowy naskórka. Wykryto 1 konserwant oraz składnik zapachowy, na który warto zwrócić uwagę przy skórze wrażliwej.'

export async function fetchSummary({ category, report }) {
    if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 1500))
        return mockSummary
    }

    const response = await fetch(`${API_URL}/api/summary`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category, ingredients: report.raw }),
    })
    if (!response.ok) throw new Error(`Błąd serwera (${response.status})`)
    const data = await response.json()
    return data.summary
}