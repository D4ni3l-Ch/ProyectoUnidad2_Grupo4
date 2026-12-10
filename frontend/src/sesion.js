// COMP-01 en la interfaz: estado de la sesión (API-01) compartido por todas las vistas.
import { reactive } from "vue";
import cliente from "./api/cliente";

export const sesion = reactive({ cargada: false, usuario: null });
export const avisosPendientes = reactive({ valor: 0 });   // contador del menú (PANT-07)

export async function contarAvisos() {
  try { avisosPendientes.valor = (await cliente.get("/avisos/")).data.length; } catch { avisosPendientes.valor = 0; }
}

export const ROLES = {
  administrador: "Administrador del sistema",
  propietario: "Propietario",
  contador: "Contador/Asistente",
};

export async function cargarSesion() {
  // También deja la cookie CSRF que exigen las peticiones POST, PUT y DELETE.
  const { data } = await cliente.get("/auth/yo/");
  sesion.usuario = data.autenticado ? data : null;
  sesion.cargada = true;
}

export async function entrar(usuario, contrasena) {
  const { data } = await cliente.post("/auth/login/", { usuario, contrasena });
  sesion.usuario = data;
}

export async function salir() {
  await cliente.post("/auth/logout/");
  sesion.usuario = null;
  await cargarSesion();
}

export function inicioPorRol(rol) {
  return { administrador: "/propiedades", propietario: "/propiedades", contador: "/movimientos" }[rol] || "/entrar";
}
