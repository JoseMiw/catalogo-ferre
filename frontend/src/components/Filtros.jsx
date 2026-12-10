// Listas de grupo y marca. No guarda nada: recibe lo elegido desde App y le
// avisa cuando cambia (así App decide qué hacer, por ejemplo volver a buscar).
// El valor '' significa "todos".
function Filtros({ grupos, marcas, grupoId, marcaId, onCambiarGrupo, onCambiarMarca }) {
  const estilo =
    'w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base focus:border-primario focus:ring-2 focus:ring-primario-claro focus:outline-none'

  return (
    <div className="mt-3 grid grid-cols-2 gap-2">
      <label>
        <span className="sr-only">Grupo</span>
        <select
          value={grupoId}
          onChange={(evento) => onCambiarGrupo(evento.target.value)}
          className={estilo}
        >
          <option value="">Todos los grupos</option>
          {grupos.map((grupo) => (
            <option key={grupo.id} value={grupo.id}>
              {grupo.nombre} ({grupo.cantidad})
            </option>
          ))}
        </select>
      </label>

      <label>
        <span className="sr-only">Marca</span>
        <select
          value={marcaId}
          onChange={(evento) => onCambiarMarca(evento.target.value)}
          className={estilo}
        >
          <option value="">Todas las marcas</option>
          {marcas.map((marca) => (
            <option key={marca.id} value={marca.id}>
              {marca.nombre} ({marca.cantidad})
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}

export default Filtros
