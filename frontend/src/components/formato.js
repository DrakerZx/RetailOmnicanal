// Utilidades de formato para mostrar precios y fechas en español de Chile.
const moneda = new Intl.NumberFormat("es-CL", { style: "currency", currency: "CLP", maximumFractionDigits: 0 });

export function formatearPrecio(valor) {
  return moneda.format(Number(valor));
}

export function formatearFecha(iso) {
  return new Date(iso).toLocaleString("es-CL", { dateStyle: "short", timeStyle: "short" });
}
