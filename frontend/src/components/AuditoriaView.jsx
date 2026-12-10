import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { formatearFecha } from "./formato.js";
import Spinner from "./Spinner.jsx";

// Vista de solo lectura con los últimos 50 registros de auditoría (solo Administrador).
export default function AuditoriaView() {
  const [registros, setRegistros] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  const cargar = useCallback(async () => {
    setCargando(true);
    setError("");
    try {
      setRegistros(await api.listarAuditoria());
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  return (
    <section>
      <div className="encabezado-vista">
        <div>
          <h1>Auditoría</h1>
          <p className="texto-suave">Últimas 50 acciones registradas por el sistema.</p>
        </div>
        <button className="btn btn-secundario" onClick={cargar} disabled={cargando}>
          Actualizar
        </button>
      </div>

      {cargando && <Spinner texto="Cargando auditoría..." />}
      {error && <div className="mensaje-error">{error}</div>}

      {!cargando && !error && (
        <div className="tabla-caja">
          <table className="tabla">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Usuario</th>
                <th>Acción</th>
                <th>Detalle</th>
              </tr>
            </thead>
            <tbody>
              {registros.map((r) => (
                <tr key={r.id}>
                  <td>{formatearFecha(r.fecha)}</td>
                  <td>{r.usuario ?? <em>(eliminado)</em>}</td>
                  <td><code>{r.accion}</code></td>
                  <td>{r.detalle}</td>
                </tr>
              ))}
              {registros.length === 0 && (
                <tr>
                  <td colSpan={4} className="vacio">Sin registros.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
