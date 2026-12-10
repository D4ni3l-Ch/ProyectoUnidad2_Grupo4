<template>
  <section class="tarjeta">
    <h1>Estructura base del Incremento 1</h1>
    <p>Esta página comprueba que los tres contenedores se comunican (RNF-04).</p>
    <ul>
      <li>Frontend (Nginx + Vue): <b class="ok">ok</b></li>
      <li>Backend (Django): <b :class="clase(estado.api)">{{ estado.api }}</b></li>
      <li>Base de datos (PostgreSQL): <b :class="clase(estado.base_de_datos)">{{ estado.base_de_datos }}</b></li>
    </ul>
  </section>
</template>

<script setup>
import { onMounted, reactive } from "vue";
import cliente from "../api/cliente";

const estado = reactive({ api: "consultando…", base_de_datos: "consultando…" });
const clase = (v) => (v === "ok" ? "ok" : v.startsWith("consultando") ? "" : "error");

onMounted(async () => {
  try {
    const { data } = await cliente.get("/salud/");
    Object.assign(estado, data);
  } catch (e) {
    const data = e.response?.data;
    estado.api = data?.api ?? "sin respuesta";
    estado.base_de_datos = data?.base_de_datos ?? "sin respuesta";
  }
});
</script>

<style scoped>
.tarjeta { background: #fff; border: 1px solid #dde1e7; border-radius: 8px; padding: 24px; }
.ok { color: #2e7d32; }
.error { color: #c62828; }
</style>
