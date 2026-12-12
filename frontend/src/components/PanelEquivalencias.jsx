import { useState } from 'react'
import { cargarEquivalencias, descargarPlantillaSayge } from '../api.js'
import PanelArchivo from './PanelArchivo.jsx'

// Botón "Descargar plantilla": un Excel con todos los productos para ir
// llenando su código SAYGE.
function BotonPlantilla({ token }) {
  const [descargando, setDescargando] = useState(false)
  const [error, setError] = useState(null)

  async function descargar() {
    setDescargando(true)
    setError(null)
    try {
      await descargarPlantillaSayge(token)
    } catch (e) {
      setError(e.message)
    } finally {
      setDescargando(false)
    }
  }

  return (
    <div className="mt-3">
      <button
        type="button"
        onClick={descargar}
        disabled={descargando}
        className="rounded-lg border border-primario px-4 py-2 font-semibold text-primario disabled:opacity-60"
      >
        {descargando ? 'Descargando…' : 'Descargar plantilla'}
      </button>
      {error && (
        <p role="alert" className="mt-2 text-sm text-red-700">
          {error}
        </p>
      )}
    </div>
  )
}

// Equivalencias SAYGE: se cargan de a pocos, con la plantilla.
function PanelEquivalencias({ token }) {
  return (
    <PanelArchivo
      titulo="Equivalencias SAYGE"
      descripcion="Descarga la plantilla, escribe el código SAYGE de los productos que vayas encontrando y súbela. Las filas que dejes vacías se ignoran: puedes subirla de a pocos."
      enviar={(archivo, confirmar) => cargarEquivalencias(archivo, token, confirmar)}
      hayQueImportar={(r) => r.nuevas + r.cambian > 0}
      resumenRevision={(r) => (
        <>
          <p className="font-medium">
            {r.nuevas} nuevas · {r.cambian} cambian · {r.sin_cambio} sin cambio
          </p>
          <p className="mt-1 text-sm text-slate-600">
            {r.sin_codigo} filas sin código SAYGE (se ignoran).
          </p>
        </>
      )}
      resumenFinal={(r) => (
        <p className="font-medium">
          ✔ Guardado: {r.nuevas} nuevas, {r.cambian} cambiadas. Esos productos ya
          muestran su código SAYGE.
        </p>
      )}
    >
      <BotonPlantilla token={token} />
    </PanelArchivo>
  )
}

export default PanelEquivalencias
