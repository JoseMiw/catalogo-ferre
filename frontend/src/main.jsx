import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import './index.css'
import Rutas from './Rutas.jsx'

// BrowserRouter lee la dirección del navegador; Rutas decide qué página mostrar.
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <Rutas />
    </BrowserRouter>
  </StrictMode>,
)
