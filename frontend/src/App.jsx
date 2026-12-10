// Página principal del vendedor. Mobile-first: las clases sin prefijo son para
// celular; las que empiezan con "sm:" o "md:" se aplican en pantallas más anchas.
function App() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="bg-primario px-4 py-3 text-white shadow">
        <h1 className="text-xl font-bold">CatalogoFerre</h1>
      </header>

      <main className="mx-auto max-w-5xl p-4">
        {/* Todavía no busca: en el paso 7.2 se conecta a la API. */}
        <form role="search" onSubmit={(evento) => evento.preventDefault()}>
          <label htmlFor="consulta" className="sr-only">
            ¿Qué pide el cliente?
          </label>
          <input
            id="consulta"
            type="search"
            placeholder="¿Qué pide el cliente? Ej: tubo de 3/4"
            autoComplete="off"
            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-lg shadow-sm focus:border-primario focus:ring-2 focus:ring-primario-claro focus:outline-none"
          />
        </form>
      </main>
    </div>
  )
}

export default App
