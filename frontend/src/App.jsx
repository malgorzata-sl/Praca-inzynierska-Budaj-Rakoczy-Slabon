import { Routes, Route } from 'react-router-dom'
import Header from './components/Header'
import Footer from './components/Footer'
import Dashboard from './pages/Dashboard'
import Loading from './pages/Loading'
import Report from './pages/Report'
import Scanner from './pages/Scanner'
import Auth from './pages/Auth'

function App() {
    return (
        <div className="bg-background text-on-surface min-h-screen flex flex-col font-body-md text-body-md">
            <Header />
            <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/analiza" element={<Loading />} />
                <Route path="/raport" element={<Report />} />
                <Route path="/skaner" element={<Scanner />} />
                <Route path="/logowanie" element={<Auth />} />
            </Routes>
            <Footer />
        </div>
    )
}

export default App