// COMP-11: una ruta por pantalla (PANT-XX). meta.roles aplica RN-02 en la interfaz;
// la API vuelve a comprobarlo en cada petición.
import { createRouter, createWebHistory } from "vue-router";
import { cargarSesion, inicioPorRol, sesion } from "../sesion";

const routes = [
  // "/" no muestra nada: el guard de abajo lo envía a la pantalla de inicio del rol o a PANT-01.
  { path: "/", component: { render: () => null } },
  { path: "/entrar", component: () => import("../views/Pant01Entrar.vue"), meta: { publica: true } },
  { path: "/estado", component: () => import("../views/Inicio.vue"), meta: { publica: true } },
  { path: "/propiedades", component: () => import("../views/Pant02Cartera.vue"),
    meta: { roles: ["administrador", "propietario"], titulo: "Cartera de propiedades", pant: "PANT-02" } },
  { path: "/propiedades/nueva", component: () => import("../views/Pant09Propiedad.vue"),
    meta: { roles: ["administrador", "propietario"], titulo: "Registro de propiedad", pant: "PANT-09" } },
  { path: "/propiedades/:id/editar", component: () => import("../views/Pant09Propiedad.vue"), props: true,
    meta: { roles: ["administrador", "propietario"], titulo: "Editar propiedad", pant: "PANT-09" } },
  { path: "/inventario", component: () => import("../views/Pant03Inventario.vue"),
    meta: { roles: ["administrador", "propietario"], titulo: "Inventario valorado y novedades", pant: "PANT-03" } },
  { path: "/movimientos", component: () => import("../views/Pant04Movimientos.vue"),
    meta: { roles: ["administrador", "propietario", "contador"], titulo: "Libro de movimientos", pant: "PANT-04" } },
  { path: "/avisos", component: () => import("../views/Pant07Avisos.vue"),
    meta: { roles: ["propietario"], titulo: "Cola de avisos", pant: "PANT-07" } },
  { path: "/usuarios", component: () => import("../views/Pant10Usuarios.vue"),
    meta: { roles: ["administrador"], titulo: "Usuarios y propietarios", pant: "PANT-10" } },
  { path: "/inicio", redirect: "/movimientos" },
  { path: "/:pathMatch(.*)*", redirect: "/" },   // rutas desconocidas

];

const router = createRouter({ history: createWebHistory(), routes });

router.beforeEach(async (to) => {
  if (!sesion.cargada) {
    try { await cargarSesion(); } catch { sesion.cargada = true; }
  }
  const u = sesion.usuario;
  if (to.path === "/") return u ? inicioPorRol(u.rol) : "/entrar";
  if (to.meta.publica) return to.path === "/entrar" && u ? inicioPorRol(u.rol) : true;
  if (!u) return { path: "/entrar", query: { volver: to.fullPath } };
  if (to.meta.roles && !to.meta.roles.includes(u.rol)) return inicioPorRol(u.rol);
  return true;
});

export default router;
