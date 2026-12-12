// Cliente de Supabase: solo se usa para el login del administrador.
// La clave "publishable" está hecha para ir en el navegador: no da acceso a las
// tablas (tienen RLS sin políticas). Los datos siempre se piden a nuestra API.
import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const clave = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY

// Si faltan las variables, el catálogo sigue funcionando; solo /admin avisa.
export const supabase = url && clave ? createClient(url, clave) : null
