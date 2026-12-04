function Disclaimer() {
    return (
        <div className="bg-surface-container-low rounded-2xl border border-outline-variant/40 p-6 space-y-3">
            <div className="flex items-center gap-2.5">
                <span className="w-9 h-9 rounded-xl bg-surface-container-high text-on-surface-variant flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-xl">info</span>
                </span>
                <h3 className="text-headline-sm font-headline-sm text-on-surface">To nie jest porada dermatologiczna</h3>
            </div>
            <p className="text-body-sm font-body-sm text-on-surface-variant">
                Raport powstał automatycznie na podstawie składu INCI odczytanego ze zdjęcia etykiety. Ma charakter
                wyłącznie informacyjny i nie zastępuje konsultacji z dermatologiem ani lekarzem.
            </p>
            <p className="text-body-sm font-body-sm text-on-surface-variant">
                Przy alergiach, chorobach skóry lub niepokojącej reakcji po użyciu skonsultuj się ze specjalistą. Przed
                pierwszym użyciem warto wykonać próbę uczuleniową.
            </p>
        </div>
    )
}

export default Disclaimer