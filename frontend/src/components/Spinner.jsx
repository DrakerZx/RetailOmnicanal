// Indicador de carga (spinner animado con CSS) con un texto opcional.
export default function Spinner({ texto = "Cargando..." }) {
  return (
    <div className="spinner-caja" role="status" aria-live="polite">
      <span className="spinner" />
      <span>{texto}</span>
    </div>
  );
}
