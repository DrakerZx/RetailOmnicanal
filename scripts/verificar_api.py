#!/usr/bin/env python3
"""
Verificación automática de la API desplegada (evidencia para la defensa).

Recorre todo el flujo (login JWT, CRUD de productos, reservas, permisos por rol y
códigos HTTP) contra una URL real y muestra una tabla "esperado vs obtenido".
Solo usa la biblioteca estándar de Python (no requiere instalar nada).

Uso:
    python scripts/verificar_api.py https://TU-API.onrender.com --clave "TuDemoPassword"
    python scripts/verificar_api.py http://localhost:8000 --clave "Demo.Retail2026" --md evidencia.md

Usuarios por defecto: admin_demo y cliente_demo (los creados por cargar_semillas).
El script limpia lo que crea (producto de prueba y reservas).
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime


class Cliente:
    """Pequeño cliente HTTP con JWT."""

    def __init__(self, base):
        self.base = base.rstrip("/")
        self.token = None

    def pedir(self, metodo, ruta, cuerpo=None, con_token=True):
        datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
        cabeceras = {"Accept": "application/json"}
        if datos is not None:
            cabeceras["Content-Type"] = "application/json"
        if con_token and self.token:
            cabeceras["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(self.base + ruta, data=datos, headers=cabeceras, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                crudo, codigo = r.read(), r.status
        except urllib.error.HTTPError as e:
            crudo, codigo = e.read(), e.code
        try:
            cuerpo_resp = json.loads(crudo) if crudo else None
        except ValueError:
            cuerpo_resp = None
        return codigo, cuerpo_resp

    def login(self, usuario, clave):
        codigo, datos = self.pedir("POST", "/api/auth/token/", {"username": usuario, "password": clave}, con_token=False)
        if codigo == 200:
            self.token = datos["access"]
        return codigo, datos


filas = []  # (descripcion, metodo_ruta, esperado, obtenido)


def comprobar(descripcion, metodo_ruta, esperado, obtenido):
    filas.append((descripcion, metodo_ruta, esperado, obtenido))
    marca = "OK " if esperado == obtenido else "ERR"
    print(f"[{marca}] {descripcion:<58} {metodo_ruta:<34} esperado {esperado}  obtenido {obtenido}")


def main():
    ap = argparse.ArgumentParser(description="Verifica la API de Retail Omnicanal")
    ap.add_argument("url", help="URL base de la API, ej. https://mi-api.onrender.com")
    ap.add_argument("--clave", required=True, help="Contraseña de los usuarios demo (DEMO_PASSWORD)")
    ap.add_argument("--admin", default="admin_demo")
    ap.add_argument("--cliente", default="cliente_demo")
    ap.add_argument("--md", help="Guarda la tabla de resultados en este archivo Markdown")
    a = ap.parse_args()

    print(f"\nVerificando {a.url}  ({datetime.now():%Y-%m-%d %H:%M:%S})")
    print("Nota: si el servicio gratuito estaba dormido, la primera llamada puede tardar ~1 minuto.\n")

    anonimo, admin, cli = Cliente(a.url), Cliente(a.url), Cliente(a.url)
    t0 = time.time()

    # 1) Salud y base de datos
    c, d = anonimo.pedir("GET", "/api/salud/", con_token=False)
    comprobar("Salud del servicio (público)", "GET /api/salud/", 200, c)
    motor = d.get("base_de_datos") if isinstance(d, dict) else "?"
    print(f"      -> motor de base de datos informado por la API: {motor}")
    comprobar("La BD NO es SQLite (producción)", "GET /api/salud/", True, motor not in ("sqlite", "?"))

    # 2) Autenticación JWT
    c, _ = anonimo.pedir("GET", "/api/productos/", con_token=False)
    comprobar("Sin token no se accede a la API", "GET /api/productos/", 401, c)
    c, _ = Cliente(a.url).login(a.admin, "clave-incorrecta")
    comprobar("Login con clave incorrecta", "POST /api/auth/token/", 401, c)
    c, _ = admin.login(a.admin, a.clave)
    comprobar("Login administrador", "POST /api/auth/token/", 200, c)
    c, _ = cli.login(a.cliente, a.clave)
    comprobar("Login cliente", "POST /api/auth/token/", 200, c)
    if not admin.token or not cli.token:
        print("\nNo se pudo iniciar sesión: revisa --clave / usuarios. Se detiene la verificación.")
        sys.exit(2)
    c, d = admin.pedir("GET", "/api/auth/perfil/")
    comprobar("Perfil del administrador", "GET /api/auth/perfil/", 200, c)

    # 3) CRUD de productos
    c, d = admin.pedir("GET", "/api/productos/")
    comprobar("Listar productos", "GET /api/productos/", 200, c)
    sku = f"VER-{int(time.time()) % 100000}"
    nuevo = {"sku": sku, "nombre": "Producto de verificación", "descripcion": "creado por verificar_api.py",
             "precio": "1990.00", "stock": 5, "sucursal": "Talca", "activo": True}
    c, d = admin.pedir("POST", "/api/productos/", nuevo)
    comprobar("Crear producto válido", "POST /api/productos/", 201, c)
    pid = d["id"] if c == 201 else None
    if pid is None:
        print("No se pudo crear el producto de prueba; se detiene.")
        sys.exit(2)

    c, _ = admin.pedir("POST", "/api/productos/", {**nuevo, "precio": "-1"})
    comprobar("Crear producto con precio negativo", "POST /api/productos/", 400, c)
    c, _ = admin.pedir("POST", "/api/productos/", nuevo)
    comprobar("Crear producto con SKU repetido", "POST /api/productos/", 400, c)
    c, _ = admin.pedir("GET", f"/api/productos/{pid}/")
    comprobar("Consultar producto por id", f"GET /api/productos/{pid}/", 200, c)
    c, _ = admin.pedir("GET", "/api/productos/99999999/")
    comprobar("Consultar producto inexistente", "GET /api/productos/99999999/", 404, c)
    c, _ = admin.pedir("PUT", f"/api/productos/{pid}/", {**nuevo, "nombre": "Verificación (PUT)", "precio": "2490.00"})
    comprobar("Reemplazar producto", f"PUT /api/productos/{pid}/", 200, c)
    c, d = admin.pedir("PATCH", f"/api/productos/{pid}/", {"stock": 8})
    comprobar("Actualizar parcialmente (stock=8)", f"PATCH /api/productos/{pid}/", 200, c)

    # 4) Permisos por rol
    c, _ = cli.pedir("POST", "/api/productos/", {**nuevo, "sku": sku + "X"})
    comprobar("Cliente NO puede crear productos", "POST /api/productos/", 403, c)
    c, _ = cli.pedir("DELETE", f"/api/productos/{pid}/")
    comprobar("Cliente NO puede eliminar productos", f"DELETE /api/productos/{pid}/", 403, c)
    c, _ = cli.pedir("GET", "/api/auditoria/")
    comprobar("Cliente NO puede ver auditoría", "GET /api/auditoria/", 403, c)
    c, _ = admin.pedir("GET", "/api/auditoria/")
    comprobar("Administrador ve auditoría", "GET /api/auditoria/", 200, c)

    # 5) Reservas (relación Producto - Reserva - Usuario)
    c, d = cli.pedir("POST", "/api/reservas/", {"producto": pid, "cantidad": 3})
    comprobar("Cliente crea reserva de 3 unidades", "POST /api/reservas/", 201, c)
    rid = d["id"] if c == 201 else None
    c, d = admin.pedir("GET", f"/api/productos/{pid}/")
    comprobar("El stock se descontó (8 - 3 = 5)", f"GET /api/productos/{pid}/", 5, d.get("stock") if isinstance(d, dict) else None)
    c, _ = cli.pedir("POST", "/api/reservas/", {"producto": pid, "cantidad": 99})
    comprobar("Reserva con cantidad inválida (99)", "POST /api/reservas/", 400, c)
    c, _ = cli.pedir("POST", "/api/reservas/", {"producto": pid, "cantidad": 10})
    comprobar("Reserva sin stock suficiente", "POST /api/reservas/", 409, c)
    c, _ = cli.pedir("POST", "/api/reservas/", {"producto": 99999999, "cantidad": 1})
    comprobar("Reserva de producto inexistente", "POST /api/reservas/", 400, c)
    c, _ = admin.pedir("DELETE", f"/api/productos/{pid}/")
    comprobar("No se elimina un producto con reservas", f"DELETE /api/productos/{pid}/", 409, c)
    if rid:
        c, _ = admin.pedir("DELETE", f"/api/reservas/{rid}/")
        comprobar("Administrador NO cancela reserva ajena", f"DELETE /api/reservas/{rid}/", 403, c)
        c, _ = cli.pedir("PATCH", f"/api/reservas/{rid}/", {"cantidad": 4})
        comprobar("Cliente cambia cantidad de su reserva", f"PATCH /api/reservas/{rid}/", 200, c)
        c, _ = cli.pedir("DELETE", f"/api/reservas/{rid}/")
        comprobar("Cliente cancela su reserva", f"DELETE /api/reservas/{rid}/", 204, c)

    # 6) Limpieza
    c, _ = admin.pedir("DELETE", f"/api/productos/{pid}/")
    comprobar("Eliminar producto (administrador)", f"DELETE /api/productos/{pid}/", 204, c)
    c, _ = admin.pedir("GET", f"/api/productos/{pid}/")
    comprobar("El producto eliminado ya no existe", f"GET /api/productos/{pid}/", 404, c)

    buenas = sum(1 for f in filas if f[2] == f[3])
    print(f"\nResultado: {buenas}/{len(filas)} comprobaciones correctas en {time.time() - t0:.1f} s.")
    print("(El error 500 JSON se verifica con la prueba unitaria test_error_inesperado_devuelve_500_en_json.)")

    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(f"# Evidencia de verificación de la API\n\n- URL: {a.url}\n- Fecha: {datetime.now():%Y-%m-%d %H:%M}\n")
            f.write(f"- Motor de BD informado: **{motor}**\n- Resultado: **{buenas}/{len(filas)}** correctas\n\n")
            f.write("| Comprobación | Petición | Esperado | Obtenido | Resultado |\n|---|---|---|---|---|\n")
            for desc, req, esp, obt in filas:
                f.write(f"| {desc} | `{req}` | {esp} | {obt} | {'✅' if esp == obt else '❌'} |\n")
        print(f"Tabla guardada en {a.md}")

    sys.exit(0 if buenas == len(filas) else 1)


if __name__ == "__main__":
    main()
