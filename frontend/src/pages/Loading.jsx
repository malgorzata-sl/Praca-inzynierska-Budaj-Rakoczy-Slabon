import { useEffect, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { analyzeLabel } from '../api'

const stages = [
    { label: 'Odczyt tekstu ze zdjęcia (OCR)', icon: 'document_scanner' },
    { label: 'Rozpoznawanie składników', icon: 'spellcheck' },
    { label: 'Dopasowanie do bazy składników', icon: 'database' },
    { label: 'Generowanie raportu', icon: 'summarize' },
]

function Loading() {
    const { state } = useLocation()
    const navigate = useNavigate()
    const [current, setCurrent] = useState(0)
    const [error, setError] = useState(null)
    const [attempt, setAttempt] = useState(0)

    useEffect(() => {
        if (!state) return
        let cancelled = false

        const ticker = setInterval(() => {
            setCurrent((c) => Math.min(c + 1, stages.length - 1))
        }, 1200)

        const minDelay = new Promise((resolve) => setTimeout(resolve, 3000))

        Promise.all([
            analyzeLabel({
                ingredients: state.ingredients,
                isLeaveOn: state.product?.leaveOn,
                recognitionPercent: state.recognitionPercent,
            }),
            minDelay,
        ])
            .then(([report]) => {
                if (cancelled) return
                clearInterval(ticker)
                setCurrent(stages.length)
                setTimeout(() => {
                    if (!cancelled) navigate('/raport', { state: { ...state, report }, replace: true })
                }, 500)
            })
            .catch((err) => {
                if (cancelled) return
                clearInterval(ticker)
                setError(err.message || 'Nie udało się przeanalizować zdjęcia.')
            })

        return () => {
            cancelled = true
            clearInterval(ticker)
        }
    }, [state, navigate, attempt])

    function retry() {
        setError(null)
        setCurrent(0)
        setAttempt((a) => a + 1)
    }

    if (!state) return <Navigate to="/" replace />

    const progress = Math.round((Math.min(current, stages.length) / stages.length) * 100)

    return (
        <main className="flex-grow flex items-center justify-center px-6 py-12">
            <div className="w-full max-w-lg bg-surface-container-lowest rounded-3xl border border-outline-variant/30 custom-warm-shadow p-8 space-y-6">
                <div>
                    <h1 className="text-headline-sm font-headline-sm text-on-surface font-semibold">
                        {error ? 'Nie udało się dokończyć analizy' : 'Analizujemy skład produktu'}
                    </h1>
                    <p className="text-body-sm font-body-sm text-on-surface-variant">
                        {state.product?.name || 'Twój kosmetyk'}
                    </p>
                </div>

                {error ? (
                    <div className="space-y-4">
                        <div className="flex items-start gap-3 p-4 rounded-xl bg-error-container/50 text-on-error-container">
                            <span className="material-symbols-outlined text-[20px]">error</span>
                            <p className="text-body-sm font-body-sm">{error}</p>
                        </div>
                        <div className="flex gap-3">
                            <button
                                onClick={retry}
                                className="px-5 py-2.5 rounded-xl bg-primary hover:bg-primary-container text-on-primary text-label-lg font-label-lg font-semibold transition-colors cursor-pointer"
                            >
                                Spróbuj ponownie
                            </button>
                            <Link
                                to="/skaner"
                                className="px-5 py-2.5 rounded-xl border border-outline-variant/50 hover:bg-surface-container text-on-surface-variant text-label-lg font-label-lg font-medium transition-colors"
                            >
                                Wróć do skanera
                            </Link>
                        </div>
                    </div>
                ) : (
                    <>
                        <div className="h-2 rounded-full bg-surface-container overflow-hidden">
                            <div
                                className="h-full bg-secondary transition-all duration-700"
                                style={{ width: `${progress}%` }}
                            ></div>
                        </div>

                        <ul className="space-y-3">
                            {stages.map((s, i) => {
                                const done = i < current
                                const active = i === current
                                return (
                                    <li
                                        key={s.label}
                                        className={`flex items-center gap-3 text-body-sm font-body-sm ${done ? 'text-secondary' : active ? 'text-on-surface font-semibold' : 'text-outline'}`}
                                    >
                                        <span className={`material-symbols-outlined text-[20px] ${active ? 'animate-pulse' : ''}`}>
                                            {done ? 'check_circle' : s.icon}
                                        </span>
                                        {s.label}
                                    </li>
                                )
                            })}
                        </ul>
                    </>
                )}
            </div>
        </main>
    )
}

export default Loading