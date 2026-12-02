# Retail Omnicanal — Frontend (React + Vite)

```bash
cd frontend
cp .env.example .env        # Windows: copy .env.example .env   (ajusta VITE_API_URL)
npm install
npm run dev                 # http://localhost:5173
npm run build               # genera dist/ para publicar
```

Requiere Node 20.19 o superior. `VITE_API_URL` se incrusta **al compilar**: si cambia, hay que volver a hacer el build.

Estructura: `src/api/client.js` (fetch + JWT + renovación de token), `src/App.jsx` (sesión y vistas),
`src/components/` (Login, Navbar, ProductosView, ProductoForm, ReservasView, AuditoriaView, modales, alertas, spinner).
