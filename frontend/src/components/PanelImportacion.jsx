import { importarProductos } from '../api.js'
import PanelArchivo from './PanelArchivo.jsx'

// Importar productos (crea los nuevos y actualiza los existentes).
function PanelImportacion({ token }) {
  return (
    <PanelArchivo
      titulo="Importar productos"
      descripcion="Sube el archivo de productos (.xlsx o .csv). Primero se revisa sin guardar nada. Precio, stock y ventas se descartan al leer."
      enviar={(archivo, confirmar) => importarProductos(archivo, token, confirmar)}
      // Importar se activa si al menos una fila se puede guardar.
      hayQueImportar={(r) => r.nuevas + r.actualizadas > 0}
      resumenRevision={(r) => (
        <>
          <p className="font-medium">{r.leidas} filas leídas</p>
          <p className="mt-1">
            {r.nuevas} nuevas · {r.actualizadas} se actualizarán
          </p>
        </>
      )}
      resumenFinal={(r) => (
        <>
          <p className="font-medium">
            ✔ Importado: {r.nuevas} nuevos, {r.actualizadas} actualizados.
          </p>
          {r.sin_embedding > 0 && (
            <p className="mt-2 text-sm">
              {r.sin_embedding} productos todavía no aparecen en la búsqueda por
              descripción. Corre en tu PC:{' '}
              <code className="rounded bg-white px-1">py scripts/generar_embeddings.py</code>
            </p>
          )}
        </>
      )}
    />
  )
}

export default PanelImportacion
