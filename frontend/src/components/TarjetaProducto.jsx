// Una tarjeta: la imagen ocupa la mayor parte; abajo, código y nombre.
// Nunca se muestra precio, stock ni proveedor: el cliente ve la pantalla.
function TarjetaProducto({ producto }) {
  return (
    <article className="flex flex-col overflow-hidden rounded-xl bg-white shadow-sm ring-1 ring-slate-200">
      {/* aspect-square: un cuadrado, ocupe el ancho que ocupe la tarjeta. */}
      <div className="aspect-square bg-slate-100">
        {producto.imagen_url ? (
          <img
            src={producto.imagen_url}
            alt={producto.nombre}
            loading="lazy"
            className="h-full w-full object-contain"
          />
        ) : (
          // Sin foto propia ni genérica del grupo: un recuadro con el grupo.
          <div className="flex h-full items-center justify-center p-3 text-center text-sm text-slate-400">
            {producto.grupo}
          </div>
        )}
      </div>
      <div className="p-3">
        <p className="font-mono text-sm font-semibold text-primario">
          {producto.codigo}
        </p>
        <h2 className="mt-1 text-sm leading-snug sm:text-base">
          {producto.nombre}
        </h2>
      </div>
    </article>
  )
}

export default TarjetaProducto
