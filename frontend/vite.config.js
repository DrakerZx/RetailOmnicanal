import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Configuración de Vite: habilita JSX/React y define el puerto de desarrollo.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
