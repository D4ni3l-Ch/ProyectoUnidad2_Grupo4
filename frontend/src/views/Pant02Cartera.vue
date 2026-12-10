<!-- PANT-02 Cartera de propiedades (maestro-detalle) · RF-02, RF-03; RN-02 · API-02 · UC-03 -->
<template>
  <div class="page">
    <div v-if="error" class="alerta">{{ error }} <button class="btn" @click="cargar">Reintentar</button></div>
    <div class="split">
      <section class="card list">
        <div class="hd">
          <h3>Propiedades <span class="muted small">({{ filtradas.length }})</span></h3>
          <RouterLink class="btn pri" to="/propiedades/nueva">+ Propiedad</RouterLink>
        </div>
        <div class="tools">
          <input v-model="buscar" placeholder="Buscar código, nombre o dirección" />
          <select v-model="filtroModalidad">
            <option value="">Todas</option>
            <option v-for="(t, k) in MODALIDAD_CORTA" :key="k" :value="k">{{ t }}</option>
          </select>
        </div>
        <div v-if="cargando" class="vacio">Cargando…</div>
        <div v-else-if="!propiedades.length" class="vacio">
          Aún no hay propiedades.<br /><RouterLink to="/propiedades/nueva">Registrar la primera</RouterLink>
        </div>
        <div v-for="p in filtradas" :key="p.id" class="it" :class="{ on: p.id === sel?.id }" @click="sel = p">
          <div class="nm">{{ p.codigo }} · {{ p.nombre }}</div>
          <div class="sub">{{ p.direccion }}</div>
          <div class="bs">
            <span class="b">{{ MODALIDAD_CORTA[p.modalidad] }}</span>
            <span class="b" :class="CLASE_ESTADO[p.estado]">{{ ESTADO[p.estado] }}</span>
            <span v-if="p.amoblada" class="b">Amoblada</span>
          </div>
        </div>
      </section>

      <section v-if="sel">
        <div class="kpis">
          <div class="kpi"><span>Contrato</span><b class="muted">RF-04</b></div>
          <div class="kpi"><span>Modalidad</span><b>{{ MODALIDAD_CORTA[sel.modalidad] }}</b></div>
          <div class="kpi"><span>Equipamiento activo</span><b class="muted">RF-08</b></div>
          <div class="kpi"><span>Propietarios</span><b>{{ sel.propietarios_detalle.length }}</b></div>
        </div>
        <div class="card">
          <div class="hd">
            <h3>{{ sel.codigo }} · {{ sel.nombre }}</h3>
            <RouterLink class="btn" :to="`/propiedades/${sel.id}/editar`">Editar ficha</RouterLink>
          </div>
          <div class="bd">
            <div class="tabs">
              <button v-for="t in ['Ficha', 'Contratos', 'Propietarios']" :key="t" :class="{ on: tab === t }" @click="tab = t">{{ t }}</button>
            </div>
            <dl v-if="tab === 'Ficha'" class="ficha">
              <dt>Dirección</dt><dd>{{ sel.direccion }}</dd>
              <dt>Tipo</dt><dd>{{ TIPO[sel.tipo] }}</dd>
              <dt>Modalidad</dt><dd>{{ MODALIDAD[sel.modalidad] }}</dd>
              <dt>Estado</dt><dd>{{ ESTADO[sel.estado] }}</dd>
              <dt>Metros cuadrados</dt><dd>{{ Number(sel.metros_cuadrados).toLocaleString("es-EC") }} m²</dd>
              <dt>Espacios / habitaciones</dt><dd>{{ sel.espacios }} / {{ sel.habitaciones }}</dd>
              <dt>Cerraduras</dt><dd>{{ sel.tipo_cerraduras }}</dd>
              <dt>Infraestructura</dt><dd>{{ sel.infraestructura }}</dd>
              <dt>Amoblada</dt><dd>{{ sel.amoblada ? "Sí (lleva inventario, RN-08)" : "No" }}</dd>
              <dt>Historial de modalidad</dt>
              <dd><div v-for="h in sel.historial_modalidad" :key="h.desde + h.modalidad" class="small">
                {{ MODALIDAD_CORTA[h.modalidad] }} desde {{ fecha(h.desde) }}{{ h.hasta ? ` hasta ${fecha(h.hasta)}` : " (actual)" }}
              </div></dd>
            </dl>
            <p v-else-if="tab === 'Contratos'" class="muted">Los contratos con su PDF, vigencia e historial de renovaciones
              llegan con la rama de RF-04 a RF-07.</p>
            <div v-else>
              <div v-for="o in sel.propietarios_detalle" :key="o.id" class="it" style="cursor:default">
                <div class="nm">{{ o.nombre }}</div>
                <div class="sub">Identificación {{ o.identificacion }} · {{ o.tiene_cuenta ? "con cuenta" : "sin cuenta en el sistema" }}</div>
              </div>
              <p class="muted small">Una propiedad puede tener varios propietarios; cualquiera de ellos ve sus datos (CR-06).</p>
            </div>
          </div>
        </div>
      </section>
      <section v-else-if="!cargando && propiedades.length" class="card"><div class="vacio">Elija una propiedad.</div></section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import cliente from "../api/cliente";
import { mensajeGeneral } from "../api/errores";
import { CLASE_ESTADO, ESTADO, MODALIDAD, MODALIDAD_CORTA, TIPO, fecha } from "../etiquetas";

const route = useRoute();
const propiedades = ref([]);
const sel = ref(null);
const cargando = ref(true);
const error = ref("");
const buscar = ref("");
const filtroModalidad = ref("");
const tab = ref("Ficha");

const filtradas = computed(() => {
  const q = buscar.value.toLowerCase();
  return propiedades.value.filter((p) =>
    (!filtroModalidad.value || p.modalidad === filtroModalidad.value) &&
    (!q || `${p.codigo} ${p.nombre} ${p.direccion}`.toLowerCase().includes(q)));
});

async function cargar() {
  cargando.value = true;
  error.value = "";
  try {
    const { data } = await cliente.get("/propiedades/");
    propiedades.value = data;
    const elegida = sel.value?.id || Number(route.query.sel);
    sel.value = data.find((p) => p.id === elegida) || data[0] || null;
  } catch (e) {
    error.value = mensajeGeneral(e);
  } finally {
    cargando.value = false;
  }
}

onMounted(cargar);
</script>
