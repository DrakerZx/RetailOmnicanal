import { useState } from "react";
import { api } from "../api/client.js";
import Modal from "./Modal.jsx";

// Ventana para reservar unidades de un producto (POST /api/reservas/).
export default function ReservarModal({ producto, onReservado, onCancelar }) {
  const maximo = Math.min(10, producto.stock); // regla: máximo 10 por reserva y hasta el stock disponible
  const [cantidad, setCantidad] = useState(1);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState("");

  const reservar = async (evento) => {
    evento.preventDefault();
    const n = Number(cantidad);
    if (!Number.isInteger(n) || n < 1 || n > maximo) {
      setError(`La cantidad debe ser un entero entre 1 y ${maximo}.`);
      return;
    }
    setEnviando(true);
    setError("");
    try {
      await api.crearReserva(producto.id, n);
      onReservado(n);
    } catch (err) {
      setError(err.message);
      setEnviando(false);
    }
  };

  return (
    <Modal titulo={`Reservar: ${producto.nombre}`} onCerrar={onCancelar}>
      <form onSubmit={reservar} noValidate>
        <p className="texto-suave">
          Stock disponible: <strong>{producto.stock}</strong> unidades en {producto.sucursal}.
        </p>
        <label className="campo">
          <span>Cantidad (1 a {maximo})</span>
          <input
            type="number"
            min="1"
            max={maximo}
            value={cantidad}
            onChange={(e) => setCantidad(e.target.value)}
            disabled={enviando}
            autoFocus
          />
        </label>
        {error && <div className="mensaje-error">{error}</div>}
        <div className="modal-acciones">
          <button type="button" className="btn btn-secundario" onClick={onCancelar} disabled={enviando}>
            Cancelar
          </button>
          <button type="submit" className="btn btn-primario" disabled={enviando}>
            {enviando ? "Reservando..." : "Confirmar reserva"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
