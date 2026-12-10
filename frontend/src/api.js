// Toda la comunicación con la API está en este archivo.

// import.meta.env trae las variables VITE_ del archivo .env.local.
const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

// Devuelve { consulta, resultados: [{ id, codigo, nombre, imagen_url, grupo, marca }] }.
export async function buscarProductos(consulta) {
  // URLSearchParams arma "?q=tubo+de+3%2F4": codifica espacios, "/" y tildes.
  const parametros = new URLSearchParams({ q: consulta })
  const respuesta = await fetch(`${API_URL}/buscar?${parametros}`)
  if (!respuesta.ok) {
    throw new Error(`La API respondió ${respuesta.status}`)
  }
  return respuesta.json()
}
