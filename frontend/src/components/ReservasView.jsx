import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import ConfirmModal from "./ConfirmModal.jsx";
import { formatearFecha } from "./formato.js";
import Spinner from "./Spinner.jsx";

// Vista de reservas. Cliente: solo las suyas. Administrador/Operador: todas (solo lectura las ajenas).
export default function ReservasView({ perfil, avisar }) {
  const [reservas, setReservas] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [edicion, setEdicion] = useState(null); // { id, cantidad } mientras se edita una fila
  const [guardando, setGuardando] = useState(false);
  const [aCancelar, setACancelar] = useState(null);
  const [cancelando, setCancelando] = useState(false);

  // GET /api/reservas/ : la API ya filtra según el rol del token.
  const cargar = useCallback(async () => {
    setCargando(true);
    setError("");
    try {
      setReservas(await api.listarReservas());
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  // PATCH /api/reservas/<id>/ : cambia la cantidad (la API ajusta el stock).
  const guardarCantidad = async () => {
    const n = Number(edicion.cantidad);
    if (!Number.isInteger(n) || n < 1 || n > 10) {
      avisar("error", "La cantidad debe ser un entero entre 1 y 10.");
      return;
    }
    setGuardando(true);
    try {
      await api.cambiarCantidadReserva(edicion.id, n);
      avisar("exito", "Reserva actualizada.");
      setEdicion(null);
      await cargar();
    } catch (err) {
      avisar("error", err.message);
    } finally {
      setGuardando(false);
    }
  };

  // DELETE /api/reservas/<id>/ : cancela y devuelve el stock.
  const cancelar = async () => {
    setCancelando(true);
    try {
      await api.cancelarReserva(aCancelar.id);
      avisar("exito", "Reserva cancelada; el stock fue devuelto.");
      setACancelar(null);
      await cargar();
    } catch (err) {
      avisar("error", err.message);
      setACancelar(null);
    } finally {
      setCancelando(false);
    }
  };

  return (
    <section>
      <div className="encabezado-vista">
        <div>
          <h1>{perfil.puede_gestionar ? "Reservas" : "Mis reservas"}</h1>
          <p className="texto-suave">
            {perfil.puede_gestionar
              ? "Reservas de todos los clientes. Solo el dueño puede modificar o cancelar la suya."
              : "Reservas realizadas con tu cuenta."}
          </p>
        </div>
        <button className="btn btn-secundario" onClick={cargar} disabled={cargando}>
          Actualizar
        </button>
      </div>

      {cargando && <Spinner texto="Cargando reservas..." />}
      {error && (
        <div className="mensaje-error">
          {error} <button className="enlace" onClick={cargar}>Reintentar</button>
        </div>
      )}

      {!cargando && !error && (
        <div className="tabla-caja">
          <table className="tabla">
            <thead>
              <tr>
                <th>N°</th>
                <th>Producto</th>
                <th>Cliente</th>
                <th className="num">Cantidad</th>
                <th>Fecha</th>
                <th className="acciones-col">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {reservas.map((r) => {
                const esMia = r.usuario === perfil.username;
                const editando = edicion?.id === r.id;
                return (
                  <tr key={r.id}>
                    <td>#{r.id}</td>
                    <td>
                      <strong>{r.producto_nombre}</strong>
                      <div className="texto-suave pequeno"><code>{r.producto_sku}</code></div>
                    </td>
                    <td>{r.usuario}</td>
                    <td className="num">
                      {editando ? (
                        <input
                          className="input-chico"
                          type="number"
                          min="1"
                          max="10"
                          value={edicion.cantidad}
                          onChange={(e) => setEdicion({ id: r.id, cantidad: e.target.value })}
                          disabled={guardando}
                          aria-label="Nueva cantidad"
                        />
                      ) : (
                        r.cantidad
                      )}
                    </td>
                    <td>{formatearFecha(r.fecha)}</td>
                    <td className="acciones-col">
                      {esMia ? (
                        <div className="grupo-botones">
                          {editando ? (
                            <>
                              <button className="btn btn-chico btn-primario" onClick={guardarCantidad} disabled={guardando}>
                                {guardando ? "..." : "Guardar"}
                              </button>
                              <button className="btn btn-chico btn-secundario" onClick={() => setEdicion(null)} disabled={guardando}>
                                Descartar
                              </button>
                            </>
                          ) : (
                            <>
                              <button
                                className="btn btn-chico btn-secundario"
                                onClick={() => setEdicion({ id: r.id, cantidad: r.cantidad })}
                              >
                                Cambiar cantidad
                              </button>
                              <button className="btn btn-chico btn-peligro" onClick={() => setACancelar(r)}>
                                Cancelar
                              </button>
                            </>
                          )}
                        </div>
                      ) : (
                        <span className="texto-suave pequeno">Solo lectura</span>
                      )}
                    </td>
                  </tr>
                );
              })}
              {reservas.length === 0 && (
                <tr>
                  <td colSpan={6} className="vacio">
                    Todavía no hay reservas. Ve a «Productos» y reserva uno.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {aCancelar && (
        <ConfirmModal
          titulo="Cancelar reserva"
          mensaje={`¿Cancelar la reserva #${aCancelar.id} de ${aCancelar.cantidad} x ${aCancelar.producto_nombre}? Las unidades volverán al stock.`}
          textoConfirmar="Sí, cancelar reserva"
          enviando={cancelando}
          onConfirmar={cancelar}
          onCancelar={() => setACancelar(null)}
        />
      )}
    </section>
  );
}
