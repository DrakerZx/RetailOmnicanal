// Barra superior: marca, pestañas de navegación, usuario/rol y botón de salir.
export default function Navbar({ perfil, vista, onVista, onSalir }) {
  const pestanas = [
    { id: "productos", texto: "Productos" },
    { id: "reservas", texto: perfil.puede_gestionar ? "Reservas" : "Mis reservas" },
  ];
  // La auditoría solo se ofrece a quienes pueden eliminar (Administrador).
  if (perfil.puede_eliminar) pestanas.push({ id: "auditoria", texto: "Auditoría" });

  return (
    <header className="navbar">
      <div className="navbar-interior">
        <div className="marca">
          <span className="marca-logo">R</span>
          <span>Retail Omnicanal</span>
        </div>
        <nav className="pestanas">
          {pestanas.map((p) => (
            <button
              key={p.id}
              className={`pestana ${vista === p.id ? "activa" : ""}`}
              onClick={() => onVista(p.id)}
            >
              {p.texto}
            </button>
          ))}
        </nav>
        <div className="usuario">
          <span className="etiqueta-rol">{perfil.rol}</span>
          <strong>{perfil.username}</strong>
          <button className="btn btn-secundario btn-chico" onClick={onSalir}>
            Salir
          </button>
        </div>
      </div>
    </header>
  );
}
