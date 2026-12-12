// Toda la comunicación con la API está en este archivo.

// import.meta.env trae las variables VITE_ del archivo .env.local.
const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

// Hace un GET a la API y devuelve el JSON. Lanza un error si algo falla.
async function pedir(ruta, parametros = {}) {
  // Los filtros vacíos ('' = "todos") no se mandan.
  const limpios = Object.entries(parametros).filter(([, valor]) => valor !== '')
  // URLSearchParams arma "?q=tubo+de+3%2F4": codifica espacios, "/" y tildes.
  const consulta = new URLSearchParams(limpios)
  const respuesta = await fetch(`${API_URL}${ruta}?${consulta}`)
  if (!respuesta.ok) {
    throw new Error(`La API respondió ${respuesta.status}`)
  }
  return respuesta.json()
}

// { consulta, resultados: [{ id, codigo, nombre, imagen_url, grupo, marca }] }
export function buscarProductos(consulta, { grupoId = '', marcaId = '' } = {}) {
  return pedir('/buscar', { q: consulta, grupo_id: grupoId, marca_id: marcaId })
}

// [{ id, nombre, imagen_url, cantidad }]
export function listarGrupos() {
  return pedir('/grupos')
}

// [{ id, nombre, cantidad }]: solo las marcas del grupo, si se indica.
export function listarMarcas(grupoId = '') {
  return pedir('/marcas', { grupo_id: grupoId })
}

// GET a una ruta protegida: manda el token del admin en el encabezado
// "Authorization: Bearer <token>". Si la API responde con error, el Error lleva
// el código (401, 403...) en .estado para que la página decida qué mostrar.
export async function pedirComoAdmin(ruta, token) {
  const respuesta = await fetch(`${API_URL}${ruta}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!respuesta.ok) {
    const error = new Error(`La API respondió ${respuesta.status}`)
    error.estado = respuesta.status
    throw error
  }
  return respuesta.json()
}

// Manda un archivo a una ruta protegida del admin, con FormData (el formato que
// usan los formularios para enviar archivos; el navegador arma solo el
// encabezado Content-Type, por eso no se escribe aquí).
// Si falla, el Error lleva el mensaje de la API ("La foto pesa más de 10 MB.",
// etc.) para mostrarlo tal cual.
async function enviarArchivoComoAdmin(ruta, archivo, token) {
  const formulario = new FormData()
  formulario.append('archivo', archivo) // "archivo": el nombre que espera la API
  let respuesta
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
      body: formulario,
    })
  } catch {
    throw new Error('No se pudo conectar con la API.')
  }
  if (!respuesta.ok) {
    // .catch: si la respuesta no trae JSON, seguir con un objeto vacío.
    const datos = await respuesta.json().catch(() => ({}))
    const detalle = typeof datos.detail === 'string' ? datos.detail : null
    throw new Error(detalle ?? `La API respondió ${respuesta.status}.`)
  }
  return respuesta.json()
}

// Sube la foto de un producto. Devuelve { imagen_url, imagen_miniatura_url }.
export function subirImagen(productoId, archivo, token) {
  return enviarArchivoComoAdmin(`/admin/productos/${productoId}/imagen`, archivo, token)
}

// Importa el export de Taqini. Con confirmar=false solo revisa (no guarda).
// Devuelve { confirmado, leidas, nuevas, actualizadas, sin_embedding, errores }.
export function importarProductos(archivo, token, confirmar) {
  return enviarArchivoComoAdmin(`/admin/importar?confirmar=${confirmar}`, archivo, token)
}

// Carga códigos SAYGE. Con confirmar=false solo revisa.
// Devuelve { confirmado, nuevas, cambian, sin_cambio, sin_codigo, errores }.
export function cargarEquivalencias(archivo, token, confirmar) {
  return enviarArchivoComoAdmin(
    `/admin/equivalencias?confirmar=${confirmar}`,
    archivo,
    token,
  )
}

// Descarga la plantilla de equivalencias (un Excel con todos los productos).
// Un <a href> normal no sirve: la ruta pide el token en un encabezado. Por eso
// se pide con fetch, se recibe como "blob" (datos binarios) y se descarga
// creando un enlace temporal que se "clickea" solo.
export async function descargarPlantillaSayge(token) {
  const respuesta = await fetch(`${API_URL}/admin/equivalencias/plantilla`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!respuesta.ok) {
    throw new Error(`No se pudo descargar la plantilla (${respuesta.status}).`)
  }
  const datos = await respuesta.blob()
  const url = URL.createObjectURL(datos) // una dirección temporal para esos datos
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = 'plantilla_sayge.xlsx' // nombre del archivo descargado
  enlace.click()
  URL.revokeObjectURL(url) // liberar la memoria
}
