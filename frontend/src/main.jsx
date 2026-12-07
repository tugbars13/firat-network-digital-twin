// Giriş noktası: fontlar (yerel, ADR-026 K11), stiller, sunucu verisi (TanStack Query), yönlendirme, bildirimler.
import { createRoot } from 'react-dom/client'
import { QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router'
import '@fontsource/inter/400.css'
import '@fontsource/inter/500.css'
import '@fontsource/inter/600.css'
import '@fontsource/space-grotesk/500.css'
import '@fontsource/space-grotesk/600.css'
import '@fontsource/jetbrains-mono/400.css'
import '@fontsource/jetbrains-mono/600.css'
import 'leaflet/dist/leaflet.css'
import './tasarim/temel.css'
import { sorguIstemcisiKur } from './api/sorgular.js'
import { BildirimSaglayici } from './durum/Bildirimler.jsx'
import App from './App.jsx'

const sorguIstemcisi = sorguIstemcisiKur()

createRoot(document.getElementById('root')).render(
  // StrictMode yok (P1 öncesiyle aynı): geliştirmede efektleri iki kez çalıştırır, 3B kamera uçuşu buna duyarlı
  <QueryClientProvider client={sorguIstemcisi}>
    <BrowserRouter>
      <BildirimSaglayici>
        <App />
      </BildirimSaglayici>
    </BrowserRouter>
  </QueryClientProvider>,
)
