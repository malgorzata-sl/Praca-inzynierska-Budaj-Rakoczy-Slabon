import { levels } from '../data/sampleReport'

function ProductCard({ product, imageUrl, report }) {
    const activeCount = report.ingredients.filter((i) => i.active).length
    const badges = [...(product.goals || []), ...(activeCount > 0 ? [`${activeCount} składników aktywnych`] : [])]

    return (
        <div className="bg-surface-container-lowest rounded-2xl border border-outline-variant/40 p-6 md:p-8 custom-warm-shadow flex flex-col gap-6">
            <div className="flex flex-col md:flex-row gap-6 items-start">
                {imageUrl && (
                    <img
                        src={imageUrl}
                        alt="Zdjęcie etykiety"
                        className="w-28 h-28 rounded-xl object-cover border border-outline-variant/30 shrink-0"
                    />
                )}

                <div className="flex-1 space-y-3 w-full">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-secondary-container/40 text-secondary text-label-sm font-label-sm">
                            <span className="w-1.5 h-1.5 rounded-full bg-secondary"></span>
                            {product.category}
                        </div>

                        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-xl bg-surface-container-low border border-outline-variant/30">
                            <div className="flex items-baseline gap-1">
                                <span className="text-headline-sm font-headline-sm font-bold text-secondary">{report.score}</span>
                                <span className="text-label-sm text-outline">/100</span>
                            </div>
                            <span className="h-4 w-px bg-outline-variant/40"></span>
                            <span className="text-label-sm font-semibold text-secondary flex items-center gap-1">
                                <span className="material-symbols-outlined text-xs" style={{ fontVariationSettings: "'FILL' 1" }}>
                                    shield
                                </span>
                                {report.scoreLabel}
                            </span>
                        </div>
                    </div>

                    <h1 className="text-headline-lg font-headline-lg text-on-surface leading-tight">{product.name}</h1>
                    {product.brand && (
                        <p className="text-body-md font-body-md text-on-surface-variant">{product.brand}</p>
                    )}

                    <div className="flex flex-wrap gap-1.5 pt-1">
                        {badges.map((b) => (
                            <span
                                key={b}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-label-sm font-label-sm bg-surface-container-low text-on-surface-variant border border-outline-variant/30"
                            >
                                <span className="material-symbols-outlined text-xs text-secondary">check</span>
                                {b}
                            </span>
                        ))}
                    </div>
                </div>
            </div>

            {/* Składniki jako kolorowe plakietki */}
            <div className="pt-4 border-t border-outline-variant/30 space-y-3">
                <div className="flex flex-wrap gap-4 text-body-sm text-on-surface-variant">
                    {Object.values(levels).map((l) => (
                        <span key={l.label} className="flex items-center gap-1.5">
                            <span className="w-2 h-2 rounded-full" style={{ background: l.dot }}></span>
                            {l.label}
                        </span>
                    ))}
                </div>
                <div className="flex flex-wrap gap-2">
                    {report.ingredients.map((i) => {
                        const l = levels[i.level]
                        return (
                            <span
                                key={i.name}
                                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-label-sm font-medium"
                                style={{ background: l.bg, color: l.text, border: `1px solid ${l.dot}40` }}
                            >
                                <span className="w-1.5 h-1.5 rounded-full" style={{ background: l.dot }}></span>
                                {i.name}
                            </span>
                        )
                    })}
                </div>
            </div>

            <div className="flex items-center gap-1.5 pt-3 border-t border-outline-variant/20 text-body-sm text-on-surface-variant">
                <span className="material-symbols-outlined text-xs text-primary">document_scanner</span>
                Pewność analizy: <strong className="text-on-surface font-semibold">{report.confidence}%</strong>
            </div>
        </div>
    )
}

export default ProductCard