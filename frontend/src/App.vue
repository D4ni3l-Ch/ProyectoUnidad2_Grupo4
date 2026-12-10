<template>
  <RouterView v-if="$route.meta.publica" />
  <div v-else-if="sesion.usuario" class="app">
    <aside class="sb">
      <div class="brand"><b>Gestión Inmobiliaria</b><span>Grupo 4 · Incremento 1</span></div>
      <nav class="nav">
        <template v-if="rol !== 'contador'">
          <div class="grp">Portafolio</div>
          <RouterLink to="/propiedades">Cartera de propiedades</RouterLink>
          <RouterLink v-if="rol === 'propietario'" to="/avisos" class="con-contador">Avisos
            <span v-if="avisosPendientes.valor" class="cnt">{{ avisosPendientes.valor }}</span></RouterLink>
          <RouterLink to="/inventario">Inventario</RouterLink>
        </template>
        <div class="grp">Finanzas</div>
        <RouterLink to="/movimientos">Libro de movimientos</RouterLink>
        <template v-if="rol === 'administrador'">
          <div class="grp">Administración</div>
          <RouterLink to="/usuarios">Usuarios y propietarios</RouterLink>
          <RouterLink to="/estado">Estado del sistema</RouterLink>
        </template>
      </nav>
      <div class="me">
        <b>{{ sesion.usuario.nombre }}</b>{{ ROLES[rol] }}
        <div><button @click="cerrar">Cerrar sesión</button></div>
      </div>
    </aside>
    <div class="main">
      <header class="top">
        <h1><span class="crumb">{{ $route.meta.pant }}</span>{{ $route.meta.titulo }}</h1>
      </header>
      <RouterView />
    </div>
  </div>
</template>

<script setup>
import { computed, watch } from "vue";
import { useRouter } from "vue-router";
import { ROLES, avisosPendientes, contarAvisos, salir, sesion } from "./sesion";

const router = useRouter();
const rol = computed(() => sesion.usuario?.rol);
watch(rol, (r) => { if (r === "propietario") contarAvisos(); }, { immediate: true });

async function cerrar() {
  await salir();   // sin usuario, App deja de mostrar la pantalla actual y no vuelve a pedir datos
  router.push("/entrar");
}
</script>
