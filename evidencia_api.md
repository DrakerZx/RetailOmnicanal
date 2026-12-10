# Evidencia de verificación de la API

- URL: https://retailomnicanal.onrender.com
- Fecha: 2026-12-02 08:59
- Motor de BD informado: **postgresql**
- Resultado: **30/30** correctas

| Comprobación | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|
| Salud del servicio (público) | `GET /api/salud/` | 200 | 200 | ✅ |
| La BD NO es SQLite (producción) | `GET /api/salud/` | True | True | ✅ |
| Sin token no se accede a la API | `GET /api/productos/` | 401 | 401 | ✅ |
| Login con clave incorrecta | `POST /api/auth/token/` | 401 | 401 | ✅ |
| Login administrador | `POST /api/auth/token/` | 200 | 200 | ✅ |
| Login cliente | `POST /api/auth/token/` | 200 | 200 | ✅ |
| Perfil del administrador | `GET /api/auth/perfil/` | 200 | 200 | ✅ |
| Listar productos | `GET /api/productos/` | 200 | 200 | ✅ |
| Crear producto válido | `POST /api/productos/` | 201 | 201 | ✅ |
| Crear producto con precio negativo | `POST /api/productos/` | 400 | 400 | ✅ |
| Crear producto con SKU repetido | `POST /api/productos/` | 400 | 400 | ✅ |
| Consultar producto por id | `GET /api/productos/11/` | 200 | 200 | ✅ |
| Consultar producto inexistente | `GET /api/productos/99999999/` | 404 | 404 | ✅ |
| Reemplazar producto | `PUT /api/productos/11/` | 200 | 200 | ✅ |
| Actualizar parcialmente (stock=8) | `PATCH /api/productos/11/` | 200 | 200 | ✅ |
| Cliente NO puede crear productos | `POST /api/productos/` | 403 | 403 | ✅ |
| Cliente NO puede eliminar productos | `DELETE /api/productos/11/` | 403 | 403 | ✅ |
| Cliente NO puede ver auditoría | `GET /api/auditoria/` | 403 | 403 | ✅ |
| Administrador ve auditoría | `GET /api/auditoria/` | 200 | 200 | ✅ |
| Cliente crea reserva de 3 unidades | `POST /api/reservas/` | 201 | 201 | ✅ |
| El stock se descontó (8 - 3 = 5) | `GET /api/productos/11/` | 5 | 5 | ✅ |
| Reserva con cantidad inválida (99) | `POST /api/reservas/` | 400 | 400 | ✅ |
| Reserva sin stock suficiente | `POST /api/reservas/` | 409 | 409 | ✅ |
| Reserva de producto inexistente | `POST /api/reservas/` | 400 | 400 | ✅ |
| No se elimina un producto con reservas | `DELETE /api/productos/11/` | 409 | 409 | ✅ |
| Administrador NO cancela reserva ajena | `DELETE /api/reservas/6/` | 403 | 403 | ✅ |
| Cliente cambia cantidad de su reserva | `PATCH /api/reservas/6/` | 200 | 200 | ✅ |
| Cliente cancela su reserva | `DELETE /api/reservas/6/` | 204 | 204 | ✅ |
| Eliminar producto (administrador) | `DELETE /api/productos/11/` | 204 | 204 | ✅ |
| El producto eliminado ya no existe | `GET /api/productos/11/` | 404 | 404 | ✅ |
