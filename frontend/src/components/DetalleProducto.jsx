import { useEffect, useRef, useState } from 'react'

const AUMENTO = 2.5 // cuánto se agranda la imagen al tocarla

// Detalle a pantalla completa (en celular) con la imagen grande y zoom.
// <dialog> es un elemento del navegador para ventanas encima de la página:
// showModal() la abre, bloquea lo de atrás y cierra sola con la tecla Esc.
function DetalleProducto({ producto, onCerrar }) {
  const dialogo = useRef(null)
  const [zoom, setZoom] = useState(false)
  // Punto donde se tocó, en % de la imagen: el zoom crece desde ahí.
  const [origen, setOrigen] = useState('50% 50%')

  // Al aparecer el componente, abrir el diálogo.
  useEffect(() => {
    dialogo.current.showModal()
  }, [])

  const imagen = producto.imagen_grande_url ?? producto.imagen_url

  function alternarZoom(evento) {
    if (!zoom) {
      // getBoundingClientRect: posición y tamaño de la imagen en la pantalla.
      const caja = evento.currentTarget.getBoundingClientRect()
      const x = ((evento.clientX - caja.left) / caja.width) * 100
      const y = ((evento.clientY - caja.top) / caja.height) * 100
      setOrigen(`${x}% ${y}%`)
    }
    setZoom(!zoom)
  }

  function cerrarSiTocaFuera(evento) {
    // El fondo oscuro es parte del <dialog>: si el toque cae en el propio
    // diálogo (y no en su contenido), se tocó fuera.
    if (evento.target === dialogo.current) dialogo.current.close()
  }

  return (
    <dialog
      ref={dialogo}
      onClose={onCerrar} // Esc, la ✕ o tocar fuera: todos terminan aquí
      onClick={cerrarSiTocaFuera}
      aria-label={producto.nombre}
      className="m-0 h-full max-h-none w-full max-w-none bg-white p-0 backdrop:bg-black/60 sm:m-auto sm:h-auto sm:max-h-[95vh] sm:max-w-3xl sm:rounded-2xl"
    >
      <div className="flex h-full flex-col">
        <div className="flex items-center justify-between gap-3 border-b border-slate-200 px-4 py-2">
          <p className="font-mono text-lg font-semibold text-primario">{producto.codigo}</p>
          <button
            type="button"
            onClick={() => dialogo.current.close()}
            aria-label="Cerrar"
            className="rounded-full p-2 text-3xl leading-none text-slate-500 hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-primario-claro"
          >
            ×
          </button>
        </div>

        {/* overflow-hidden: la imagen agrandada no se sale del recuadro. */}
        <div className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden bg-slate-100 sm:h-[60vh] sm:flex-none">
          {imagen ? (
            <img
              src={imagen}
              alt={producto.nombre}
              onClick={alternarZoom}
              style={{ transform: zoom ? `scale(${AUMENTO})` : 'none', transformOrigin: origen }}
              className={`max-h-full max-w-full object-contain transition-transform duration-200 ${zoom ? 'cursor-zoom-out' : 'cursor-zoom-in'}`}
            />
          ) : (
            <p className="p-6 text-center text-slate-400">
              {producto.grupo}
              <span className="mt-1 block text-sm">Sin foto todavía</span>
            </p>
          )}
          {imagen && !zoom && (
            <p className="pointer-events-none absolute bottom-2 rounded-full bg-black/50 px-3 py-1 text-xs text-white">
              Toca la imagen para acercar
            </p>
          )}
        </div>

        <div className="p-4">
          <h2 className="text-xl leading-snug font-semibold">{producto.nombre}</h2>
          <p className="mt-1 text-slate-500">
            {producto.grupo}
            {producto.marca && ` · ${producto.marca}`}
          </p>
        </div>
      </div>
    </dialog>
  )
}

export default DetalleProducto
