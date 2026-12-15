import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource/instrument-serif/latin-400-italic.css'
import '@fontsource/jetbrains-mono/latin-500.css'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/v2/sw.js', { scope: '/v2/' }).catch(() => {})
  // a tapped notification hands us a page to open when it can't navigate the window itself (iPhone)
  navigator.serviceWorker.addEventListener('message', e => {
    const go = e.data?.go
    if (go && new URL(go).origin === location.origin) location.href = go
  })
}
