import { useState } from "react";
import { API_URL, iniciarSesion } from "../api/client.js";
import Spinner from "./Spinner.jsx";

// Pantalla de inicio de sesión: pide credenciales y obtiene el JWT de la API.
export default function Login({ onSesion }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState("");

  const enviar = async (e) => {
    e.preventDefault();
    // Validación mínima en el cliente antes de llamar a la API.
    if (!username.trim() || !password) {
      setError("Ingresa tu usuario y contraseña.");
      return;
    }
    setEnviando(true);
    setError("");
    try {
      const sesion = await iniciarSesion(username.trim(), password);
      onSesion(sesion);
    } catch (err) {
      // 401 = credenciales inválidas; otros errores = problema de red/servidor.
      setError(err.status === 401 ? "Usuario o contraseña incorrectos." : err.message);
      setEnviando(false);
    }
  };

  return (
    <div className="login-pagina">
      <form className="login-tarjeta" onSubmit={enviar} noValidate>
        <div className="marca marca-grande">
          <span className="marca-logo">R</span>
          <span>Retail Omnicanal</span>
        </div>
        <p className="texto-suave">Inicia sesión para gestionar productos y reservas.</p>

        <label className="campo">
          <span>Usuario</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoFocus
            disabled={enviando}
          />
        </label>
        <label className="campo">
          <span>Contraseña</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            disabled={enviando}
          />
        </label>

        {error && <div className="mensaje-error">{error}</div>}

        <button className="btn btn-primario btn-ancho" type="submit" disabled={enviando}>
          {enviando ? "Ingresando..." : "Ingresar"}
        </button>
        {enviando && (
          <Spinner texto="Conectando con el servidor (si estaba dormido puede tardar hasta 1 minuto)..." />
        )}
        <p className="texto-suave pequeno">API: {API_URL}</p>
      </form>
    </div>
  );
}
