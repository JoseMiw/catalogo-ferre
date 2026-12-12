import { useState } from 'react'

const ERRORES_A_MOSTRAR = 20 // con muchos errores, solo los primeros

// Panel genérico para subir un archivo en dos pasos: Revisar (no guarda nada)
// e Importar (guarda). Lo usan la importación de productos y las equivalencias
// SAYGE; cada uno le pasa sus textos y cómo mostrar su resumen:
//   enviar(archivo, confirmar) -> promesa con el resumen de la API
//   resumenRevision(r) / resumenFinal(r) -> qué mostrar después de cada paso
//   hayQueImportar(r) -> false si no hay nada que guardar (desactiva Importar)
//   children -> algo extra arriba (ej. el botón "Descargar plantilla")
function PanelArchivo({
  titulo,
  descripcion,
  enviar,
  resumenRevision,
  resumenFinal,
  hayQueImportar,
  children,
}) {
  const [archivo, setArchivo] = useState(null)
  const [revision, setRevision] = useState(null) // resumen de "Revisar"
  const [importado, setImportado] = useState(null) // resumen de "Importar"
  // null = sin trabajo; 'revisando' | 'importando' mientras espera a la API.
  const [trabajando, setTrabajando] = useState(null)
  const [error, setError] = useState(null)

  function elegirArchivo(evento) {
    // Otro archivo: lo revisado ya no vale, hay que revisar de nuevo.
    setArchivo(evento.target.files[0] ?? null)
    setRevision(null)
    setImportado(null)
    setError(null)
  }

  async function revisar() {
    setTrabajando('revisando')
    setError(null)
    setImportado(null)
    try {
      setRevision(await enviar(archivo, false))
    } catch (e) {
      setError(e.message)
    } finally {
      setTrabajando(null)
    }
  }

  async function importar() {
    setTrabajando('importando')
    setError(null)
    try {
      // Se manda el MISMO archivo que se revisó.
      setImportado(await enviar(archivo, true))
      setRevision(null)
    } catch (e) {
      setError(e.message)
    } finally {
      setTrabajando(null)
    }
  }

  const errores = revision?.errores ?? []

  return (
    <section className="mt-6 rounded-xl bg-white p-5 shadow-sm">
      <h2 className="text-lg font-semibold">{titulo}</h2>
      <p className="mt-1 text-sm text-slate-600">{descripcion}</p>
      {children}

      <div className="mt-3 flex flex-wrap items-center gap-3">
        <input
          type="file"
          accept=".xlsx,.csv"
          onChange={elegirArchivo}
          disabled={trabajando !== null}
          className="text-sm file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-2 file:font-medium"
        />
        <button
          type="button"
          onClick={revisar}
          disabled={!archivo || trabajando !== null}
          className="rounded-lg bg-primario px-4 py-2 font-semibold text-white disabled:opacity-60"
        >
          {trabajando === 'revisando' ? 'Revisando…' : 'Revisar'}
        </button>
      </div>
      {trabajando && (
        <p className="mt-2 text-sm text-slate-600">
          Si la API estaba dormida, puede tardar hasta un minuto.
        </p>
      )}

      {revision && (
        <div className="mt-4 rounded-lg border border-slate-200 p-4">
          {resumenRevision(revision)}
          {errores.length > 0 && (
            <div className="mt-3">
              <p className="text-sm font-medium text-red-700">
                {errores.length} filas con error (no se guardan):
              </p>
              <ul className="mt-1 list-disc pl-5 text-sm text-slate-700">
                {errores.slice(0, ERRORES_A_MOSTRAR).map((e) => (
                  <li key={`${e.fila}-${e.motivo}`}>
                    Fila {e.fila}: {e.motivo}
                  </li>
                ))}
              </ul>
              {errores.length > ERRORES_A_MOSTRAR && (
                <p className="mt-1 text-sm text-slate-600">
                  y {errores.length - ERRORES_A_MOSTRAR} más.
                </p>
              )}
            </div>
          )}
          <div className="mt-4 flex gap-3">
            <button
              type="button"
              onClick={importar}
              disabled={trabajando !== null || !hayQueImportar(revision)}
              className="rounded-lg bg-primario px-4 py-2 font-semibold text-white disabled:opacity-60"
            >
              {trabajando === 'importando' ? 'Importando…' : 'Importar'}
            </button>
            <button
              type="button"
              onClick={() => setRevision(null)}
              disabled={trabajando !== null}
              className="rounded-lg border border-slate-300 px-4 py-2 font-medium"
            >
              Cancelar
            </button>
          </div>
        </div>
      )}

      {importado && (
        <div className="mt-4 rounded-lg bg-green-50 p-4 text-green-900">
          {resumenFinal(importado)}
        </div>
      )}

      {error && (
        <p role="alert" className="mt-3 text-red-700">
          {error}
        </p>
      )}
    </section>
  )
}

export default PanelArchivo
