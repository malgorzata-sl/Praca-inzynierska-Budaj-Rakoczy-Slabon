function StatsTiles({ ingredients }) {
    const count = (level) => ingredients.filter((i) => i.level === level).length

    const tiles = [
        { label: 'Łącznie składników', value: ingredients.length, icon: 'format_list_bulleted', color: '#534343', bg: '#FFFFFF' },
        { label: 'Bezpieczne', value: count('safe'), icon: 'check_circle', color: '#3F5F4E', bg: '#F3F7F4' },
        { label: 'Wymagające uwagi', value: count('caution'), icon: 'warning', color: '#7A5A14', bg: '#FCF7EC' },
        { label: 'Ryzykowne', value: count('harmful'), icon: 'dangerous', color: '#8C3B36', bg: '#FBF1EF' },
    ]

    return (
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {tiles.map((t) => (
                <div
                    key={t.label}
                    className="p-4 rounded-xl border flex flex-col justify-between"
                    style={{ borderColor: `${t.color}55`, background: t.bg }}
                >
                    <div className="flex items-center justify-between" style={{ color: t.color }}>
                        <span className="text-label-sm font-label-sm">{t.label}</span>
                        <span className="material-symbols-outlined text-base">{t.icon}</span>
                    </div>
                    <span className="mt-3 text-headline-lg font-headline-lg font-semibold" style={{ color: t.color }}>
                        {t.value}
                    </span>
                </div>
            ))}
        </section>
    )
}

export default StatsTiles