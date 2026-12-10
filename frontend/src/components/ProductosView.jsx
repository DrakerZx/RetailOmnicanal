import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../api/client.js";
import ConfirmModal from "./ConfirmModal.jsx";
import { formatearPrecio } from "./formato.js";
import ProductoForm from "./ProductoForm.jsx";
import ReservarModal from "./ReservarModal.jsx";
import Spinner from "./Spinner.jsx";

// Vista de productos: listado con búsqueda y operaciones CRUD según el rol del usuario.
export default function ProductosView({ perfil, avisar }) {
  const [productos, setProductos] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [busqueda, setBusqueda] = useState("");

  // Estado de las ventanas modales: formulario (null = cerrado, {} = nuevo, objeto = edición).
  const [formulario, setFormulario] = useState(null);
  const [aEliminar, setAEliminar] = useState(null);
  const [aReservar, setAReservar] = useState(null);
  const [eliminando, setEliminando] = useState(false);
  const [cambiandoId, setCambiandoId] = useState(null);

  // GET /api/productos/ : carga (o recarga) el listado desde el servidor.
  const cargar = useCallback(async () => {
    setCargando(true);
    setError("");
    try {
      setProductos(await api.listarProductos());
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }, []);

  // Se ejecuta una vez al montar la vista.
  useEffect(() => {
    cargar();
  }, [cargar]);

  // Filtro local por SKU, nombre o sucursal.
  const visibles = useMemo(() => {
    const texto = busqueda.trim().toLowerCase();
    if (!texto) return productos;
    return productos.filter((p) =>
      [p.sku, p.nombre, p.sucursal].some((campo) => campo.toLowerCase().includes(texto))
    );
  }, [productos, busqueda]);

  const alGuardar = (guardado, fueEdicion) => {
    setFormulario(null);
    avisar("exito", fueEdicion ? `Producto ${guardado.sku} actualizado.` : `Producto ${guardado.sku} creado.`);
    cargar();
  };

  // PATCH: activar o desactivar un producto sin reenviar todos los campos.
  const alternarActivo = async (producto) => {
    setCambiandoId(producto.id);
    try {
      await api.actualizarProducto(producto.id, { activo: !producto.activo });
      avisar("exito", `${producto.sku} ahora está ${producto.activo ? "inactivo" : "activo"}.`);
      await cargar();
    } catch (err) {
      avisar("error", err.message);
    } finally {
      setCambiandoId(null);
    }
  };

  // DELETE: elimina el producto confirmado (la API responde 409 si tiene reservas).
  const eliminar = async () => {
    setEliminando(true);
    try {
      await api.eliminarProducto(aEliminar.id);
      avisar("exito", `Producto ${aEliminar.sku} eliminado.`);
      setAEliminar(null);
      await cargar();
    } catch (err) {
      avisar("error", err.message);
      setAEliminar(null);
    } finally {
      setEliminando(false);
    }
  };

  const alReservar = (cantidad) => {
    avisar("exito", `Reservaste ${cantidad} x ${aReservar.nombre}.`);
    setAReservar(null);
    cargar(); // el stock cambió: se vuelve a consultar
  };

  return (
    <section>
      <div className="encabezado-vista">
        <div>
          <h1>Productos</h1>
          <p className="texto-suave">{productos.length} productos en el catálogo.</p>
        </div>
        <div className="acciones-vista">
          <input
            className="buscador"
            placeholder="Buscar por SKU, nombre o sucursal..."
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            aria-label="Buscar productos"
          />
          <button className="btn btn-secundario" onClick={cargar} disabled={cargando}>
            Actualizar
          </button>
          {perfil.puede_gestionar && (
            <button className="btn btn-primario" onClick={() => setFormulario({})}>
              + Nuevo producto
            </button>
          )}
        </div>
      </div>

      {cargando && <Spinner texto="Cargando productos..." />}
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
                <th>SKU</th>
                <th>Producto</th>
                <th>Sucursal</th>
                <th className="num">Precio</th>
                <th className="num">Stock</th>
                <th>Estado</th>
                <th className="acciones-col">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {visibles.map((p) => (
                <tr key={p.id} className={p.activo ? "" : "fila-inactiva"}>
                  <td><code>{p.sku}</code></td>
                  <td>
                    <strong>{p.nombre}</strong>
                    {p.descripcion && <div className="texto-suave pequeno">{p.descripcion}</div>}
                  </td>
                  <td>{p.sucursal}</td>
                  <td className="num">{formatearPrecio(p.precio)}</td>
                  <td className="num">
                    <span className={p.stock <= 5 ? "stock-bajo" : ""}>{p.stock}</span>
                  </td>
                  <td>
                    <span className={`insignia ${p.activo ? "insignia-ok" : "insignia-off"}`}>
                      {p.activo ? "Activo" : "Inactivo"}
                    </span>
                  </td>
                  <td className="acciones-col">
                    <div className="grupo-botones">
                      {p.activo && p.stock > 0 && (
                        <button className="btn btn-chico btn-primario" onClick={() => setAReservar(p)}>
                          Reservar
                        </button>
                      )}
                      {perfil.puede_gestionar && (
                        <>
                          <button className="btn btn-chico btn-secundario" onClick={() => setFormulario(p)}>
                            Editar
                          </button>
                          <button
                            className="btn btn-chico btn-secundario"
                            onClick={() => alternarActivo(p)}
                            disabled={cambiandoId === p.id}
                          >
                            {p.activo ? "Desactivar" : "Activar"}
                          </button>
                        </>
                      )}
                      {perfil.puede_eliminar && (
                        <button className="btn btn-chico btn-peligro" onClick={() => setAEliminar(p)}>
                          Eliminar
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {visibles.length === 0 && (
                <tr>
                  <td colSpan={7} className="vacio">
                    {productos.length === 0 ? "Aún no hay productos." : "Ningún producto coincide con la búsqueda."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {formulario && (
        <ProductoForm
          producto={formulario.id ? formulario : null}
          onGuardado={alGuardar}
          onCancelar={() => setFormulario(null)}
        />
      )}
      {aReservar && (
        <ReservarModal producto={aReservar} onReservado={alReservar} onCancelar={() => setAReservar(null)} />
      )}
      {aEliminar && (
        <ConfirmModal
          titulo="Eliminar producto"
          mensaje={`¿Seguro que deseas eliminar "${aEliminar.nombre}" (${aEliminar.sku})? Esta acción no se puede deshacer.`}
          textoConfirmar="Sí, eliminar"
          enviando={eliminando}
          onConfirmar={eliminar}
          onCancelar={() => setAEliminar(null)}
        />
      )}
    </section>
  );
}
