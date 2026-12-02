import Modal from "./Modal.jsx";

// Ventana de confirmación para acciones destructivas (eliminar, cancelar).
export default function ConfirmModal({ titulo, mensaje, textoConfirmar, enviando, onConfirmar, onCancelar }) {
  return (
    <Modal titulo={titulo} onCerrar={onCancelar}>
      <p>{mensaje}</p>
      <div className="modal-acciones">
        <button className="btn btn-secundario" onClick={onCancelar} disabled={enviando}>
          Volver
        </button>
        <button className="btn btn-peligro" onClick={onConfirmar} disabled={enviando}>
          {enviando ? "Procesando..." : textoConfirmar}
        </button>
      </div>
    </Modal>
  );
}
