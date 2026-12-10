import { useEffect, useRef, useState } from 'react'
import { buscarProductos, listarGrupos, listarMarcas } from './api.js'
import BotonVoz from './components/BotonVoz.jsx'
import DetalleProducto from './components/DetalleProducto.jsx'
import Filtros from './components/Filtros.jsx'
import TarjetaProducto from './components/TarjetaProducto.jsx'

// Página principal del vendedor. Mobile-first: las clases sin prefijo son para
// celular; las que empiezan con "sm:" o "lg:" se aplican en pantallas más anchas.
function App() {
  const [consulta, setConsulta] = useState('')
  // null = todavía no se buscó nada (distinto de "se buscó y no hubo nada").
  const [respuesta, setRespuesta] = useState(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState(null)

  // Filtros. '' = todos.
  const [grupos, setGrupos] = useState([])
  const [marcas, setMarcas] = useState([])
  const [grupoId, setGrupoId] = useState('')
  const [marcaId, setMarcaId] = useState('')

  // Aviso de la búsqueda por voz (permiso, no se oyó nada...). null = ninguno.
  const [avisoVoz, setAvisoVoz] = useState(null)

  // El producto abierto en el detalle (null = ninguno).
  const [abierto, setAbierto] = useState(null)

  // El texto de la última búsqueda hecha, para repetirla al cambiar un filtro.
  const [textoBuscado, setTextoBuscado] = useState('')

  // useRef guarda un valor que sobrevive entre renders sin redibujar la página.
  // Numera las búsquedas: si llegan respuestas fuera de orden (el vendedor
  // cambió el filtro dos veces rápido), solo se muestra la de la última.
  const ultimaBusqueda = useRef(0)

  // useEffect(función, [dependencias]): corre la función después de dibujar la
  // página, y otra vez cada vez que cambia algo de la lista.
  // [] vacío = solo una vez, al abrir la página: cargar los grupos.
  useEffect(() => {
    listarGrupos()
      .then(setGrupos)
      .catch(() => setGrupos([])) // sin grupos el buscador igual funciona
  }, [])

  // Cada vez que cambia el grupo: cargar sus marcas.
  useEffect(() => {
    let vigente = true
    listarMarcas(grupoId)
      .then((lista) => vigente && setMarcas(lista))
      .catch(() => vigente && setMarcas([]))
    // La función que se devuelve corre antes del siguiente cambio de grupo:
    // marca esta carga como vieja para que no pise a la nueva.
    return () => {
      vigente = false
    }
  }, [grupoId])

  async function ejecutarBusqueda(texto, filtros) {
    const numero = ++ultimaBusqueda.current
    setCargando(true)
    setError(null)
    try {
      const datos = await buscarProductos(texto, filtros)
      if (numero === ultimaBusqueda.current) setRespuesta(datos)
    } catch {
      if (numero === ultimaBusqueda.current) {
        setError('No se pudo conectar con la API. ¿Está encendida?')
      }
    } finally {
      // finally: se ejecuta tanto si salió bien como si no.
      if (numero === ultimaBusqueda.current) setCargando(false)
    }
  }

  // Busca un texto con los filtros elegidos. La usan el formulario y la voz.
  function buscarTexto(textoEscrito) {
    const texto = textoEscrito.trim()
    if (!texto) return
    setAvisoVoz(null)
    setTextoBuscado(texto)
    ejecutarBusqueda(texto, { grupoId, marcaId })
  }

  function buscar(evento) {
    evento.preventDefault() // que el formulario no recargue la página
    buscarTexto(consulta)
  }

  // Lo dictado se escribe en la caja (para que el vendedor vea qué se
  // entendió) y se busca de inmediato.
  function buscarPorVoz(texto) {
    setConsulta(texto)
    buscarTexto(texto)
  }

  function cambiarGrupo(nuevoGrupoId) {
    setGrupoId(nuevoGrupoId)
    setMarcaId('') // la marca elegida quizá no exista en el nuevo grupo
    // Si ya había una búsqueda en pantalla, se repite con el filtro nuevo.
    if (textoBuscado) ejecutarBusqueda(textoBuscado, { grupoId: nuevoGrupoId, marcaId: '' })
  }

  function cambiarMarca(nuevaMarcaId) {
    setMarcaId(nuevaMarcaId)
    if (textoBuscado) ejecutarBusqueda(textoBuscado, { grupoId, marcaId: nuevaMarcaId })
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
          <BotonVoz onTexto={buscarPorVoz} onError={setAvisoVoz} desactivado={cargando} />
          <button
            type="submit"
            disabled={cargando}
            className="rounded-xl bg-primario px-5 py-3 text-lg font-semibold text-white shadow-sm hover:brightness-110 disabled:opacity-60"
          >
            Buscar
          </button>
        </form>

        {avisoVoz && <p className="mt-2 text-sm text-amber-700">{avisoVoz}</p>}

        <Filtros
          grupos={grupos}
          marcas={marcas}
          grupoId={grupoId}
          marcaId={marcaId}
          onCambiarGrupo={cambiarGrupo}
          onCambiarMarca={cambiarMarca}
        />

        <section className="mt-4" aria-live="polite">
          {cargando && <p className="text-slate-500">Buscando…</p>}

          {error && <p className="text-red-700">{error}</p>}

          {!cargando && !error && respuesta?.resultados.length === 0 && (
            <p className="text-slate-500">
              No encontré productos para “{respuesta.consulta}”
              {(grupoId || marcaId) && ' con estos filtros'}.
            </p>
          )}

          {!cargando && !error && respuesta?.resultados.length > 0 && (
            // 2 tarjetas por fila en celular, 3 en tablet, 4 en computadora.
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              {respuesta.resultados.map((producto) => (
                // key: React la usa para saber qué tarjeta es cuál al actualizar.
                <TarjetaProducto key={producto.id} producto={producto} onAbrir={setAbierto} />
              ))}
            </div>
          )}
        </section>
      </main>

      {/* key: al abrir otro producto, el detalle empieza de cero (sin zoom). */}
      {abierto && (
        <DetalleProducto key={abierto.id} producto={abierto} onCerrar={() => setAbierto(null)} />
      )}
    </div>
  )
}

export default App
