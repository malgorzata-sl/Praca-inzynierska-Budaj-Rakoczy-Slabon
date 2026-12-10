function AiSummary({ summary, status = 'done' }) {
    return (
        <section className="bg-gradient-to-r from-surface-container-lowest via-surface-container-low to-surface-container-lowest rounded-2xl border border-primary/20 p-6 sm:p-7 relative overflow-hidden custom-warm-shadow">
            <div className="absolute -right-8 -top-8 w-44 h-44 rounded-full bg-primary/5 pointer-events-none blur-2xl"></div>
            <div className="flex flex-col md:flex-row items-start gap-4 sm:gap-6 relative z-10">
                <div className="w-12 h-12 rounded-2xl bg-primary/10 border border-primary/20 flex items-center justify-center text-primary shrink-0">
                    <span
                        className={`material-symbols-outlined text-2xl ${status === 'loading' ? 'animate-pulse' : ''}`}
                        style={{ fontVariationSettings: "'FILL' 1" }}
                    >
                        auto_awesome
                    </span>
                </div>
                <div className="space-y-2 flex-1">
                    <h2 className="text-headline-md font-headline-md text-on-surface flex flex-wrap items-center gap-2">
                        Wnioski Asystenta AI SkiN
                        <span className="text-label-sm font-label-sm px-2.5 py-0.5 rounded-full bg-primary-fixed text-on-primary-fixed-variant">
                            Analiza automatyczna
                        </span>
                    </h2>

                    {status === 'loading' && (
                        <div className="space-y-2 pt-1" aria-live="polite">
                            <p className="text-body-sm font-body-sm text-outline">Generuję podsumowanie...</p>
                            <div className="space-y-2 animate-pulse">
                                <div className="h-3 rounded-full bg-primary/10 w-full"></div>
                                <div className="h-3 rounded-full bg-primary/10 w-11/12"></div>
                                <div className="h-3 rounded-full bg-primary/10 w-2/3"></div>
                            </div>
                        </div>
                    )}

                    {status === 'error' && (
                        <p className="text-body-md font-body-md text-on-surface-variant leading-relaxed">
                            Nie udało się wygenerować podsumowania. Szczegółową ocenę składników znajdziesz poniżej.
                        </p>
                    )}

                    {status === 'done' && (
                        <p className="text-body-md font-body-md text-on-surface-variant leading-relaxed">{summary}</p>
                    )}
                </div>
            </div>
        </section>
    )
}

export default AiSummary