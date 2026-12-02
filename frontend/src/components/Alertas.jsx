// Muestra las alertas (toasts) apiladas arriba a la derecha.
// tipo: "exito" | "error" | "info"
export default function Alertas({ alertas, onCerrar }) {
  return (
    <div className="alertas" aria-live="polite">
      {alertas.map((a) => (
        <div key={a.id} className={`alerta alerta-${a.tipo}`} role="alert">
          <span>{a.texto}</span>
          <button className="alerta-cerrar" onClick={() => onCerrar(a.id)} aria-label="Cerrar alerta">
            ×
          </button>
        </div>
      ))}
    </div>
  );
}
