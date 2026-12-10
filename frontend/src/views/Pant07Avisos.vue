<!-- PANT-07 Cola de avisos · RF-06 (RF-21 y RF-22 llegan en I2) · API-10 · UC-07 -->
<template>
  <div class="page">
    <div v-if="error" class="alerta">{{ error }} Los avisos no se pierden: se vuelven a generar en la revisión diaria.
      <button class="btn" @click="cargar">Reintentar</button></div>
    <div class="kpis">
      <div class="kpi"><span>Vencidos</span><b :style="{ color: vencidos ? '#b42f2f' : '' }">{{ vencidos }}</b></div>
      <div class="kpi"><span>Esta semana</span><b>{{ semana }}</b></div>
      <div class="kpi"><span>Contratos</span><b>{{ avisos.length }}</b></div>
      <div class="kpi"><span>Facturas · RF-21</span><b class="muted">I2</b></div>
    </div>
    <div class="card">
      <div class="hd"><h3>Avisos pendientes</h3><span class="muted small">Ordenados por fecha límite · revisión diaria 07:00</span></div>
      <div v-if="cargando" class="vacio">Cargando…</div>
      <div v-else-if="!avisos.length" class="vacio"><b>No hay avisos pendientes.</b><br />Los contratos están al día. La próxima
        revisión automática es a las 07:00.</div>
      <div v-for="a in avisos" :key="a.id" class="it" style="cursor:default;display:flex;gap:12px;align-items:center"
           :style="a.dias_restantes < 0 ? 'background:#fff8f8' : ''">
        <span class="b b-tmp">CT</span>
        <div style="flex:1">
          <div class="nm">{{ a.titulo }}</div>
          <div class="sub">{{ a.propiedad.codigo }} · {{ a.propiedad.nombre }} · fecha límite {{ fecha(a.fecha_limite) }} · {{ a.requisito }}</div>
        </div>
        <span class="b" :class="a.dias_restantes < 0 ? 'b-err' : a.dias_restantes <= 5 ? 'b-tmp' : 'b-info'">
          {{ a.dias_restantes < 0 ? `Vencido hace ${-a.dias_restantes} días` : `Faltan ${a.dias_restantes} días` }}</span>
        <RouterLink class="btn pri" :to="{ path: '/propiedades', query: { sel: a.propiedad.id, tab: 'Contratos' } }">Ver contrato</RouterLink>
        <button class="btn" title="Marcar como leído" @click="leido(a)">✓</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import cliente from "../api/cliente";
import { mensajeGeneral } from "../api/errores";
import { fecha } from "../etiquetas";
import { avisosPendientes } from "../sesion";

const avisos = ref([]);
const cargando = ref(true);
const error = ref("");
const vencidos = computed(() => avisos.value.filter((a) => a.dias_restantes < 0).length);
const semana = computed(() => avisos.value.filter((a) => a.dias_restantes >= 0 && a.dias_restantes <= 7).length);

async function cargar() {
  cargando.value = true;
  error.value = "";
  try {
    avisos.value = (await cliente.get("/avisos/")).data;
    avisosPendientes.valor = avisos.value.length;
  } catch (e) {
    error.value = mensajeGeneral(e);
  } finally {
    cargando.value = false;
  }
}

async function leido(a) {
  await cliente.post(`/avisos/${a.id}/leido/`);
  await cargar();
}

onMounted(cargar);
</script>
