import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router'
import './index.css'
import App from './App.jsx'
import Admin from './paginas/Admin.jsx'
import Vitrina from './paginas/Vitrina.jsx'

// BrowserRouter lee la dirección del navegador y Routes elige qué página mostrar.
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="/vitrina" element={<Vitrina />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
