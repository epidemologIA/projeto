import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Header } from './components/Header'
import Farmacias from './pages/Farmacias'
import Gerenciar from './pages/Gerenciar'
import Inicio from './pages/Inicio'
import Mapa from './pages/Mapa'
import RedeNeural from './pages/RedeNeural'
import Sobre from './pages/Sobre'
import WhatsApp from './pages/WhatsApp'

export default function App() {
  return (
    <BrowserRouter>
      <Header />
      <Routes>
        <Route path="/" element={<Inicio />} />
        <Route path="/mapa" element={<Mapa />} />
        <Route path="/whatsapp" element={<Navigate to="/whatsapp/cadastro" replace />} />
        <Route path="/whatsapp/:modo" element={<WhatsApp />} />
        <Route path="/farmacias" element={<Farmacias />} />
        <Route path="/gerenciar" element={<Gerenciar />} />
        <Route path="/sobre" element={<Sobre />} />
        <Route path="/rede-neural" element={<RedeNeural />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
