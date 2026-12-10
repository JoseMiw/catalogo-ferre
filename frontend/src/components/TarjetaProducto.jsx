// Una tarjeta: la imagen ocupa la mayor parte; abajo, código y nombre.
// Nunca se muestra precio, stock ni proveedor: el cliente ve la pantalla.
// Es un <button> para que se pueda tocar (y usar con teclado) y abrir el detalle.
// Dentro de un botón solo van elementos "de línea": por eso <span> en vez de
// <div> o <h2>, con la clase "block" para que se comporten como bloques.
function TarjetaProducto({ producto, onAbrir }) {
  return (
    <button
      type="button"
      onClick={() => onAbrir(producto)}
      className="flex flex-col overflow-hidden rounded-xl bg-white text-left shadow-sm ring-1 ring-slate-200 transition hover:ring-primario focus-visible:ring-2 focus-visible:ring-primario focus-visible:outline-none"
    >
      {/* aspect-square: un cuadrado, ocupe el ancho que ocupe la tarjeta. */}
      <span className="block aspect-square w-full bg-slate-100">
        {producto.imagen_url ? (
          <img
            src={producto.imagen_url}
            alt={producto.nombre}
            loading="lazy"
            className="h-full w-full object-contain"
          />
        ) : (
          // Sin foto propia ni genérica del grupo: un recuadro con el grupo.
          <span className="flex h-full items-center justify-center p-3 text-center text-sm text-slate-400">
            {producto.grupo}
          </span>
        )}
      </span>
      <span className="block p-3">
        <span className="block font-mono text-sm font-semibold text-primario">
          {producto.codigo}
        </span>
        <span className="mt-1 block text-sm leading-snug sm:text-base">
          {producto.nombre}
        </span>
      </span>
    </button>
  )
}

export default TarjetaProducto
