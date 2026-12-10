import { useRef, useState } from 'react'

// Web Speech API: viene en el navegador. Chrome la llama webkitSpeechRecognition.
// Si no existe (Firefox) o la bloquea el navegador, el botón no se usa.
const Reconocimiento = window.SpeechRecognition ?? window.webkitSpeechRecognition

// Mensajes para los errores más comunes (event.error de la API).
const MENSAJES_ERROR = {
  'not-allowed': 'Permite el uso del micrófono para dictar.',
  'service-not-allowed': 'Este navegador no permite dictar. Prueba con Chrome.',
  'audio-capture': 'No se encontró un micrófono.',
  'no-speech': 'No escuché nada. Toca el micrófono y habla de nuevo.',
  network: 'No se pudo convertir la voz a texto (sin internet o navegador no compatible, como Brave).',
}

// Botón de micrófono: escucha una frase y se la pasa a onTexto.
function BotonVoz({ onTexto, onError, desactivado }) {
  const [escuchando, setEscuchando] = useState(false)
  const reconocedor = useRef(null) // el reconocimiento en curso, para poder detenerlo

  // Los hooks (useState, useRef) van siempre antes de cualquier "return".
  if (!Reconocimiento) return null

  function alternar() {
    if (escuchando) {
      reconocedor.current?.stop() // el vendedor tocó otra vez: dejar de escuchar
      return
    }
    const r = new Reconocimiento()
    r.lang = 'es-PE' // español de Perú
    r.interimResults = false // solo el resultado final, no los parciales
    r.maxAlternatives = 1

    // Los "on..." son funciones que la API llama cuando pasa algo.
    r.onresult = (evento) => {
      const texto = evento.results[0][0].transcript
      onTexto(texto.replace(/[.。]+$/, '')) // a veces agrega un punto final
    }
    r.onerror = (evento) => {
      // "aborted" = lo detuvimos nosotros: no es un error para el vendedor.
      if (evento.error !== 'aborted') {
        onError(MENSAJES_ERROR[evento.error] ?? 'No se pudo usar el micrófono.')
      }
    }
    r.onend = () => setEscuchando(false) // termina sola al callarse el vendedor

    reconocedor.current = r
    r.start()
    setEscuchando(true)
  }

  return (
    <button
      type="button"
      onClick={alternar}
      disabled={desactivado}
      aria-label={escuchando ? 'Dejar de escuchar' : 'Buscar por voz'}
      aria-pressed={escuchando}
      className={`flex items-center gap-2 rounded-xl px-3 py-3 text-lg font-semibold shadow-sm disabled:opacity-60 ${
        escuchando
          ? 'animate-pulse bg-red-600 text-white'
          : 'border border-slate-300 bg-white text-primario hover:bg-primario-claro'
      }`}
    >
      {/* Ícono de micrófono dibujado con SVG (se ve igual en todo dispositivo). */}
      <svg viewBox="0 0 24 24" aria-hidden="true" className="h-6 w-6 fill-current">
        <path d="M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2Z" />
      </svg>
      {escuchando && <span className="hidden sm:inline">Escuchando…</span>}
    </button>
  )
}

export default BotonVoz
