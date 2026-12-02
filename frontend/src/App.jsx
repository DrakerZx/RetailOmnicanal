import { useCallback, useEffect, useState } from "react";
import { borrarSesion, leerSesion, registrarAlExpirarSesion } from "./api/client.js";
import Alertas from "./components/Alertas.jsx";
import AuditoriaView from "./components/AuditoriaView.jsx";
import Login from "./components/Login.jsx";
import Navbar from "./components/Navbar.jsx";
import ProductosView from "./components/ProductosView.jsx";
import ReservasView from "./components/ReservasView.jsx";

// Componente raíz: decide si se muestra el Login o la aplicación, y qué vista está activa.
export default function App() {
  // Estado de sesión (tokens JWT + perfil). Se restaura desde sessionStorage al recargar.
  const [sesion, setSesion] = useState(() => leerSesion());
  // Vista activa: "productos" | "reservas" | "auditoria".
  const [vista, setVista] = useState("productos");
  // Lista de alertas (toasts) visibles para dar retroalimentación al usuario.
  const [alertas, setAlertas] = useState([]);

  // Agrega una alerta y la elimina sola a los 5 segundos.
  const avisar = useCallback((tipo, texto) => {
    const id = Date.now() + Math.random();
    setAlertas((actuales) => [...actuales, { id, tipo, texto }]);
    setTimeout(() => setAlertas((actuales) => actuales.filter((a) => a.id !== id)), 5000);
  }, []);

  const cerrarAlerta = useCallback((id) => {
    setAlertas((actuales) => actuales.filter((a) => a.id !== id));
  }, []);

  // Si el cliente HTTP no logra renovar el token, cerramos la sesión y avisamos.
  useEffect(() => {
    registrarAlExpirarSesion(() => {
      setSesion(null);
      avisar("error", "Tu sesión expiró. Inicia sesión nuevamente.");
    });
  }, [avisar]);

  const cerrarSesion = () => {
    borrarSesion();
    setSesion(null);
    setVista("productos");
  };

  const iniciaSesion = (nuevaSesion) => {
    setSesion(nuevaSesion);
    setVista("productos");
    avisar("exito", `Bienvenido/a, ${nuevaSesion.perfil.username}.`);
  };

  const perfil = sesion?.perfil;
  // Si el usuario no es admin, la vista de auditoría no existe para él.
  const vistaSegura = vista === "auditoria" && !perfil?.puede_eliminar ? "productos" : vista;

  return (
    <>
      <Alertas alertas={alertas} onCerrar={cerrarAlerta} />
      {!sesion ? (
        <Login onSesion={iniciaSesion} />
      ) : (
        <>
          <Navbar perfil={perfil} vista={vistaSegura} onVista={setVista} onSalir={cerrarSesion} />
          <main className="contenedor">
            {vistaSegura === "productos" && <ProductosView perfil={perfil} avisar={avisar} />}
            {vistaSegura === "reservas" && <ReservasView perfil={perfil} avisar={avisar} />}
            {vistaSegura === "auditoria" && <AuditoriaView avisar={avisar} />}
          </main>
        </>
      )}
    </>
  );
}
