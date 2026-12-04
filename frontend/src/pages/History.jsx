import { Link } from 'react-router-dom'

function History() {
    return (
        <main className="flex-grow max-w-7xl mx-auto w-full px-6 sm:px-8 py-10">
            <h1 className="text-[26px] leading-tight font-semibold mb-1">Historia analiz</h1>
            <p className="text-sm text-on-surface-variant mb-8">
                Wszystkie produkty, które zeskanowałaś, od najnowszych.
            </p>

            <div className="bg-surface-container-lowest rounded-2xl border border-outline-variant/40 custom-warm-shadow p-10 text-center">
                <span className="material-symbols-outlined text-5xl text-outline">history</span>
                <h2 className="text-lg font-semibold mt-3">Brak zapisanych analiz</h2>
                <p className="text-sm text-on-surface-variant mt-1 mb-6">
                    Po pierwszym skanie raport pojawi się tutaj i będziesz mogła do niego wrócić.
                </p>
                <Link
                    to="/skaner"
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-primary hover:bg-primary-container text-on-primary text-sm font-semibold transition-colors"
                >
                    <span className="material-symbols-outlined text-lg">document_scanner</span>
                    Zeskanuj produkt
                </Link>
            </div>
        </main>
    )
}

export default History