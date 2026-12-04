import { useState } from 'react'

const emailOk = (v) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)

function PasswordInput({ id, value, onChange, placeholder, autoComplete, invalid }) {
    const [show, setShow] = useState(false)
    return (
        <div className="relative">
            <input
                id={id}
                type={show ? 'text' : 'password'}
                value={value}
                onChange={onChange}
                placeholder={placeholder}
                autoComplete={autoComplete}
                className={`field pr-11 ${invalid ? 'invalid' : ''}`}
            />
            <button
                type="button"
                aria-label={show ? 'Ukryj hasło' : 'Pokaż hasło'}
                onClick={() => setShow((s) => !s)}
                className="absolute inset-y-0 right-0 px-3 text-outline hover:text-primary"
            >
                <span className="material-symbols-outlined text-xl">{show ? 'visibility_off' : 'visibility'}</span>
            </button>
        </div>
    )
}

function Err({ text }) {
    return <p className="text-xs mt-1 text-[#8C3B36]">{text}</p>
}

function Auth() {
    const [mode, setMode] = useState('login')
    const [errors, setErrors] = useState({})
    const [message, setMessage] = useState('')
    const [form, setForm] = useState({
        email: '', pass: '', name: '', pass2: '', skin: '', terms: false,
    })

    const isLogin = mode === 'login'
    const set = (key) => (e) =>
        setForm({ ...form, [key]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

    function switchMode(m) {
        setMode(m)
        setErrors({})
        setMessage('')
    }

    function submit(e) {
        e.preventDefault()
        const err = {}
        if (!emailOk(form.email.trim())) err.email = 'Podaj poprawny adres e-mail.'
        if (isLogin) {
            if (!form.pass) err.pass = 'Wpisz hasło.'
        } else {
            if (!form.name.trim()) err.name = 'Podaj imię.'
            if (form.pass.length < 8) err.pass = 'Hasło musi mieć co najmniej 8 znaków.'
            if (!form.pass2 || form.pass2 !== form.pass) err.pass2 = 'Hasła nie są takie same.'
            if (!form.terms) err.terms = 'Musisz zaakceptować regulamin.'
        }
        setErrors(err)
        if (Object.keys(err).length === 0) {
            //API
            setMessage(isLogin ? 'Zalogowano (podgląd, bez serwera).' : 'Konto utworzone (podgląd, bez serwera).')
        } else {
            setMessage('')
        }
    }

    const tab = (active) =>
        `flex-1 py-2.5 rounded-xl text-sm font-semibold transition-all ${active ? 'bg-white text-primary shadow-sm' : 'text-on-surface-variant'
        }`

    return (
        <main className="flex-grow flex items-center justify-center px-4 py-10">
            <div className="w-full max-w-md">
                <div className="text-center mb-6">
                    <div className="w-14 h-14 mx-auto rounded-2xl bg-primary/10 border border-primary/20 flex items-center justify-center text-primary mb-3">
                        <span className="material-symbols-outlined text-3xl" style={{ fontVariationSettings: "'FILL' 1" }}>
                            document_scanner
                        </span>
                    </div>
                    <h1 className="text-[26px] leading-tight font-semibold">
                        {isLogin ? 'Witaj ponownie' : 'Załóż konto'}
                    </h1>
                    <p className="text-sm text-on-surface-variant mt-1">
                        {isLogin
                            ? 'Zaloguj się, aby zobaczyć swoje analizy kosmetyków.'
                            : 'Zapisuj analizy, ulubione produkty i dopasowanie do swojej skóry.'}
                    </p>
                </div>

                <div className="bg-surface-container-lowest rounded-2xl border border-outline-variant/40 p-6 sm:p-7 custom-warm-shadow">
                    <div className="flex gap-1 p-1 rounded-xl bg-surface-container-low border border-outline-variant/30 mb-6">
                        <button type="button" className={tab(isLogin)} onClick={() => switchMode('login')}>Logowanie</button>
                        <button type="button" className={tab(!isLogin)} onClick={() => switchMode('register')}>Rejestracja</button>
                    </div>

                    <form className="space-y-4" onSubmit={submit} noValidate>
                        {!isLogin && (
                            <div>
                                <label htmlFor="name" className="block text-sm font-semibold mb-1.5">Imię</label>
                                <input id="name" className={`field ${errors.name ? 'invalid' : ''}`} placeholder="np. Anna"
                                    autoComplete="given-name" value={form.name} onChange={set('name')} />
                                {errors.name && <Err text={errors.name} />}
                            </div>
                        )}

                        <div>
                            <label htmlFor="email" className="block text-sm font-semibold mb-1.5">Adres e-mail</label>
                            <input id="email" type="email" className={`field ${errors.email ? 'invalid' : ''}`}
                                placeholder="np. anna@example.com" autoComplete="email" value={form.email} onChange={set('email')} />
                            {errors.email && <Err text={errors.email} />}
                        </div>

                        <div>
                            <div className="flex items-center justify-between mb-1.5">
                                <label htmlFor="pass" className="block text-sm font-semibold">Hasło</label>
                                {isLogin && (
                                    <a href="#" className="text-xs font-semibold text-primary hover:underline">Nie pamiętasz hasła?</a>
                                )}
                            </div>
                            <PasswordInput id="pass" value={form.pass} onChange={set('pass')}
                                placeholder={isLogin ? 'Twoje hasło' : 'Min. 8 znaków'}
                                autoComplete={isLogin ? 'current-password' : 'new-password'} invalid={errors.pass} />
                            {errors.pass && <Err text={errors.pass} />}
                        </div>

                        {!isLogin && (
                            <>
                                <div>
                                    <label htmlFor="pass2" className="block text-sm font-semibold mb-1.5">Powtórz hasło</label>
                                    <PasswordInput id="pass2" value={form.pass2} onChange={set('pass2')}
                                        placeholder="Wpisz hasło ponownie" autoComplete="new-password" invalid={errors.pass2} />
                                    {errors.pass2 && <Err text={errors.pass2} />}
                                </div>

                                <div>
                                    <label htmlFor="skin" className="block text-sm font-semibold mb-1.5">
                                        Typ skóry <span className="font-normal text-outline">(opcjonalnie)</span>
                                    </label>
                                    <select id="skin" className="field" value={form.skin} onChange={set('skin')}>
                                        <option value="">Wybierz później</option>
                                        <option>Sucha</option>
                                        <option>Normalna</option>
                                        <option>Mieszana / tłusta</option>
                                        <option>Wrażliwa</option>
                                    </select>
                                </div>

                                <div>
                                    <label className="flex items-start gap-2 text-sm text-on-surface-variant cursor-pointer">
                                        <input type="checkbox" checked={form.terms} onChange={set('terms')}
                                            className="mt-0.5 rounded border-outline-variant text-primary" />
                                        <span>
                                            Akceptuję <a href="#" className="text-primary font-semibold hover:underline">Regulamin</a> i{' '}
                                            <a href="#" className="text-primary font-semibold hover:underline">Politykę prywatności</a>.
                                        </span>
                                    </label>
                                    {errors.terms && <Err text={errors.terms} />}
                                </div>
                            </>
                        )}

                        {isLogin && (
                            <label className="flex items-center gap-2 text-sm text-on-surface-variant cursor-pointer">
                                <input type="checkbox" className="rounded border-outline-variant text-primary" /> Zapamiętaj mnie
                            </label>
                        )}

                        <button type="submit"
                            className="w-full inline-flex items-center justify-center gap-2 bg-primary hover:bg-primary-container text-on-primary py-3 rounded-xl font-semibold text-sm transition-colors shadow-sm">
                            <span className="material-symbols-outlined text-lg">{isLogin ? 'login' : 'person_add'}</span>
                            {isLogin ? 'Zaloguj się' : 'Załóż konto'}
                        </button>
                    </form>

                    {message && (
                        <div className="mt-4 p-3 rounded-xl text-sm flex items-center gap-2" style={{ background: '#EAF1EC', color: '#3F5F4E' }}>
                            <span className="material-symbols-outlined text-lg">check_circle</span>
                            {message}
                        </div>
                    )}
                </div>

                <p className="text-center text-sm text-on-surface-variant mt-5">
                    {isLogin ? 'Nie masz konta? ' : 'Masz już konto? '}
                    <button type="button" onClick={() => switchMode(isLogin ? 'register' : 'login')}
                        className="text-primary font-semibold hover:underline">
                        {isLogin ? 'Zarejestruj się' : 'Zaloguj się'}
                    </button>
                </p>
            </div>
        </main>
    )
}

export default Auth