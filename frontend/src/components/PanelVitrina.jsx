import { useEffect, useState } from 'react'
import { buscarProductos, guardarVitrina, obtenerVitrina } from '../api.js'

const MINIMO = 20 // RF-12: se recomienda entre 20 y 50
const MAXIMO = 50

// Mueve el elemento de la posición "desde" a la posición "hacia".
// Devuelve una lista NUEVA: en React el estado no se modifica, se reemplaza.
function mover(lista, desde, hacia) {
  const copia = [...lista]
  const [elemento] = copia.splice(desde, 1) // lo saca
  copia.splice(hacia, 0, elemento) // y lo inserta en su nuevo lugar
  return copia
}

function Miniatura({ producto }) {
  return producto.imagen_url ? (
    <img
      src={producto.imagen_url}
      alt=""
      className="h-12 w-12 flex-none rounded bg-slate-100 object-contain"
    />
  ) : (
    <div className="h-12 w-12 flex-none rounded bg-slate-100" />
  )
}

// Elegir y ordenar los productos que pasan en la TV.
function PanelVitrina({ token }) {
  const [seleccion, setSeleccion] = useState([]) // productos en la vitrina, en orden
  const [guardados, setGuardados] = useState([]) // ids tal como están en la base
  const [cargando, setCargando] = useState(true)
  const [consulta, setConsulta] = useState('')
  const [resultados, setResultados] = useState(null)
  const [guardando, setGuardando] = useState(false)
  const [mensaje, setMensaje] = useState(null) // { tipo: 'ok' | 'error', texto }

  // Al abrir: traer la vitrina actual.
  useEffect(() => {
    obtenerVitrina()
      .then((productos) => {
        setSeleccion(productos)
        setGuardados(productos.map((p) => p.id))
      })
      .catch(() => setMensaje({ tipo: 'error', texto: 'No se pudo cargar la vitrina.' }))
      .finally(() => setCargando(false))
  }, [])

  const ids = seleccion.map((p) => p.id)
  // ¿Hay cambios sin guardar? Se compara la lista de ids, en orden.
  const hayCambios = ids.join(',') !== guardados.join(',')

  async function buscar(evento) {
    evento.preventDefault()
    if (!consulta.trim()) return
    try {
      setResultados((await buscarProductos(consulta.trim())).resultados)
    } catch {
      setMensaje({ tipo: 'error', texto: 'No se pudo conectar con la API.' })
    }
  }

  function agregar(producto) {
    setSeleccion((actual) => [...actual, producto])
    setMensaje(null)
  }

  function quitar(indice) {
    setSeleccion((actual) => actual.filter((_, i) => i !== indice))
    setMensaje(null)
  }

  function subirOBajar(indice, paso) {
    setSeleccion((actual) => mover(actual, indice, indice + paso))
    setMensaje(null)
  }

  async function guardar() {
    setGuardando(true)
    setMensaje(null)
    try {
      await guardarVitrina(ids, token)
      setGuardados(ids)
      setMensaje({ tipo: 'ok', texto: '✔ Vitrina guardada. La TV la mostrará en su próxima actualización.' })
    } catch (e) {
      setMensaje({ tipo: 'error', texto: e.message })
    } finally {
      setGuardando(false)
    }
  }

  return (
    <section className="mt-6 rounded-xl bg-white p-5 shadow-sm">
      <h2 className="text-lg font-semibold">Vitrina en la TV</h2>
      <p className="mt-1 text-sm text-slate-600">
        Elige entre {MINIMO} y {MAXIMO} productos y ordénalos: pasan en la TV en ese
        orden, uno tras otro.
      </p>

      <div className="mt-4 grid gap-6 lg:grid-cols-2">
        {/* Izquierda: buscar y agregar */}
        <div>
          <form role="search" onSubmit={buscar} className="flex gap-2">
            <label htmlFor="consulta-vitrina" className="sr-only">
              Buscar producto para la vitrina
            </label>
            <input
              id="consulta-vitrina"
              type="search"
              value={consulta}
              onChange={(e) => setConsulta(e.target.value)}
              placeholder="Busca un producto para agregar…"
              className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 focus:border-primario focus:outline-none focus:ring-4 focus:ring-primario-claro"
            />
            <button type="submit" className="rounded-lg bg-primario px-4 py-2 font-semibold text-white">
              Buscar
            </button>
          </form>
          {resultados?.length === 0 && (
            <p className="mt-3 text-sm text-slate-600">No encontré productos.</p>
          )}
          <ul className="mt-3 flex flex-col gap-2">
            {resultados?.map((producto) => {
              const yaEsta = ids.includes(producto.id)
              const lleno = seleccion.length >= MAXIMO
              return (
                <li key={producto.id} className="flex items-center gap-3">
                  <Miniatura producto={producto} />
                  <span className="min-w-0 flex-1 text-sm">
                    <span className="block font-mono text-xs text-primario">{producto.codigo}</span>
                    {producto.nombre}
                  </span>
                  <button
                    type="button"
                    onClick={() => agregar(producto)}
                    disabled={yaEsta || lleno}
                    className="rounded-lg border border-primario px-3 py-1 text-sm font-semibold text-primario disabled:border-slate-300 disabled:text-slate-400"
                  >
                    {yaEsta ? 'Agregado' : 'Agregar'}
                  </button>
                </li>
              )
            })}
          </ul>
        </div>

        {/* Derecha: la selección, en orden */}
        <div>
          <p className="font-medium">
            En la vitrina: {seleccion.length} de {MAXIMO}
          </p>
          {seleccion.length > 0 && seleccion.length < MINIMO && (
            <p className="mt-1 text-sm text-amber-700">
              Se recomiendan al menos {MINIMO}. Igual puedes guardar.
            </p>
          )}
          {cargando && <p className="mt-2 text-sm text-slate-600">Cargando…</p>}
          {!cargando && seleccion.length === 0 && (
            <p className="mt-2 text-sm text-slate-600">
              Todavía no hay productos. Búscalos a la izquierda y agrégalos.
            </p>
          )}
          <ol className="mt-2 flex flex-col gap-2">
            {seleccion.map((producto, indice) => (
              <li key={producto.id} className="flex items-center gap-2 rounded-lg border border-slate-200 p-2">
                <span className="w-6 text-right text-sm font-semibold text-slate-500">
                  {indice + 1}
                </span>
                <Miniatura producto={producto} />
                <span className="min-w-0 flex-1 text-sm">
                  <span className="block font-mono text-xs text-primario">{producto.codigo}</span>
                  {producto.nombre}
                </span>
                {/* aria-label: lo que lee un lector de pantalla en vez de la flecha */}
                <button
                  type="button"
                  onClick={() => subirOBajar(indice, -1)}
                  disabled={indice === 0}
                  aria-label={`Subir ${producto.nombre}`}
                  className="rounded border border-slate-300 px-2 py-1 disabled:opacity-30"
                >
                  ↑
                </button>
                <button
                  type="button"
                  onClick={() => subirOBajar(indice, 1)}
                  disabled={indice === seleccion.length - 1}
                  aria-label={`Bajar ${producto.nombre}`}
                  className="rounded border border-slate-300 px-2 py-1 disabled:opacity-30"
                >
                  ↓
                </button>
                <button
                  type="button"
                  onClick={() => quitar(indice)}
                  aria-label={`Quitar ${producto.nombre}`}
                  className="rounded border border-slate-300 px-2 py-1 text-red-700"
                >
                  ✕
                </button>
              </li>
            ))}
          </ol>
          <div className="mt-4 flex items-center gap-3">
            <button
              type="button"
              onClick={guardar}
              disabled={!hayCambios || guardando}
              className="rounded-lg bg-primario px-4 py-2 font-semibold text-white disabled:opacity-60"
            >
              {guardando ? 'Guardando…' : 'Guardar vitrina'}
            </button>
            {hayCambios && !guardando && (
              <span className="text-sm text-amber-700">Hay cambios sin guardar.</span>
            )}
          </div>
          {mensaje && (
            <p
              role={mensaje.tipo === 'error' ? 'alert' : 'status'}
              className={`mt-3 text-sm ${mensaje.tipo === 'error' ? 'text-red-700' : 'text-green-800'}`}
            >
              {mensaje.texto}
            </p>
          )}
        </div>
      </div>
    </section>
  )
}

export default PanelVitrina
