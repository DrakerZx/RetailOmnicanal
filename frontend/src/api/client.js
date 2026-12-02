// ---------------------------------------------------------------------------
// Cliente HTTP de la API (fetch). Centraliza:
//   - la URL base (variable VITE_API_URL, definida al compilar el frontend)
//   - el envío del token JWT en la cabecera "Authorization: Bearer <token>"
//   - la renovación automática del token de acceso cuando expira (401)
//   - la conversión de errores de la API en mensajes legibles para el usuario
// ---------------------------------------------------------------------------

export const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

const CLAVE_SESION = "retail.sesion";

// ---- Almacenamiento de la sesión (tokens JWT) ----
// Se usa sessionStorage: los tokens se borran al cerrar la pestaña.
export function leerSesion() {
  try {
    return JSON.parse(sessionStorage.getItem(CLAVE_SESION));
  } catch {
    return null;
  }
}

export function guardarSesion(sesion) {
  try {
    sessionStorage.setItem(CLAVE_SESION, JSON.stringify(sesion));
  } catch {
    /* si el navegador bloquea el almacenamiento, la sesión dura solo en memoria */
  }
}

export function borrarSesion() {
  try {
    sessionStorage.removeItem(CLAVE_SESION);
  } catch {
    /* sin acción */
  }
}

// ---- Errores ----

// Error propio que conserva el código HTTP y el cuerpo JSON de la respuesta.
export class ApiError extends Error {
  constructor(status, datos, mensaje) {
    super(mensaje);
    this.status = status;
    this.datos = datos;
  }
}

// Transforma la respuesta de error de DRF ({detail} o {campo: [mensajes]}) en texto.
function construirMensaje(status, datos) {
  if (datos && typeof datos === "object") {
    if (typeof datos.detail === "string") return datos.detail;
    const partes = Object.entries(datos).map(([campo, msgs]) => {
      const texto = Array.isArray(msgs) ? msgs.join(" ") : String(msgs);
      return `${campo}: ${texto}`;
    });
    if (partes.length) return partes.join(" | ");
  }
  return `Error ${status} al comunicarse con el servidor.`;
}

// Devuelve un objeto {campo: mensaje} para pintar errores bajo cada input del formulario.
export function erroresPorCampo(error) {
  if (!(error instanceof ApiError) || !error.datos || typeof error.datos !== "object") return {};
  const resultado = {};
  for (const [campo, msgs] of Object.entries(error.datos)) {
    if (campo === "detail") continue;
    resultado[campo] = Array.isArray(msgs) ? msgs.join(" ") : String(msgs);
  }
  return resultado;
}

// ---- Gancho para avisar a la aplicación que la sesión expiró ----
let alExpirarSesion = () => {};
export function registrarAlExpirarSesion(callback) {
  alExpirarSesion = callback;
}

// ---- Petición genérica ----
async function enviar(ruta, { metodo = "GET", cuerpo, token } = {}) {
  const cabeceras = { Accept: "application/json" };
  if (cuerpo !== undefined) cabeceras["Content-Type"] = "application/json";
  if (token) cabeceras.Authorization = `Bearer ${token}`;

  let respuesta;
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, {
      method: metodo,
      headers: cabeceras,
      body: cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined,
    });
  } catch {
    // fetch solo falla por problemas de red / CORS / servidor caído.
    throw new ApiError(0, null, "No se pudo conectar con el servidor. Reintenta en unos segundos.");
  }

  // 204 No Content (DELETE exitoso) no trae cuerpo.
  let datos = null;
  if (respuesta.status !== 204) {
    try {
      datos = await respuesta.json();
    } catch {
      datos = null;
    }
  }

  if (!respuesta.ok) {
    throw new ApiError(respuesta.status, datos, construirMensaje(respuesta.status, datos));
  }
  return datos;
}

// Pide un nuevo token de acceso usando el refresh token. Devuelve true si lo logró.
async function renovarAcceso() {
  const sesion = leerSesion();
  if (!sesion?.refresh) return false;
  try {
    const datos = await enviar("/api/auth/token/refresh/", {
      metodo: "POST",
      cuerpo: { refresh: sesion.refresh },
    });
    guardarSesion({ ...sesion, access: datos.access, refresh: datos.refresh || sesion.refresh });
    return true;
  } catch {
    return false;
  }
}

// Petición autenticada: agrega el JWT y, si recibe 401, intenta renovarlo una vez.
export async function peticion(ruta, opciones = {}) {
  const sesion = leerSesion();
  try {
    return await enviar(ruta, { ...opciones, token: sesion?.access });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401 && sesion?.refresh) {
      if (await renovarAcceso()) {
        return enviar(ruta, { ...opciones, token: leerSesion()?.access });
      }
      borrarSesion();
      alExpirarSesion();
    }
    throw error;
  }
}

// ---- Funciones de la API (una por endpoint) ----

// Login: intercambia usuario y contraseña por los tokens JWT y carga el perfil.
export async function iniciarSesion(username, password) {
  const tokens = await enviar("/api/auth/token/", {
    metodo: "POST",
    cuerpo: { username, password },
  });
  const perfil = await enviar("/api/auth/perfil/", { token: tokens.access });
  const sesion = { access: tokens.access, refresh: tokens.refresh, perfil };
  guardarSesion(sesion);
  return sesion;
}

export const api = {
  // Productos (CRUD)
  listarProductos: () => peticion("/api/productos/"),
  crearProducto: (datos) => peticion("/api/productos/", { metodo: "POST", cuerpo: datos }),
  reemplazarProducto: (id, datos) => peticion(`/api/productos/${id}/`, { metodo: "PUT", cuerpo: datos }),
  actualizarProducto: (id, parcial) => peticion(`/api/productos/${id}/`, { metodo: "PATCH", cuerpo: parcial }),
  eliminarProducto: (id) => peticion(`/api/productos/${id}/`, { metodo: "DELETE" }),

  // Reservas
  listarReservas: () => peticion("/api/reservas/"),
  crearReserva: (producto, cantidad) =>
    peticion("/api/reservas/", { metodo: "POST", cuerpo: { producto, cantidad } }),
  cambiarCantidadReserva: (id, cantidad) =>
    peticion(`/api/reservas/${id}/`, { metodo: "PATCH", cuerpo: { cantidad } }),
  cancelarReserva: (id) => peticion(`/api/reservas/${id}/`, { metodo: "DELETE" }),

  // Auditoría (solo Administrador)
  listarAuditoria: () => peticion("/api/auditoria/"),
};
