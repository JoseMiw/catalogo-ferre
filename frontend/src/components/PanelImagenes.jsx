import { useState } from 'react'
import { buscarProductos, subirImagen } from '../api.js'

// Mismo límite que la API: así se avisa al momento, sin esperar la subida.
const TAMANO_MAXIMO = 10 * 1024 * 1024

// Una tarjeta del panel: la foto actual y el botón para subir una nueva.
function TarjetaSubida({ producto, token, onSubida }) {
  const [subiendo, setSubiendo] = useState(false)
  const [error, setError] = useState(null)

  async function elegirFoto(evento) {
    const archivo = evento.target.files[0]
    // Vaciar el campo: así se puede volver a elegir el mismo archivo.
    evento.target.value = ''
    if (!archivo) return // cerró la ventana sin elegir nada
    if (archivo.size > TAMANO_MAXIMO) {
      setError('La foto pesa más de 10 MB.')
      return
    }
    setSubiendo(true)
    setError(null)
    try {
      const urls = await subirImagen(producto.id, archivo, token)
      onSubida(producto.id, {
        imagen_url: urls.imagen_miniatura_url,
        imagen_grande_url: urls.imagen_url,
      })
    } catch (e) {
      setError(e.message)
    } finally {
      setSubiendo(false) // "finally" corre tanto si salió bien como si falló
    }
  }

  return (
    <div className="flex flex-col overflow-hidden rounded-xl bg-white shadow-sm ring-1 ring-slate-200">
      <div className="aspect-square w-full bg-slate-100">
        {producto.imagen_url ? (
          <img
            src={producto.imagen_url}
            alt={producto.nombre}
            loading="lazy"
            className={`h-full w-full object-contain ${subiendo ? 'opacity-40' : ''}`}
          />
        ) : (
          <div className="flex h-full items-center justify-center p-3 text-center text-sm text-slate-400">
            Sin foto
          </div>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <span className="font-mono text-sm font-semibold text-primario">{producto.codigo}</span>
        <span className="text-sm leading-snug">{producto.nombre}</span>
        {/* El <input type="file"> real está oculto (sr-only) dentro del <label>:
            tocar el label abre el selector. En el celular, accept="image/*"
            ofrece tomar la foto con la cámara o elegirla de la galería. */}
        <label
          className={`mt-auto rounded-lg px-3 py-2 text-center text-sm font-semibold ${
            subiendo
              ? 'cursor-wait bg-slate-200 text-slate-500'
              : 'cursor-pointer bg-primario text-white focus-within:ring-4 focus-within:ring-primario-claro'
          }`}
        >
          {subiendo ? 'Subiendo… (hasta 1 min si la API dormía)' : 'Subir foto'}
          <input
            type="file"
            accept="image/*"
            disabled={subiendo}
            onChange={elegirFoto}
            className="sr-only"
          />
        </label>
        {error && (
          <p role="alert" className="text-sm text-red-700">
            {error}
          </p>
        )}
      </div>
    </div>
  )
}

// Buscador del admin para encontrar productos y subirles la foto.
function PanelImagenes({ token }) {
  const [consulta, setConsulta] = useState('')
  const [productos, setProductos] = useState(null) // null = aún no se buscó
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState(null)

  async function buscar(evento) {
    evento.preventDefault()
    const texto = consulta.trim()
    if (!texto) return
    setCargando(true)
    setError(null)
    try {
      const respuesta = await buscarProductos(texto)
      setProductos(respuesta.resultados)
    } catch {
      setError('No se pudo conectar con la API.')
    } finally {
      setCargando(false)
    }
  }

  // Cuando una foto se sube, se actualiza solo ese producto en la lista.
  function alSubir(id, cambios) {
    setProductos((actuales) =>
      actuales.map((p) => (p.id === id ? { ...p, ...cambios } : p)),
    )
  }

  return (
    <section className="mt-6">
      <h2 className="text-lg font-semibold">Fotos de productos</h2>
      <form role="search" onSubmit={buscar} className="mt-3 flex gap-2">
        <label htmlFor="consulta-admin" className="sr-only">
          Buscar producto
        </label>
        <input
          id="consulta-admin"
          type="search"
          value={consulta}
          onChange={(e) => setConsulta(e.target.value)}
          placeholder="Busca el producto: martillo, M6836…"
          className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-lg focus:border-primario focus:outline-none focus:ring-4 focus:ring-primario-claro"
        />
        <button
          type="submit"
          disabled={cargando}
          className="rounded-lg bg-primario px-4 py-2 font-semibold text-white disabled:opacity-60"
        >
          Buscar
        </button>
      </form>

      {cargando && <p className="mt-4 text-slate-600">Buscando…</p>}
      {error && (
        <p role="alert" className="mt-4 text-red-700">
          {error}
        </p>
      )}
      {productos?.length === 0 && (
        <p className="mt-4 text-slate-600">No encontré productos para “{consulta}”.</p>
      )}
      {productos?.length > 0 && (
        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {productos.map((producto) => (
            <TarjetaSubida
              key={producto.id}
              producto={producto}
              token={token}
              onSubida={alSubir}
            />
          ))}
        </div>
      )}
    </section>
  )
}

export default PanelImagenes
