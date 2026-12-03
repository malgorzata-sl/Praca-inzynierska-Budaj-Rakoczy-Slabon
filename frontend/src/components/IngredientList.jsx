import { useState } from 'react'
import { levels } from '../data/sampleReport'

const PAGE_SIZE = 10

const filters = [
    { id: 'all', label: 'Wszystkie' },
    { id: 'safe', label: 'Bezpieczne' },
    { id: 'caution', label: 'Wymagające uwagi' },
    { id: 'harmful', label: 'Ryzykowne' },
]

function IngredientList({ ingredients }) {
    const [filter, setFilter] = useState('all')
    const [query, setQuery] = useState('')
    const [limit, setLimit] = useState(PAGE_SIZE)

    const visible = ingredients.filter((i) => {
        const matchesFilter = filter === 'all' || i.level === filter
        const text = `${i.name} ${i.namePl} ${i.role} ${i.description}`.toLowerCase()
        return matchesFilter && text.includes(query.toLowerCase())
    })

    const shown = visible.slice(0, limit)
    const remaining = visible.length - shown.length

    return (
        <section className="space-y-4">
            {/* Nagłówek, wyszukiwarka i filtry */}
            <div className="bg-surface-container-lowest p-5 rounded-2xl border border-outline-variant/40 custom-warm-shadow space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div>
                        <h2 className="text-headline-md font-headline-md text-on-surface">
                            Szczegółowa lista składników INCI
                        </h2>
                        <p className="text-body-sm font-body-sm text-on-surface-variant">
                            Funkcje kosmetologiczne i profil potencjalnego podrażnienia
                        </p>
                    </div>

                    <div className="relative w-full sm:w-56">
                        <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-outline">
                            <span className="material-symbols-outlined text-sm">filter_alt</span>
                        </span>
                        <input
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            placeholder="Filtruj składnik..."
                            type="text"
                            className="w-full pl-8 pr-3 py-1.5 text-body-sm bg-surface-container-low rounded-xl border border-outline-variant/40 focus:outline-none focus:border-primary text-on-surface placeholder:text-outline"
                        />
                    </div>
                </div>

                <div className="flex flex-wrap gap-2 pt-3 border-t border-outline-variant/20">
                    {filters.map((f) => {
                        const count =
                            f.id === 'all' ? ingredients.length : ingredients.filter((i) => i.level === f.id).length
                        const active = filter === f.id
                        return (
                            <button
                                key={f.id}
                                onClick={() => setFilter(f.id)}
                                className={`px-3.5 py-1.5 rounded-full text-label-md font-label-md transition-colors ${active
                                        ? 'bg-primary text-on-primary shadow-sm'
                                        : 'bg-surface-container-low text-on-surface-variant hover:text-on-surface border border-outline-variant/30'
                                    }`}
                            >
                                {f.label} ({count})
                            </button>
                        )
                    })}
                </div>
            </div>

            {/* Karty składników */}
            <div className="space-y-3">
                {shown.map((i) => {
                    const l = levels[i.level]
                    const tag = i.level === 'safe' ? (i.active ? 'Składnik aktywny' : 'Bazowy') : null

                    return (
                        <div
                            key={i.name}
                            className="bg-surface-container-lowest rounded-2xl border border-outline-variant/40 p-4 sm:p-5 custom-warm-shadow"
                            style={{ borderLeft: `4px solid ${l.dot}` }}
                        >
                            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                                <div className="space-y-1">
                                    <div className="flex flex-wrap items-center gap-2">
                                        <span className="text-headline-sm font-headline-sm font-semibold text-on-surface">
                                            {i.name}
                                        </span>
                                        <span className="text-body-sm font-body-sm text-outline">({i.namePl})</span>
                                        {tag && (
                                            <span
                                                className="px-2 py-0.5 rounded-full text-label-sm font-label-sm font-semibold"
                                                style={
                                                    i.active
                                                        ? { background: l.bg, color: l.text }
                                                        : { background: '#F0EDE9', color: '#534343' }
                                                }
                                            >
                                                {tag}
                                            </span>
                                        )}
                                    </div>
                                    <p className="text-body-sm text-on-surface-variant">
                                        <span className="font-semibold text-on-surface">{i.role}.</span> {i.description}
                                    </p>
                                </div>

                                <div
                                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl font-semibold text-label-md shrink-0 self-start sm:self-center"
                                    style={{ background: l.bg, color: l.text }}
                                >
                                    <span className="w-2 h-2 rounded-full" style={{ background: l.dot }}></span>
                                    {l.label}
                                </div>
                            </div>
                        </div>
                    )
                })}

                {visible.length === 0 && (
                    <p className="text-center text-body-md text-on-surface-variant py-8">
                        Brak składników spełniających kryteria.
                    </p>
                )}
                {remaining > 0 && (
                    <div className="text-center py-3">
                        <button
                            onClick={() => setLimit(limit + PAGE_SIZE)}
                            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-label-lg font-label-lg text-primary hover:bg-primary/5 transition-colors border border-primary/20"
                        >
                            <span className="material-symbols-outlined text-base">expand_circle_down</span>
                            Pokaż kolejne {Math.min(PAGE_SIZE, remaining)} (zostało {remaining})
                        </button>
                    </div>
                )}
            </div>
        </section>
    )
}

export default IngredientList