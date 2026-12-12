import { useEffect, useState } from 'react'
import { obtenerVitrina } from '../api.js'

// Página para la TV de la tienda: pasa los productos de la vitrina en bucle.
// No pide login (la TV no puede iniciar sesión) y solo muestra lo mismo que el
// catálogo: foto, nombre y código. Nunca precio ni stock.

const SEGUNDOS_POR_PRODUCTO = 8
const CON_LISTA_RECARGAR_CADA = 5 * 60 * 1000 // 5 minutos, en milisegundos
const SIN_LISTA_REINTENTAR_CADA = 30 * 1000 // 30 segundos

// localStorage: una pequeña memoria del navegador que no se borra al recargar
// ni al apagar la TV. Ahí se guarda la última lista que respondió la API, para
// seguir pasando productos aunque se abra la página sin conexión.
// Solo guarda lo que ya es público: nombre, código y dirección de la foto.
const CLAVE_GUARDADA = 'vitrina'

// Devuelve la lista guardada, o null si no hay (o si está dañada).
function leerGuardada() {
  try {
    const texto = localStorage.getItem(CLAVE_GUARDADA)
    return texto ? JSON.parse(texto) : null
  } catch {
    return null
  }
}

function Vitrina() {
  // null = todavía no sabemos qué productos hay (ni guardados ni de la API).
  // useState(leerGuardada) llama a la función una sola vez, al abrir.
  const [productos, setProductos] = useState(leerGuardada)
  const [sinConexion, setSinConexion] = useState(false)
  const [indice, setIndice] = useState(0)
  const [pantallaCompleta, setPantallaCompleta] = useState(false)

  // 1) Leer la lista al abrir y cada cierto tiempo, para que lo que se guarde
  //    en /admin llegue solo a la TV. Si la API no responde (Render
  //    despertando, corte de internet), se sigue con la última lista y se
  //    reintenta: cada 30 s si no hay ninguna, cada 5 min si ya hay una.
  useEffect(() => {
    let reloj
    let activo = true // pasa a false al cerrar la página: ya no se actualiza nada

    function cargar() {
      obtenerVitrina()
        .then((lista) => {
          if (!activo) return
          setProductos(lista)
          setSinConexion(false)
          try {
            localStorage.setItem(CLAVE_GUARDADA, JSON.stringify(lista))
          } catch {
            // Sin espacio o bloqueado: no importa, solo no queda guardada.
          }
          reloj = setTimeout(cargar, CON_LISTA_RECARGAR_CADA)
        })
        .catch(() => {
          if (!activo) return
          setSinConexion(true)
          const espera = leerGuardada() ? CON_LISTA_RECARGAR_CADA : SIN_LISTA_REINTENTAR_CADA
          reloj = setTimeout(cargar, espera)
        })
    }

    cargar()
    // La función que devuelve useEffect se llama al cerrar la página:
    // detiene el reloj para que no siga corriendo.
    return () => {
      activo = false
      clearTimeout(reloj)
    }
  }, [])

  // 2) Pasar al siguiente producto cada 8 segundos.
  //    Depende de cuántos productos hay: si cambia, el reloj se reinicia.
  const total = productos?.length ?? 0
  useEffect(() => {
    if (total < 2) return
    const reloj = setInterval(
      () => setIndice((i) => (i + 1) % total), // % total: después del último, el primero
      SEGUNDOS_POR_PRODUCTO * 1000,
    )
    return () => clearInterval(reloj)
  }, [total])

  // Si la lista se achicó en una recarga, el índice podría quedar fuera:
  // el % lo devuelve al rango.
  const actual = total > 0 ? indice % total : 0
  const producto = total > 0 ? productos[actual] : null

  // 3) Precargar la foto del siguiente, para que no aparezca a medias.
  const siguiente = total > 1 ? productos[(actual + 1) % total] : null
  useEffect(() => {
    if (siguiente?.imagen_url) new Image().src = siguiente.imagen_url
  }, [siguiente])

  // 4) Saber si estamos en pantalla completa (también si se sale con Esc).
  useEffect(() => {
    const alCambiar = () => setPantallaCompleta(Boolean(document.fullscreenElement))
    document.addEventListener('fullscreenchange', alCambiar)
    return () => document.removeEventListener('fullscreenchange', alCambiar)
  }, [])

  // El navegador solo deja entrar a pantalla completa después de un clic.
  function entrarPantallaCompleta() {
    document.documentElement.requestFullscreen?.().catch(() => {})
  }

  return (
    // cursor-none: oculta el cursor del mouse sobre la pantalla.
    <div className="flex h-screen cursor-none flex-col overflow-hidden bg-slate-900 text-white">
      {!pantallaCompleta && (
        <button
          type="button"
          onClick={entrarPantallaCompleta}
          className="absolute top-4 right-4 z-10 cursor-pointer rounded-lg bg-slate-800/90 px-4 py-2 text-sm shadow-lg ring-1 ring-white/20 hover:bg-slate-700"
        >
          Pantalla completa
        </button>
      )}

      {productos === null ? (
        // Sin lista guardada: o está cargando, o no hay conexión.
        <p className="m-auto px-8 text-center text-2xl text-slate-400">
          {sinConexion ? 'Sin conexión con el catálogo. Reintentando…' : 'Cargando…'}
        </p>
      ) : !producto ? (
        <p className="m-auto px-8 text-center text-2xl text-slate-400">
          No hay productos en la vitrina. Elígelos en /admin.
        </p>
      ) : (
        // key={producto.id}: React crea el bloque de nuevo en cada cambio,
        // y así se repite la animación de fundido.
        <div key={producto.id} className="flex min-h-0 flex-1 animate-aparecer flex-col p-[3vh]">
          {/* La foto: ocupa todo el espacio que sobra (flex-1). Va sobre un
              fondo blanco porque casi todas las fotos de producto lo tienen. */}
          <div className="flex min-h-0 flex-1 items-center justify-center rounded-2xl bg-white p-[2vh]">
            {producto.imagen_url ? (
              <img
                src={producto.imagen_url}
                alt={producto.nombre}
                className="h-full w-full object-contain"
              />
            ) : (
              <span className="text-[5vh] text-slate-400">{producto.grupo}</span>
            )}
          </div>

          {/* Primero el nombre, grande; debajo el código, más chico y suave.
              vh = % del alto de la pantalla: se ve igual en cualquier TV. */}
          <div className="flex items-end justify-between gap-8 pt-[3vh]">
            <div className="min-w-0">
              <p className="text-[6vh] leading-tight font-semibold">{producto.nombre}</p>
              <p className="mt-[1vh] font-mono text-[3.2vh] text-slate-400">
                Código {producto.codigo}
              </p>
            </div>
            {total > 1 && (
              <div className="flex shrink-0 flex-wrap justify-end gap-[0.8vh] pb-[1vh]">
                {productos.map((p, i) => (
                  <span
                    key={p.id}
                    className={`h-[1.2vh] w-[1.2vh] rounded-full ${i === actual ? 'bg-white' : 'bg-white/25'}`}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default Vitrina
