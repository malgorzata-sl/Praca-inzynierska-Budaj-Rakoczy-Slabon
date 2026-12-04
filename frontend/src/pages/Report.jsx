import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
// import { sampleReport } from '../data/sampleReport'
import ProductCard from '../components/ProductCard'
import StatsTiles from '../components/StatsTiles'
import IngredientList from '../components/IngredientList'
import AiSummary from '../components/AiSummary'
import UsageGuide from '../components/UsageGuide'
import Disclaimer from '../components/Disclaimer'
import ColorLegend from '../components/ColorLegend'

function Report() {
    const { state } = useLocation()
    const navigate = useNavigate()
    const [favorite, setFavorite] = useState(state?.product?.favorite ?? false)

    // wejście na adres bez skanu: wróć na stronę główną
    // if (!state) return <Navigate to="/" replace />
    if (!state?.report) return <Navigate to="/" replace />

    const { product, report } = state

    return (
        <main className="flex-grow max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-6 space-y-6">
            {/* Ścieżka i przyciski */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <nav className="flex items-center gap-2 text-body-sm font-body-sm text-on-surface-variant">
                    <Link to="/" className="hover:text-primary transition-colors flex items-center gap-1">
                        <span className="material-symbols-outlined text-base">home</span>
                        Panel główny
                    </Link>
                    <span className="material-symbols-outlined text-xs text-outline">chevron_right</span>
                    <span className="text-on-surface font-semibold truncate max-w-xs sm:max-w-md">
                        Raport: {product.name}
                    </span>
                </nav>

                <div className="flex items-center gap-2.5">
                    <button
                        onClick={() => navigate('/')}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-label-md font-label-md text-on-surface-variant hover:text-on-surface bg-surface-container-low hover:bg-surface-container border border-outline-variant/30 transition-colors"
                    >
                        <span className="material-symbols-outlined text-base">arrow_back</span>
                        Wróć
                    </button>
                    <button
                        onClick={() => window.print()}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-label-md font-label-md text-on-surface-variant hover:text-primary bg-surface-container-lowest hover:bg-surface-container-low border border-outline-variant/40 transition-colors shadow-sm"
                    >
                        <span className="material-symbols-outlined text-base">download</span>
                        Pobierz PDF
                    </button>
                    <button
                        onClick={() => setFavorite(!favorite)}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-label-md font-label-md text-primary bg-surface-container-lowest hover:bg-primary/5 border border-primary/20 transition-colors shadow-sm"
                    >
                        <span
                            className="material-symbols-outlined text-base text-primary"
                            style={{ fontVariationSettings: favorite ? "'FILL' 1" : "'FILL' 0" }}
                        >
                            favorite
                        </span>
                        {favorite ? 'W ulubionych' : 'Zapisz w ulubionych'}
                    </button>
                </div>
            </div>

            <ProductCard product={product} report={report} />
            <AiSummary summary={report.summary} />
            <StatsTiles ingredients={report.ingredients} />

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
                <div className="lg:col-span-8">
                    <IngredientList ingredients={report.ingredients} />
                </div>
                <aside className="lg:col-span-4 space-y-6"> 
                    <aside className="lg:col-span-4 space-y-6">
                        <UsageGuide product={product} />
                        <ColorLegend />
                        <Disclaimer />
                    </aside>
                </aside>
            </div>
        </main>
    )
}

export default Report