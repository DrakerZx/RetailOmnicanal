import { useState } from "react";
import { ApiError, api, erroresPorCampo } from "../api/client.js";
import Modal from "./Modal.jsx";

// Valores iniciales del formulario (todo como texto, así lo manejan los <input>).
function valoresIniciales(producto) {
  return {
    sku: producto?.sku ?? "",
    nombre: producto?.nombre ?? "",
    descripcion: producto?.descripcion ?? "",
    precio: producto?.precio ?? "",
    stock: producto?.stock ?? 0,
    sucursal: producto?.sucursal ?? "",
    activo: producto?.activo ?? true,
  };
}

// Validaciones del lado del cliente (el servidor las vuelve a validar siempre).
function validar(v) {
  const e = {};
  if (!v.sku.trim()) e.sku = "El SKU es obligatorio.";
  else if (v.sku.trim().length > 20) e.sku = "El SKU admite hasta 20 caracteres.";
  if (v.nombre.trim().length < 2) e.nombre = "El nombre debe tener al menos 2 caracteres.";
  if (!(Number(v.precio) > 0)) e.precio = "El precio debe ser mayor que 0.";
  if (!Number.isInteger(Number(v.stock)) || Number(v.stock) < 0) e.stock = "El stock debe ser un entero mayor o igual a 0.";
  if (!v.sucursal.trim()) e.sucursal = "La sucursal es obligatoria.";
  return e;
}

// Formulario de creación (producto = null) y edición (producto = objeto) en una ventana modal.
export default function ProductoForm({ producto, onGuardado, onCancelar }) {
  const esEdicion = Boolean(producto);
  const [valores, setValores] = useState(() => valoresIniciales(producto));
  const [errores, setErrores] = useState({});
  const [errorGeneral, setErrorGeneral] = useState("");
  const [enviando, setEnviando] = useState(false);

  // Actualiza un campo y limpia su error.
  const cambiar = (campo, valor) => {
    setValores((v) => ({ ...v, [campo]: valor }));
    setErrores((e) => ({ ...e, [campo]: undefined }));
  };

  const enviar = async (evento) => {
    evento.preventDefault();
    const erroresLocales = validar(valores);
    setErrores(erroresLocales);
    if (Object.keys(erroresLocales).length) return;

    const datos = {
      sku: valores.sku.trim(),
      nombre: valores.nombre.trim(),
      descripcion: valores.descripcion.trim(),
      precio: String(valores.precio),
      stock: Number(valores.stock),
      sucursal: valores.sucursal.trim(),
      activo: valores.activo,
    };

    setEnviando(true);
    setErrorGeneral("");
    try {
      // POST para crear; PUT para reemplazar todos los campos al editar.
      const guardado = esEdicion
        ? await api.reemplazarProducto(producto.id, datos)
        : await api.crearProducto(datos);
      onGuardado(guardado, esEdicion);
    } catch (err) {
      // Errores de validación del servidor (400) se muestran bajo cada campo.
      const delServidor = erroresPorCampo(err);
      setErrores(delServidor);
      if (!(err instanceof ApiError) || Object.keys(delServidor).length === 0) {
        setErrorGeneral(err.message);
      }
      setEnviando(false);
    }
  };

  const campo = (nombre, etiqueta, props = {}) => (
    <label className="campo">
      <span>{etiqueta}</span>
      <input
        value={valores[nombre]}
        onChange={(e) => cambiar(nombre, e.target.value)}
        disabled={enviando}
        aria-invalid={Boolean(errores[nombre])}
        {...props}
      />
      {errores[nombre] && <small className="campo-error">{errores[nombre]}</small>}
    </label>
  );

  return (
    <Modal titulo={esEdicion ? `Editar producto ${producto.sku}` : "Nuevo producto"} onCerrar={onCancelar}>
      <form onSubmit={enviar} noValidate>
        <div className="rejilla-2">
          {campo("sku", "SKU", { maxLength: 20 })}
          {campo("nombre", "Nombre", { maxLength: 100 })}
        </div>
        <label className="campo">
          <span>Descripción</span>
          <textarea
            rows={2}
            value={valores.descripcion}
            onChange={(e) => cambiar("descripcion", e.target.value)}
            disabled={enviando}
          />
        </label>
        <div className="rejilla-3">
          {campo("precio", "Precio (CLP)", { type: "number", min: "0", step: "0.01" })}
          {campo("stock", "Stock", { type: "number", min: "0", step: "1" })}
          {campo("sucursal", "Sucursal", { maxLength: 100 })}
        </div>
        <label className="campo-check">
          <input
            type="checkbox"
            checked={valores.activo}
            onChange={(e) => cambiar("activo", e.target.checked)}
            disabled={enviando}
          />
          <span>Producto activo (disponible para reservar)</span>
        </label>

        {errorGeneral && <div className="mensaje-error">{errorGeneral}</div>}

        <div className="modal-acciones">
          <button type="button" className="btn btn-secundario" onClick={onCancelar} disabled={enviando}>
            Cancelar
          </button>
          <button type="submit" className="btn btn-primario" disabled={enviando}>
            {enviando ? "Guardando..." : esEdicion ? "Guardar cambios" : "Crear producto"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
