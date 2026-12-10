import { useState } from 'react'
import { buscarProductos } from './api.js'
import TarjetaProducto from './components/TarjetaProducto.jsx'

// Página principal del vendedor. Mobile-first: las clases sin prefijo son para
// celular; las que empiezan con "sm:" o "lg:" se aplican en pantallas más anchas.
function App() {
  const [consulta, setConsulta] = useState('')
  // null = todavía no se buscó nada (distinto de "se buscó y no hubo nada").
  const [respuesta, setRespuesta] = useState(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState(null)

  async function buscar(evento) {
    evento.preventDefault() // que el formulario no recargue la página
    const texto = consulta.trim()
    if (!texto) return

    setCargando(true)
    setError(null)
    try {
      setRespuesta(await buscarProductos(texto))
    } catch {
      setError('No se pudo conectar con la API. ¿Está encendida?')
    } finally {
      setCargando(false) // finally: se ejecuta tanto si salió bien como si no
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="bg-primario px-4 py-3 text-white shadow">
        <h1 className="text-xl font-bold">CatalogoFerre</h1>
      </header>

      <main className="mx-auto max-w-5xl p-4">
        <form role="search" onSubmit={buscar} className="flex gap-2">
          <label htmlFor="consulta" className="sr-only">
            ¿Qué pide el cliente?
          </label>
          <input
            id="consulta"
            type="search"
            value={consulta}
            onChange={(evento) => setConsulta(evento.target.value)}
            placeholder="¿Qué pide el cliente? Ej: tubo de 3/4"
            autoComplete="off"
            className="min-w-0 flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3 text-lg shadow-sm focus:border-primario focus:ring-2 focus:ring-primario-claro focus:outline-none"
          />
          <button
            type="submit"
            disabled={cargando}
            className="rounded-xl bg-primario px-5 py-3 text-lg font-semibold text-white shadow-sm hover:brightness-110 disabled:opacity-60"
          >
            Buscar
          </button>
        </form>

        <section className="mt-4" aria-live="polite">
          {cargando && <p className="text-slate-500">Buscando…</p>}

          {error && <p className="text-red-700">{error}</p>}

          {!cargando && !error && respuesta?.resultados.length === 0 && (
            <p className="text-slate-500">
              No encontré productos para “{respuesta.consulta}”.
            </p>
          )}

          {!cargando && !error && respuesta?.resultados.length > 0 && (
            // 2 tarjetas por fila en celular, 3 en tablet, 4 en computadora.
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              {respuesta.resultados.map((producto) => (
                // key: React la usa para saber qué tarjeta es cuál al actualizar.
                <TarjetaProducto key={producto.id} producto={producto} />
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

export default App
