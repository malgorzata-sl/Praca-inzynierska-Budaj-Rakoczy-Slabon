// Poziomy ryzyka składnika i ich kolory
export const levels = {
    safe: { label: 'Bezpieczny', dot: '#6E9A80', bg: '#EAF1EC', text: '#3F5F4E' },
    caution: { label: 'Umiarkowany', dot: '#D1A23F', bg: '#FAF0DA', text: '#7A5A14' },
    harmful: { label: 'Ryzykowny', dot: '#D9822B', bg: '#FCEBD9', text: '#8A4A12' },
    unknown: { label: 'Nierozpoznany', dot: '#9A8F8F', bg: '#F0EDE9', text: '#534343' },
    nodata: { label: 'Brak danych', dot: '#9A8F8F', bg: '#F0EDE9', text: '#534343' },
    unknown: { label: 'Nierozpoznany', dot: '#9A8F8F', bg: '#F0EDE9', text: '#534343' },
}

export const sampleReport = {
    score: 82,
    scoreLabel: 'Bardzo dobry skład',
    confidence: 94,
    summary:
        'Produkt zawiera zrównoważoną kompozycję humektantów oraz emolientów odbudowujących płaszcz lipidowy naskórka. Wykryto 1 łagodny konserwant oraz śladowy składnik zapachowy.',
    ingredients: [
        { name: 'Aqua', namePl: 'Woda', role: 'Baza', description: 'Rozpuszczalnik, podstawa formuły.', level: 'safe', active: false },
        { name: 'Glycerin', namePl: 'Gliceryna', role: 'Humektant', description: 'Dobrze przebadany humektant o wysokiej tolerancji.', level: 'safe', active: false },
        { name: 'Ceramide NP', namePl: 'Ceramidy', role: 'Odbudowa bariery', description: 'Uzupełnia lipidy w warstwie rogowej i ogranicza utratę wody.', level: 'safe', active: true },
        { name: 'Sodium Hyaluronate', namePl: 'Kwas hialuronowy', role: 'Humektant', description: 'Wiąże wodę w skórze, nawilża i wygładza.', level: 'safe', active: true },
        { name: 'Niacinamide', namePl: 'Witamina B3', role: 'Regulacja sebum', description: 'Wspiera produkcję ceramidów i zmniejsza zaczerwienienia.', level: 'safe', active: true },
        { name: 'Squalane', namePl: 'Skwalan', role: 'Emolient', description: 'Lekko natłuszcza i zmiękcza skórę, nie obciążając jej.', level: 'safe', active: true },
        { name: 'Tocopherol', namePl: 'Witamina E', role: 'Antyoksydant', description: 'Neutralizuje wolne rodniki i chroni formułę przed utlenianiem.', level: 'safe', active: true },
        { name: 'Panthenol', namePl: 'Pantenol (B5)', role: 'Łagodzenie', description: 'Łagodzi podrażnienia i wspiera regenerację.', level: 'safe', active: true },
        { name: 'Caprylic/Capric Triglyceride', namePl: 'Trójglicerydy', role: 'Emolient', description: 'Lekki emolient pochodzenia roślinnego.', level: 'safe', active: false },
        { name: 'Cetearyl Alcohol', namePl: 'Alkohol cetearylowy', role: 'Emulgator', description: 'Zagęstnik i emulgator, nie wysusza skóry.', level: 'safe', active: false },
        { name: 'Phenoxyethanol', namePl: 'Fenoksyetanol', role: 'Konserwant', description: 'Dopuszczalny do 1% w UE; przy bardzo wrażliwej skórze może podrażniać.', level: 'caution', active: false },
        { name: 'Citric Acid', namePl: 'Kwas cytrynowy', role: 'Regulator pH', description: 'Dodawany w śladowej ilości, by ustawić pH zbliżone do skóry.', level: 'caution', active: false },
        { name: 'Parfum', namePl: 'Kompozycja zapachowa', role: 'Substancja zapachowa', description: 'Częsta przyczyna podrażnień i alergii przy skórze wrażliwej.', level: 'harmful', active: false },
    ],
}