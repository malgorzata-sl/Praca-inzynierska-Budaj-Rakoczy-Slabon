import { useEffect, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'

const stages = [
    { label: 'Odczyt tekstu ze zdjęcia (OCR)', icon: 'document_scanner', ms: 1500 },
    { label: 'Rozpoznawanie składników', icon: 'spellcheck', ms: 1500 },
    { label: 'Dopasowanie do bazy składników', icon: 'database', ms: 1500 },
    { label: 'Generowanie raportu', icon: 'summarize', ms: 1200 },
]

function Loading() {
    const { state } = useLocation()
    const navigate = useNavigate()
    const [current, setCurrent] = useState(0)

    useEffect(() => {
        if (!state) return

        if (current >= stages.length) {
            const done = setTimeout(() => navigate('/raport', { state, replace: true }), 400)
            return () => clearTimeout(done)
        }

        const timer = setTimeout(() => setCurrent((c) => c + 1), stages[current].ms)
        return () => clearTimeout(timer)
    }, [current, state, navigate])

    if (!state) return <Navigate to="/" replace />

    const progress = Math.round((Math.min(current, stages.length) / stages.length) * 100)

    return (
        <main className="flex-grow flex items-center justify-center px-6 py-12">
            <div className="w-full max-w-lg bg-surface-container-lowest rounded-3xl border border-outline-variant/30 custom-warm-shadow p-8 space-y-6">
                <div className="flex items-center gap-4">
                    {/* {state.imageUrl && (
                        <img
                            src={state.imageUrl}
                            alt="Zeskanowana etykieta"
                            className="w-16 h-16 rounded-xl object-cover border border-outline-variant/30"
                        />
                    )} */}
                    <div>
                        <h1 className="text-headline-sm font-headline-sm text-on-surface font-semibold">
                            Analizujemy skład produktu
                        </h1>
                        <p className="text-body-sm font-body-sm text-on-surface-variant">
                            {state.product?.name || 'Twój kosmetyk'}
                        </p>
                    </div>
                </div>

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
                                className={`flex items-center gap-3 text-body-sm font-body-sm ${done ? 'text-secondary' : active ? 'text-on-surface font-semibold' : 'text-outline'
                                    }`}
                            >
                                <span
                                    className={`material-symbols-outlined text-[20px] ${active ? 'animate-pulse' : ''}`}
                                >
                                    {done ? 'check_circle' : s.icon}
                                </span>
                                {s.label}
                            </li>
                        )
                    })}
                </ul>
            </div>
        </main>
    )
}

export default Loading