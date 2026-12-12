import { Suspense, lazy } from 'react'
import { Route, Routes } from 'react-router'
import App from './App.jsx'
import Vitrina from './paginas/Vitrina.jsx'

// El panel admin (y la librería de login de Supabase que usa) va en un
// archivo aparte: import() con paréntesis le dice a Vite "sepáralo", y lazy lo
// descarga recién cuando alguien entra a /admin. Así el vendedor y la TV no
// descargan código que nunca usan.
const Admin = lazy(() => import('./paginas/Admin.jsx'))

// Routes elige qué página mostrar según la dirección.
function Rutas() {
  return (
    <Routes>
      <Route path="/" element={<App />} />
      <Route
        path="/admin"
        element={
          // Suspense muestra "Cargando…" mientras baja el archivo del admin.
          <Suspense fallback={<p className="p-6 text-slate-500">Cargando…</p>}>
            <Admin />
          </Suspense>
        }
      />
      <Route path="/vitrina" element={<Vitrina />} />
    </Routes>
  )
}

export default Rutas
