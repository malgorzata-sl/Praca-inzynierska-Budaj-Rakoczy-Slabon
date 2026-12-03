const timeLabels = {
    morning: 'rano',
    evening: 'wieczorem',
    occasional: 'doraźnie / 1-2x w tygodniu',
}

//"category" łączy krok z kategorią z formularza.
const routine = [
    { category: 'Żel do mycia', title: 'Oczyszczanie', desc: 'Delikatna pianka lub emulsja myjąca.' },
    { category: 'Tonik / Esencja', title: 'Tonizacja', desc: 'Tonik lub esencja przywracająca skórze komfort.' },
    { category: 'Serum', title: 'Serum', desc: 'Lekkie serum ze składnikami aktywnymi.' },
    { category: 'Krem do twarzy', title: 'Krem', desc: 'Krem nawilżający lub odżywczy domykający pielęgnację.' },
    { category: 'SPF', title: 'Ochrona przeciwsłoneczna (rano)', desc: 'Krem z filtrem SPF na dzień.' },
]

function UsageGuide({ product }) {
    const times = (product.times || []).map((t) => timeLabels[t]).filter(Boolean)
    const goals = product.goals || []

    //krok produktu: jego kategoria, a dla "Inne" dodatkowy krok na końcu
    const known = routine.some((s) => s.category === product.category)
    const steps = known ? routine : [...routine, { category: product.category, extra: true }]

    const timeText = times.length > 0 ? `Pora stosowania: ${times.join(', ')}.` : 'Nie wybrano pory stosowania.'

    return (
        <div className="bg-surface-container-lowest rounded-2xl border border-outline-variant/40 p-6 custom-warm-shadow space-y-4">
            <div className="flex items-center gap-2.5">
                <span className="w-9 h-9 rounded-xl bg-secondary-container/40 text-secondary flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-xl" style={{ fontVariationSettings: "'FILL' 1" }}>
                        routine
                    </span>
                </span>
                <div>
                    <h3 className="text-headline-sm font-headline-sm text-on-surface">Jak stosować ten kosmetyk?</h3>
                    <p className="text-label-sm font-label-sm text-on-surface-variant">Kolejność w Twojej rutynie</p>
                </div>
            </div>

            <div className="space-y-3 pt-2">
                {steps.map((s, index) => {
                    const current = s.category === product.category
                    const number = index + 1

                    if (current) {
                        return (
                            <div
                                key={s.category}
                                className="flex items-start gap-3 p-3 rounded-xl bg-primary-fixed/20 border border-primary/20"
                            >
                                <span className="w-6 h-6 rounded-full bg-primary text-on-primary text-label-sm font-bold flex items-center justify-center shrink-0 mt-0.5 shadow-xs">
                                    {number}
                                </span>
                                <div>
                                    <span className="text-body-md font-bold text-primary block">{s.title || s.category}</span>
                                    <span className="text-body-sm text-on-surface-variant">{timeText}</span>
                                </div>
                            </div>
                        )
                    }

                    return (
                        <div key={s.category} className="flex items-start gap-3">
                            <span className="w-6 h-6 rounded-full bg-surface-container-low text-on-surface-variant text-label-sm font-bold flex items-center justify-center shrink-0 mt-0.5 border border-outline-variant/30">
                                {number}
                            </span>
                            <div>
                                <span className="text-body-md font-semibold text-on-surface block">{s.title}</span>
                                <span className="text-body-sm text-on-surface-variant">{s.desc}</span>
                            </div>
                        </div>
                    )
                })}
            </div>

            {goals.length > 0 && (
                <div className="space-y-2 pt-3 border-t border-outline-variant/20">
                    <span className="text-label-sm font-label-sm text-outline uppercase tracking-wider">Cel pielęgnacyjny</span>
                    <div className="flex flex-wrap gap-1.5">
                        {goals.map((g) => (
                            <span
                                key={g}
                                className="px-2.5 py-1 rounded-full text-label-sm font-label-sm bg-secondary-container/40 text-secondary border border-secondary-fixed"
                            >
                                {g}
                            </span>
                        ))}
                    </div>
                </div>
            )}
        </div>
    )
}

export default UsageGuide