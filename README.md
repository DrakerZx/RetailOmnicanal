# Retail Omnicanal — Evaluación Sumativa Back End (TI3041)

Arquitectura desacoplada full-stack:

```
React (Vite) ──fetch + JWT──▶ Django REST (Gunicorn, Docker) ──▶ PostgreSQL
 Render Static Site              Render Web Service              Render Postgres
```

| Carpeta / archivo | Contenido |
|---|---|
| `backend/` | API Django REST, Dockerfile, fixtures, pruebas |
| `frontend/` | SPA React (componentes, hooks, CRUD) |
| `BITACORA_IA.md` | Bitácora obligatoria de uso de IA |
| `docs/GUIA_DESPLIEGUE.md` | Paso a paso para publicar en Render |
| `docs/GUION_DEFENSA.md` | Guion cronometrado, mapa de la pauta y preguntas probables |
| `scripts/verificar_api.py` | Verificación automática de la API desplegada (evidencia) |
| `render.yaml` | Blueprint opcional de Render |

Inicio rápido: ver `backend/README_API.md` y `frontend/README.md`.
