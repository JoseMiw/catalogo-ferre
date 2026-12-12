import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { pedirComoAdmin } from '../api.js'
import PanelImagenes from '../components/PanelImagenes.jsx'
import PanelEquivalencias from '../components/PanelEquivalencias.jsx'
import PanelImportacion from '../components/PanelImportacion.jsx'
import PanelVitrina from '../components/PanelVitrina.jsx'
import { supabase } from '../supabase.js'

// Mensajes para cada respuesta de la API a /admin/yo.
function mensajeDeError(error) {
  if (error.estado === 403) return 'Esta cuenta no es administradora.'
  if (error.estado === 401) return 'La sesión venció. Vuelve a iniciar sesión.'
  return 'No se pudo conectar con la API. Intenta de nuevo en un momento.'
}

// Página /admin. Sin sesión: formulario de login. Con sesión: pregunta a la API
// quién es (/admin/yo) y, si es el admin, muestra el panel (por ahora vacío).
function Admin() {
  // undefined = todavía no sabemos si hay sesión; null = no hay.
  const [sesion, setSesion] = useState(undefined)
  // Lo que confirmó la API: { token, email }. Se guarda el token para saber a qué sesión corresponde.
  const [verificado, setVerificado] = useState(null)
  const [error, setError] = useState(null)

  const [correo, setCorreo] = useState('')
  const [clave, setClave] = useState('')
  const [entrando, setEntrando] = useState(false)

  // Al abrir la página: leer la sesión guardada y escuchar cambios
  // (login, logout y la renovación automática del token cada hora).
  useEffect(() => {
    if (!supabase) return
    supabase.auth.getSession().then(({ data }) => setSesion(data.session))
    const { data } = supabase.auth.onAuthStateChange((_evento, nueva) => setSesion(nueva))
    // Al salir de la página se deja de escuchar.
    return () => data.subscription.unsubscribe()
  }, [])

  // Cada vez que cambia el token, confirmar con la API que es el admin.
  const token = sesion?.access_token
  useEffect(() => {
    if (!token) return
    let vigente = true
    pedirComoAdmin('/admin/yo', token)
      .then((datos) => vigente && setVerificado({ token, email: datos.email }))
      .catch((e) => vigente && setError(mensajeDeError(e)))
    return () => {
      vigente = false
    }
  }, [token])

  // Solo vale si corresponde al token actual (al cerrar sesión deja de valer solo).
  const admin = token && verificado?.token === token ? verificado.email : null

  async function entrar(evento) {
    evento.preventDefault()
    setEntrando(true)
    setError(null)
    const { error: fallo } = await supabase.auth.signInWithPassword({
      email: correo.trim(),
      password: clave,
    })
    setEntrando(false)
    if (fallo) {
      // Mismo mensaje para correo o contraseña: no se dice cuál falló.
      setError('Correo o contraseña incorrectos.')
    } else {
      setClave('')
    }
  }

  async function salir() {
    await supabase.auth.signOut()
    setError(null)
  }

  let contenido
  if (!supabase) {
    contenido = (
      <p className="text-red-700">
        Falta configurar VITE_SUPABASE_URL y VITE_SUPABASE_PUBLISHABLE_KEY.
      </p>
    )
  } else if (sesion === undefined) {
    contenido = <p className="text-slate-600">Cargando…</p>
  } else if (!sesion) {
    contenido = (
      <form onSubmit={entrar} className="flex flex-col gap-3">
        <h2 className="text-lg font-semibold">Iniciar sesión</h2>
        <label className="flex flex-col gap-1">
          <span className="text-sm text-slate-700">Correo</span>
          <input
            type="email"
            required
            autoComplete="username"
            value={correo}
            onChange={(e) => setCorreo(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-lg focus:border-primario focus:outline-none focus:ring-4 focus:ring-primario-claro"
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-sm text-slate-700">Contraseña</span>
          <input
            type="password"
            required
            autoComplete="current-password"
            value={clave}
            onChange={(e) => setClave(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-lg focus:border-primario focus:outline-none focus:ring-4 focus:ring-primario-claro"
          />
        </label>
        <button
          type="submit"
          disabled={entrando}
          className="rounded-lg bg-primario px-4 py-3 font-semibold text-white disabled:opacity-60"
        >
          {entrando ? 'Entrando…' : 'Entrar'}
        </button>
      </form>
    )
  } else {
    contenido = (
      <div className="flex flex-wrap items-center justify-between gap-3">
        {admin ? (
          <p>
            Hola, <span className="font-semibold">{admin}</span>.
          </p>
        ) : (
          !error && <p className="text-slate-600">Verificando…</p>
        )}
        <button
          type="button"
          onClick={salir}
          className="rounded-lg border border-slate-300 px-4 py-2 font-medium"
        >
          Cerrar sesión
        </button>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="flex items-center justify-between bg-primario px-4 py-3 text-white shadow">
        <h1 className="text-xl font-bold">CatalogoFerre · Admin</h1>
        <Link to="/" className="text-sm underline">
          Ir al catálogo
        </Link>
      </header>
      {/* Con el panel abierto se usa todo el ancho; el login va en una caja angosta. */}
      <main className={`mx-auto p-4 ${admin ? 'max-w-5xl' : 'max-w-md'}`}>
        <div className="rounded-xl bg-white p-5 shadow-sm">
          {contenido}
          {error && (
            <p role="alert" className="mt-3 text-red-700">
              {error}
            </p>
          )}
        </div>
        {/* El panel solo aparece cuando la API confirmó que es el admin. */}
        {admin && (
          <>
            <PanelImportacion token={token} />
            <PanelEquivalencias token={token} />
            <PanelVitrina token={token} />
            <PanelImagenes token={token} />
          </>
        )}
      </main>
    </div>
  )
}

export default Admin
