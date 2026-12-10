<!-- PANT-02 Cartera de propiedades (maestro-detalle) · RF-02 a RF-04, RF-06, RF-07; RN-02 · API-02, API-03 · UC-03, UC-05, UC-06 -->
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
            <span v-if="vigencias[p.id]" class="b" :class="vigencias[p.id].estado === 'vigente' && vigencias[p.id].dias_para_vencer <= 7
              ? 'b-tmp' : CLASE_CONTRATO[vigencias[p.id].estado]">
              {{ etiquetaVigencia(vigencias[p.id]) }}</span>
            <span v-else class="b b-err">Sin contrato</span>
          </div>
        </div>
      </section>

      <section v-if="sel">
        <div class="kpis">
          <div class="kpi"><span>Contrato</span>
            <b v-if="actual">{{ actual.codigo }} · {{ ESTADO_CONTRATO[actual.estado] }}</b><b v-else class="muted">Sin contrato</b></div>
          <div class="kpi"><span>Condición pactada</span><b>{{ actual ? condicion(actual) : "—" }}</b></div>
          <div class="kpi"><span>Equipamiento activo</span>
            <b v-if="sel.amoblada"><RouterLink :to="{ path: '/inventario', query: { propiedad: sel.id } }">{{ dinero(valores[sel.id] || 0) }}</RouterLink></b>
            <b v-else class="muted">No amoblada</b></div>
          <div class="kpi"><span>Propietarios</span><b>{{ sel.propietarios_detalle.length }}</b></div>
        </div>
        <div class="card">
          <div class="hd">
            <h3>{{ sel.codigo }} · {{ sel.nombre }}</h3>
            <div style="display:flex;gap:8px">
              <button class="btn" @click="respaldos = true">Respaldos PDF</button>
              <RouterLink class="btn" :to="`/propiedades/${sel.id}/editar`">Editar ficha</RouterLink>
            </div>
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
            <div v-else-if="tab === 'Contratos'">
              <div v-if="exito" class="exito">{{ exito }}</div>
              <div v-if="!formulario" style="display:flex;justify-content:flex-end;margin-bottom:8px">
                <button v-if="!actual || actual.estado !== 'vigente'" class="btn pri" @click="abrirFormulario(null)">+ Registrar contrato</button>
              </div>
              <ContratoFormulario v-if="formulario" :key="formulario.clave" :propiedad="sel" :anterior="formulario.anterior"
                                  @cerrar="formulario = null" @guardado="alGuardar" />
              <div v-if="!contratos.length && !formulario" class="vacio">La propiedad no tiene contratos registrados.</div>
              <div v-for="c in contratos" :key="c.id" class="card" style="margin-top:10px">
                <div class="bd">
                  <div style="display:flex;justify-content:space-between;gap:8px;align-items:start">
                    <div>
                      <b>{{ c.codigo }}</b> · {{ TIPO_CONTRATO[c.tipo] }}
                      <span class="b" :class="CLASE_CONTRATO[c.estado]">{{ ESTADO_CONTRATO[c.estado] }}</span>
                      <span v-if="c.estado === 'vigente' && !c.renovado_por && c.dias_para_vencer <= 7" class="b b-tmp">
                        Vence en {{ c.dias_para_vencer }} días</span>
                      <div class="small muted">{{ fecha(c.fecha_inicio) }} a {{ fecha(c.fecha_fin) }} · firmado el {{ fecha(c.fecha_firma) }}
                        <template v-if="c.contrato_anterior"> · renovación</template>
                        <template v-if="c.renovado_por"> · renovado</template></div>
                    </div>
                    <div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end">
                      <a class="btn" :href="urlDocumento(c.documento)" target="_blank" rel="noopener">Ver PDF</a>
                      <button v-if="!c.renovado_por" class="btn" @click="abrirFormulario(c)">Renovar</button>
                      <button v-if="c.estado !== 'terminado' && !c.renovado_por" class="btn dan" @click="terminando = c.id">Registrar conclusión</button>
                    </div>
                  </div>
                  <dl class="ficha small" style="margin-top:8px">
                    <template v-if="c.tipo === 'renta_fija'">
                      <dt>Inquilino</dt><dd>{{ c.inquilino.nombre }}{{ c.inquilino.correo ? ` · ${c.inquilino.correo}` : "" }}</dd>
                      <dt>Canon mensual</dt><dd>{{ dinero(c.canon_mensual) }}</dd>
                      <dt>Garantía</dt><dd>{{ c.garantia ? `${dinero(c.garantia.monto)}, recibida el ${fecha(c.garantia.fecha_recepcion)}` : "Sin depósito" }}</dd>
                    </template>
                    <template v-else>
                      <dt>Administrador externo</dt><dd>{{ c.administrador.nombre }}</dd>
                      <dt>Comisión</dt><dd>{{ condicion(c) }}</dd>
                    </template>
                    <dt>Cláusulas de terminación</dt><dd>{{ c.clausulas_terminacion }}</dd>
                    <template v-if="c.fecha_terminacion"><dt>Concluido</dt><dd>{{ fecha(c.fecha_terminacion) }}: {{ c.motivo_terminacion }}</dd></template>
                  </dl>
                  <form v-if="terminando === c.id" class="lock" style="margin-top:10px" @submit.prevent="terminar(c)">
                    <b>Registrar la conclusión de {{ c.codigo }}</b> (necesaria para cambiar la modalidad, RF-03)
                    <div class="form" style="margin-top:8px">
                      <Campo etiqueta="Fecha de conclusión" obligatorio :error="errTerm.fecha_terminacion">
                        <input v-model="term.fecha_terminacion" type="date" /></Campo>
                      <Campo etiqueta="Motivo y cláusulas aplicadas" obligatorio :error="errTerm.motivo_terminacion">
                        <input v-model.trim="term.motivo_terminacion" /></Campo>
                    </div>
                    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:8px">
                      <button type="button" class="btn" @click="terminando = null">Cancelar</button>
                      <button class="btn dan">Guardar conclusión</button>
                    </div>
                  </form>
                </div>
              </div>
            </div>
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
    <Pant08Respaldos v-if="respaldos && sel" :propiedad="sel" :contratos="contratos" @cerrar="respaldos = false" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute } from "vue-router";
import cliente from "../api/cliente";
import { erroresDeCampo, mensajeGeneral } from "../api/errores";
import { contarAvisos, sesion } from "../sesion";
import Campo from "../components/Campo.vue";
import ContratoFormulario from "../components/ContratoFormulario.vue";
import Pant08Respaldos from "../components/Pant08Respaldos.vue";
import { CLASE_CONTRATO, CLASE_ESTADO, ESTADO, ESTADO_CONTRATO, MODALIDAD, MODALIDAD_CORTA, TIPO, TIPO_CONTRATO, condicion,
  dinero, fecha, hoyLocal, urlDocumento } from "../etiquetas";

const route = useRoute();
const propiedades = ref([]);
const sel = ref(null);
const cargando = ref(true);
const error = ref("");
const buscar = ref("");
const filtroModalidad = ref("");
const tab = ref(route.query.tab || "Ficha");
const vigencias = ref({});
const valores = ref({});
const contratos = ref([]);
const formulario = ref(null);
const respaldos = ref(false);
const terminando = ref(null);
const exito = ref("");
const term = reactive({ fecha_terminacion: hoyLocal(), motivo_terminacion: "" });
const errTerm = reactive({});

// Contrato que se muestra como actual: el más reciente que no terminó; si no hay, el más reciente.
const actual = computed(() => contratos.value.find((c) => c.estado !== "terminado") || contratos.value[0] || null);

function etiquetaVigencia(v) {
  if (v.estado === "vigente" && v.dias_para_vencer <= 7) return `Vence en ${v.dias_para_vencer} días`;
  return `${ESTADO_CONTRATO[v.estado]} hasta ${fecha(v.fecha_fin)}`;
}

async function cargarContratos() {
  contratos.value = [];
  if (!sel.value) return;
  try {
    contratos.value = (await cliente.get(`/propiedades/${sel.value.id}/contratos/`)).data;
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
}

function abrirFormulario(anterior) {
  exito.value = "";
  formulario.value = { anterior, clave: Date.now() };
}

async function alGuardar(c) {
  formulario.value = null;
  exito.value = `Contrato ${c.codigo} registrado.`;
  await Promise.all([cargarContratos(), cargarVigencias()]);
  if (sesion.usuario.rol === "propietario") contarAvisos();
}

async function terminar(c) {
  Object.keys(errTerm).forEach((k) => delete errTerm[k]);
  try {
    await cliente.post(`/contratos/${c.id}/terminacion/`, term);
    terminando.value = null;
    exito.value = `Se registró la conclusión de ${c.codigo}.`;
    await Promise.all([cargarContratos(), cargarVigencias()]);
    if (sesion.usuario.rol === "propietario") contarAvisos();
  } catch (e) {
    Object.assign(errTerm, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  }
}

async function cargarVigencias() {
  try { vigencias.value = (await cliente.get("/contratos/vigencias/")).data; } catch { vigencias.value = {}; }
}

watch(() => sel.value?.id, () => { formulario.value = null; terminando.value = null; exito.value = ""; cargarContratos(); });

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

onMounted(() => {
  cargar();
  cargarVigencias();
  cliente.get("/inventario/valores/").then((r) => { valores.value = r.data; }).catch(() => {});
});
</script>
