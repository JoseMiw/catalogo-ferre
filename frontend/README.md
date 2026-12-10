# CatalogoFerre · Frontend

React + Tailwind (con Vite). Mobile-first: pensado para el celular o la tablet
del vendedor en el mostrador.

## Arrancar en local

Necesita Node.js 24.

```
cd frontend
npm install      # la primera vez: descarga las librerías a node_modules/
npm run dev      # abre http://localhost:5173 y recarga al guardar
```

Otros comandos:

- `npm run build`: genera la versión final en `dist/` (la que se sube a Vercel).
- `npm run lint`: revisa el código con oxlint.
