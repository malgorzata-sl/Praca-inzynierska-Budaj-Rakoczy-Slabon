import { useRef, useState } from 'react'
import ReactCrop from 'react-image-crop'
import 'react-image-crop/dist/ReactCrop.css'

// przykładowa baza: nazwa INCI -> [nazwa wyświetlana, pewność dopasowania]
const BASE = {
    'aqua': ['Aqua (Woda oczyszczona)', 99],
    'niacinamide': ['Niacinamide (Wit. B3)', 99],
    'glycerin': ['Glycerin', 99],
    'ceramide np': ['Ceramide NP', 98],
    'sodium hyaluronate': ['Sodium Hyaluronate', 98],
    'panthenol': ['Panthenol (Wit. B5)', 99],
    'citric acid': ['Citric Acid (Regulator pH)', 94],
}

const INITIAL_TEXT =
    'Aqua, Niacinamide, Glycerin, Ceramide NP, Sodium Hyaluronate, Panthenol, Sodium Benzoate, Citric Acid'

const parse = (t) =>
    t
        .replace(/^\s*ingredients\s*:/i, '')
        .split(',')
        .map((s) => s.trim().replace(/\.$/, ''))
        .filter(Boolean)

// wspólne style kafelków
const tile = 'bg-surface-container-low border border-outline-variant/50 rounded-xl'
const tileBtn = `${tile} flex items-center justify-center gap-2 px-4 py-2.5 text-body-sm font-body-sm text-on-surface hover:bg-primary/5 hover:border-primary hover:text-primary transition-all cursor-pointer`
async function getCroppedBlob(image, crop) {
    const scaleX = image.naturalWidth / image.width
    const scaleY = image.naturalHeight / image.height
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(crop.width * scaleX)
    canvas.height = Math.round(crop.height * scaleY)
    const ctx = canvas.getContext('2d')
    ctx.drawImage(
        image,
        crop.x * scaleX,
        crop.y * scaleY,
        crop.width * scaleX,
        crop.height * scaleY,
        0,
        0,
        canvas.width,
        canvas.height
    )
    return new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.95))
}

function ScanPreviewModal({ isOpen, onClose, onRetry, imageUrl, onCropped, onConfirm }) {
    const imgRef = useRef(null)
    const [isCropping, setIsCropping] = useState(false)
    const [crop, setCrop] = useState()
    const [completedCrop, setCompletedCrop] = useState(null)

    const [text, setText] = useState(INITIAL_TEXT)
    const [draft, setDraft] = useState(INITIAL_TEXT)
    const [editing, setEditing] = useState(false)

    if (!isOpen) return null

    const found = parse(text).map((n) => ({ n, hit: BASE[n.toLowerCase()] }))
    const okCount = found.filter((f) => f.hit).length

    async function saveCrop() {
        if (!imgRef.current || !completedCrop?.width || !completedCrop?.height) return
        const blob = await getCroppedBlob(imgRef.current, completedCrop)
        onCropped(blob, URL.createObjectURL(blob))
        setIsCropping(false)
        setCrop(undefined)
        setCompletedCrop(null)
    }

    function cancelCrop() {
        setIsCropping(false)
        setCrop(undefined)
        setCompletedCrop(null)
    }

    function toggleEdit() {
        if (editing) {
            setText(draft)
        } else {
            setDraft(text)
        }
        setEditing(!editing)
    }

    return (
        <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-inverse-surface/40 backdrop-blur-sm overflow-y-auto"
            onClick={onClose}
        >
            <div
                className="relative w-full max-w-4xl min-h-[640px] flex flex-col bg-surface-container-lowest rounded-3xl border border-outline-variant/40 shadow-2xl custom-warm-shadow overflow-hidden my-auto"                onClick={(e) => e.stopPropagation()}
            >
                {/* Nagłówek */}
                <div className="flex items-start justify-between gap-4 px-6 sm:px-8 py-6 border-b border-outline-variant/30 bg-surface-container-low">
                    <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-3">
                            <h2 className="text-headline-md font-headline-md text-on-surface font-semibold tracking-tight">
                                Podgląd skanu i weryfikacja tekstu OCR
                            </h2>
                            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold text-[#3F5F4E]">
                                Sukces (98% pewności)
                            </span>
                        </div>
                        <p className="text-body-sm font-body-sm text-on-surface-variant leading-relaxed max-w-lg">
                            Porównaj zdjęcie z odczytaną listą składników. Jeśli coś się nie zgadza, popraw tekst przed
                            przejściem dalej.
                        </p>
                    </div>
                    <button
                        type="button"
                        aria-label="Zamknij"
                        onClick={onClose}
                        className="w-9 h-9 rounded-xl bg-surface-container hover:bg-surface-container-high text-on-surface-variant hover:text-on-surface flex items-center justify-center transition-colors shrink-0 cursor-pointer"
                    >
                        <span className="material-symbols-outlined text-[20px]">close</span>
                    </button>
                </div>

                {/* Treść */}
                <div className="flex-1 px-6 sm:px-8 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
                    {/* Lewa kolumna: zdjęcie */}
                    <div className="lg:col-span-5 space-y-2">
                        <p className="text-label-sm font-label-sm font-semibold text-on-surface">
                            Wgrane zdjęcie etykiety
                        </p>

                        <div className={`${tile} overflow-hidden flex items-center justify-center p-2 min-h-[240px]`}>
                            {isCropping ? (
                                <ReactCrop
                                    crop={crop}
                                    onChange={(c) => setCrop(c)}
                                    onComplete={(c) => setCompletedCrop(c)}
                                >
                                    <img
                                        ref={imgRef}
                                        src={imageUrl}
                                        alt="Zdjęcie etykiety"
                                        className="max-h-80 w-auto"
                                    />
                                </ReactCrop>
                            ) : (
                                <img
                                    src={imageUrl}
                                    alt="Zdjęcie etykiety ze składem INCI"
                                    className="max-h-80 w-auto"
                                />
                            )}
                        </div>

                        <div className="grid grid-cols-2 gap-2 pt-1">
                            {isCropping ? (
                                <>
                                    <button type="button" onClick={cancelCrop} className={tileBtn}>
                                        <span className="material-symbols-outlined text-[16px]">close</span>
                                        Anuluj
                                    </button>
                                    <button type="button" onClick={saveCrop} className={tileBtn}>
                                        <span className="material-symbols-outlined text-[16px]">check</span>
                                        Zapisz kadr
                                    </button>
                                </>
                            ) : (
                                <>
                                    <button type="button" onClick={() => setIsCropping(true)} className={tileBtn}>
                                        <span className="material-symbols-outlined text-[16px]">crop</span>
                                        Zmień kadr
                                    </button>
                                    <button type="button" onClick={onRetry} className={tileBtn}>
                                        <span className="material-symbols-outlined text-[16px]">refresh</span>
                                        Wybierz inne
                                    </button>
                                </>
                            )}
                        </div>
                    </div>

                    {/* Prawa kolumna: tekst i składniki */}
                    <div className="lg:col-span-7 space-y-5">
                        <div className="space-y-2">
                            <div className="flex items-center justify-between gap-3">
                                <p className="text-label-sm font-label-sm font-semibold text-on-surface">
                                    Surowy tekst odczytany z etykiety
                                </p>
                                <button
                                    type="button"
                                    onClick={toggleEdit}
                                    className="text-label-sm font-label-sm font-semibold text-primary hover:underline flex items-center gap-1 cursor-pointer"
                                >
                                    <span className="material-symbols-outlined text-[18px]">
                                        {editing ? 'check' : 'edit'}
                                    </span>
                                    <span>{editing ? 'Zapisz tekst' : 'Edytuj tekst OCR'}</span>
                                </button>
                            </div>

                            {editing ? (
                                <textarea
                                    value={draft}
                                    onChange={(e) => setDraft(e.target.value)}
                                    spellCheck={false}
                                    autoFocus
                                    className="w-full min-h-[110px] p-3 rounded-xl border border-primary bg-white font-mono text-body-sm leading-7 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/15"
                                />
                            ) : (
                                <div className={`${tile} p-4 font-mono text-body-sm leading-6 text-on-surface-variant`}>
                                    <span className="text-outline">INGREDIENTS:</span>{' '}
                                        {found.map((f, idx) => (
                                            <span key={`${f.n}-${idx}`}>
                                                <span className="whitespace-nowrap">
                                                    <span className="px-1.5 py-0.5 rounded-md bg-white text-on-surface border border-outline-variant/60">
                                                        {f.n}
                                                    </span>
                                                    {idx < found.length - 1 ? ',' : '.'}
                                                </span>
                                                {' '}
                                            </span>
                                        ))}
                                </div>
                            )}
                        </div>

                        <div className="space-y-2">
                            <div className="flex items-center justify-between gap-3">
                                <p className="text-label-sm font-label-sm font-semibold text-on-surface">
                                    Rozpoznane składniki w bazie SkiN
                                </p>
                                <span className="text-label-sm font-label-sm text-outline">
                                    {okCount}/{found.length} dopasowano
                                </span>
                            </div>
                            <div className="max-h-[236px] overflow-y-auto pr-1">
                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                    {found.map((f, idx) =>
                                        f.hit ? (
                                            <div
                                                key={`${f.n}-${idx}`}
                                                className={`${tile} px-4 py-3 flex items-center justify-between gap-2`}
                                            >
                                                <span className="text-body-sm font-body-sm truncate text-on-surface">
                                                    {f.hit[0]}
                                                </span>
                                                <span className="text-xs text-outline">{f.hit[1]}%</span>
                                            </div>
                                        ) : (
                                            <div
                                                key={`${f.n}-${idx}`}
                                                className="px-4 py-3 rounded-xl flex items-center justify-between gap-2 bg-white border border-dashed border-outline/60"
                                            >
                                                <span className="text-body-sm font-body-sm truncate text-on-surface">
                                                    {f.n}
                                                </span>
                                                <span className="text-xs text-outline whitespace-nowrap">
                                                    {/* Brak w bazie */}
                                                </span>
                                            </div>
                                        )
                                    )}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Stopka */}
                <div className="px-6 sm:px-8 py-5 border-t border-outline-variant/30 flex flex-col-reverse sm:flex-row items-center justify-between gap-3">
                    <button
                        type="button"
                        onClick={onRetry}
                        className="w-full sm:w-auto px-3 py-2 rounded-xl border border-outline-variant/50 hover:bg-surface-container text-on-surface-variant text-label-sm font-label-sm font-medium transition-colors text-center cursor-pointer flex items-center justify-center gap-1.5"
                    >
                        <span className="material-symbols-outlined text-[18px]">arrow_back</span>
                        Powtórz skanowanie
                    </button>
                    <div className="flex items-center gap-3 w-full sm:w-auto justify-end">
                        <span className="hidden md:inline text-xs text-outline whitespace-nowrap">
                            Krok 1 z 2: Weryfikacja skanu
                        </span>
                        <button
                            type="button"
                            onClick={onConfirm}
                            className="w-full sm:w-auto px-4 py-2 rounded-xl bg-primary hover:bg-primary-container text-on-primary text-label-sm font-label-sm font-semibold shadow-md custom-hover-lift transition-all flex items-center justify-center gap-2 cursor-pointer"
                        >
                            <span>Zatwierdź i zdefiniuj produkt</span>
                            <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default ScanPreviewModal