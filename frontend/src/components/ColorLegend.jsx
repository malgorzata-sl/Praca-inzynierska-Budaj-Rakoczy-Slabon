import { levels } from '../data/sampleReport'

const items = [
    {
        key: 'safe',
        title: 'Zielony: korzystny lub neutralny',
        text: 'Pielęgnuje skórę (nawilża, łagodzi, wspiera barierę) albo jest bazą kosmetyku, np. woda, emulgatory, regulatory pH.',
    },
    {
        key: 'caution',
        title: 'Żółty: warto zwrócić uwagę',
        text: 'Składnik dodany głównie z powodów technologicznych, np. konserwant. Nie oznacza, że szkodzi, ale część osób może chcieć go unikać.',
    },
    {
        key: 'harmful',
        title: 'Pomarańczowy: potencjalnie problematyczny',
        text: 'U części osób może uczulać, podrażniać lub przesuszać, np. kompozycje zapachowe, alergeny, mocne detergenty.',
    },
    {
        key: 'nodata',
        title: 'Szary: brak danych',
        text: 'Składnik rozpoznany, ale nie mamy dość informacji, żeby go ocenić.',
    },
]

function ColorLegend() {
    return (
        <section className="bg-surface-container-lowest rounded-2xl border border-outline-variant/40 custom-warm-shadow p-5 space-y-4">
            <h2 className="text-label-lg font-label-lg font-semibold text-on-surface">Co oznaczają kolory</h2>

            <ul className="space-y-3">
                {items.map((item) => (
                    <li key={item.key} className="flex items-start gap-3">
                        <span
                            className="w-2.5 h-2.5 rounded-full shrink-0 mt-1.5"
                            style={{ background: levels[item.key].dot }}
                        ></span>
                        <div>
                            <p className="text-body-sm font-body-sm font-semibold text-on-surface">{item.title}</p>
                            <p className="text-body-sm font-body-sm text-on-surface-variant leading-relaxed">
                                {item.text}
                            </p>
                        </div>
                    </li>
                ))}
            </ul>

            <p className="text-label-sm font-label-sm text-outline leading-relaxed border-t border-outline-variant/30 pt-3">
                W produktach spłukiwanych (np. żel do mycia) kolor jest zwykle o jeden poziom łagodniejszy, bo kontakt ze
                skórą jest krótki. Wyjątkiem są składniki dopuszczone tylko w produktach spłukiwanych oraz mocne
                detergenty.
            </p>
        </section>
    )
}

export default ColorLegend