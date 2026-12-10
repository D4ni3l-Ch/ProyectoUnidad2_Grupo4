<!-- PANT-04 Libro de movimientos · RF-11 a RF-13, RF-23; RN-09, RN-10; RNF-01, RNF-03, RNF-05 · API-06, API-03 · UC-12 -->
<template>
  <div class="page">
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:14px;flex-wrap:wrap">
      <div class="f" style="display:flex;align-items:center;gap:8px"><label style="margin:0">Propiedad</label>
        <select v-model="propiedadId" style="min-width:300px">
          <option v-for="p in propiedades" :key="p.id" :value="p.id">{{ p.codigo }} · {{ p.nombre }} ({{ MODALIDAD_CORTA[p.modalidad] }})</option>
        </select></div>
      <div class="f" style="display:flex;align-items:center;gap:8px"><label style="margin:0">Periodo</label>
        <select v-model="periodoClave"><option v-for="m in meses" :key="m.clave" :value="m.clave">{{ m.nombre }}</option></select></div>
      <span v-if="libro" class="b" :class="cerrado ? 'b' : 'b-ok'">{{ cerrado ? "Cerrado" : "Abierto" }}</span>
      <button class="btn pri" style="margin-left:auto" :disabled="!libro || cerrado" @click="abrirForm">Registrar movimiento</button>
    </div>
    <div v-if="error" class="alerta">{{ error }}</div>
    <div v-if="exito" class="exito">{{ exito }}</div>
    <div v-if="cerrado" class="lock" style="margin-bottom:12px">Mes cerrado por {{ libro.periodo.cerrado_por }}: solo lectura (RNF-03).</div>

    <template v-if="libro">
      <div class="kpis">
        <div class="kpi"><span>Ingresos del mes</span><b>{{ dinero(libro.totales.ingresos) }}</b></div>
        <div class="kpi"><span>Egresos operativos</span><b>{{ dinero(libro.totales.egresos) }}</b></div>
        <div class="kpi"><span>Pendientes de pago</span>
          <b :style="{ color: libro.totales.pendientes ? '#9a5b00' : '' }">{{ libro.totales.pendientes }} · {{ dinero(libro.totales.monto_pendiente) }}</b></div>
        <div class="kpi"><span>Utilidad neta del mes</span><b>{{ dinero(libro.totales.utilidad) }}</b></div>
      </div>

      <form v-if="form" class="card" style="margin-bottom:14px;border-color:#bcd3f6" @submit.prevent="guardar" novalidate>
        <div class="hd"><h3>Registrar movimiento · {{ nombrePeriodo }}</h3>
          <div style="display:flex;gap:8px"><button type="button" class="btn" @click="form = false">Cancelar</button>
            <button class="btn pri" :disabled="guardando">{{ guardando ? "Guardando…" : "Guardar" }}</button></div></div>
        <div class="bd">
          <div class="form" style="grid-template-columns:repeat(3,1fr)">
            <Campo etiqueta="Naturaleza" obligatorio :error="err.naturaleza"
                   :ayuda="temporal ? 'En renta temporal el ingreso bruto entra por el informe (RF-14)' : ''">
              <select v-model="f.naturaleza" @change="f.tipo = f.naturaleza === 'ingreso' ? 'canon' : 'servicio_basico'">
                <option value="egreso">Egreso operativo</option>
                <option value="ingreso" :disabled="temporal">Ingreso (canon)</option>
              </select></Campo>
            <Campo etiqueta="Tipo" obligatorio :error="err.tipo">
              <select v-model="f.tipo"><option v-for="(t, k) in f.naturaleza === 'ingreso' ? TIPO_INGRESO : TIPO_EGRESO" :key="k" :value="k">{{ t }}</option></select></Campo>
            <Campo etiqueta="Monto" obligatorio :error="err.monto"><input v-model="f.monto" type="number" min="0.01" step="0.01" /></Campo>
            <Campo etiqueta="Fecha" obligatorio :error="err.fecha"><input v-model="f.fecha" type="date" :min="limites.min" :max="limites.max" /></Campo>
            <template v-if="f.naturaleza === 'egreso'">
              <Campo etiqueta="Fecha de vencimiento" obligatorio :error="err.fecha_vencimiento"><input v-model="f.fecha_vencimiento" type="date" /></Campo>
              <Campo etiqueta="Estado de pago" obligatorio>
                <select v-model="f.estado_pago"><option value="pendiente">Pendiente</option><option value="pagado">Pagado</option></select></Campo>
            </template>
            <Campo etiqueta="Comprobante o factura" obligatorio :error="err.comprobante" ayuda="PDF, JPG o PNG, hasta 10 MB (RF-13)">
              <input type="file" accept=".pdf,.jpg,.jpeg,.png" @change="f.comprobante = $event.target.files[0]" /></Campo>
            <Campo v-if="f.naturaleza === 'egreso' && f.estado_pago === 'pagado'" etiqueta="Comprobante de pago" obligatorio
                   :error="err.comprobante_pago" ayuda="Obligatorio para marcarlo pagado (CR-02)">
              <input type="file" accept=".pdf,.jpg,.jpeg,.png" @change="f.comprobante_pago = $event.target.files[0]" /></Campo>
          </div>
        </div>
      </form>

      <section class="card" style="margin-bottom:14px">
        <div class="hd"><h3>Ingresos</h3><span class="muted small">{{ temporal ? "Renta temporal: el ingreso bruto llega con el informe mensual (I2)" : "Cánones de arrendamiento" }}</span></div>
        <div v-if="!libro.ingresos.length" class="vacio">Sin ingresos en {{ nombrePeriodo }}.</div>
        <table v-else class="tabla"><thead><tr><th>Fecha</th><th>Tipo</th><th>Comprobante</th><th class="n">Monto</th></tr></thead>
          <tbody><tr v-for="m in libro.ingresos" :key="m.id"><td>{{ fecha(m.fecha) }}</td><td>{{ TIPO_INGRESO[m.tipo] }}</td>
            <td><a :href="urlDocumento(m.comprobante)" target="_blank" rel="noopener">Ver</a></td><td class="n">{{ dinero(m.monto) }}</td></tr></tbody>
        </table>
      </section>

      <section class="card" style="margin-bottom:14px">
        <div class="hd"><h3>Egresos operativos</h3></div>
        <div v-if="!libro.egresos.length" class="vacio">Sin egresos en {{ nombrePeriodo }}.</div>
        <table v-else class="tabla"><thead><tr><th>Fecha</th><th>Tipo</th><th>Vence</th><th>Estado</th><th>Comprobantes</th><th class="n">Monto</th><th></th></tr></thead>
          <tbody>
            <tr v-for="m in libro.egresos" :key="m.id">
              <td>{{ fecha(m.fecha) }}</td><td>{{ TIPO_EGRESO[m.tipo] }}</td><td>{{ fecha(m.fecha_vencimiento) }}</td>
              <td><span class="b" :class="m.estado_pago === 'pagado' ? 'b-ok' : 'b-tmp'">{{ m.estado_pago === "pagado" ? "Pagado" : "Pendiente" }}</span></td>
              <td><a :href="urlDocumento(m.comprobante)" target="_blank" rel="noopener">Factura</a>
                <template v-if="m.comprobante_pago"> · <a :href="urlDocumento(m.comprobante_pago)" target="_blank" rel="noopener">Pago</a></template></td>
              <td class="n">{{ dinero(m.monto) }}</td>
              <td>
                <template v-if="m.estado_pago === 'pendiente' && !cerrado">
                  <label v-if="pagando !== m.id" class="btn" style="padding:3px 10px" @click="pagando = m.id; errPago = ''">Registrar pago</label>
                  <span v-else style="display:inline-flex;gap:6px;align-items:center">
                    <input type="file" accept=".pdf,.jpg,.jpeg,.png" style="max-width:190px" @change="pagar(m, $event.target.files[0])" />
                    <button class="btn" style="padding:3px 8px" @click="pagando = null">✕</button>
                  </span>
                  <div v-if="pagando === m.id" class="small" :style="{ color: errPago ? '#b42f2f' : '#6b778a' }">{{ errPago || "Adjunte el comprobante de pago (CR-02)" }}</div>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <section v-if="libro.garantias.length" class="card" style="margin-bottom:14px">
        <div class="hd"><h3>Depósitos de garantía</h3><span class="muted small">No suman a los ingresos ni su devolución resta a la utilidad (CR-01)</span></div>
        <div class="bd">
          <div v-for="g in libro.garantias" :key="g.id" class="it" style="cursor:default">
            <div class="nm">Contrato {{ g.contrato }} · {{ g.inquilino }} · depósito {{ dinero(g.monto) }}</div>
            <div class="sub">Recibido el {{ fecha(g.fecha_recepcion) }} ·
              <template v-if="g.fecha_devolucion">devuelto {{ dinero(g.monto_devuelto) }} el {{ fecha(g.fecha_devolucion) }}
                <template v-if="g.motivo_diferencia"> · retenido {{ dinero(g.monto - g.monto_devuelto) }}: {{ g.motivo_diferencia }}</template>
                · <a :href="urlDocumento(g.comprobante)" target="_blank" rel="noopener">comprobante</a></template>
              <template v-else>retenido · contrato {{ ESTADO_CONTRATO[g.estado_contrato].toLowerCase() }}</template></div>
            <button v-if="!g.fecha_devolucion && devolviendo !== g.id" class="btn" style="margin-top:6px" @click="abrirDevolucion(g)">Registrar devolución</button>
            <form v-if="devolviendo === g.id" class="lock" style="margin-top:8px" @submit.prevent="devolver(g)" novalidate>
              <b>Devolución de la garantía (RF-23)</b>
              <div class="form" style="margin-top:8px">
                <Campo etiqueta="Fecha de devolución" obligatorio :error="errDev.fecha_devolucion"><input v-model="dev.fecha_devolucion" type="date" /></Campo>
                <Campo etiqueta="Monto devuelto" obligatorio :error="errDev.monto_devuelto" :ayuda="`Depósito: ${dinero(g.monto)}`">
                  <input v-model="dev.monto_devuelto" type="number" min="0" step="0.01" /></Campo>
                <Campo v-if="Number(dev.monto_devuelto) < Number(g.monto)" etiqueta="Motivo de la diferencia" obligatorio full :error="errDev.motivo_diferencia"
                       :ayuda="`Se retienen ${dinero(g.monto - (Number(dev.monto_devuelto) || 0))}`">
                  <input v-model.trim="dev.motivo_diferencia" placeholder="Daños, deudas pendientes, cláusula aplicada…" /></Campo>
                <Campo etiqueta="Comprobante" obligatorio full :error="errDev.comprobante" ayuda="PDF, JPG o PNG">
                  <input type="file" accept=".pdf,.jpg,.jpeg,.png" @change="dev.comprobante = $event.target.files[0]" /></Campo>
              </div>
              <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:8px">
                <button type="button" class="btn" @click="devolviendo = null">Cancelar</button><button class="btn pri">Guardar devolución</button></div>
            </form>
          </div>
        </div>
      </section>

      <p class="muted small">Utilidad neta mensual = ingresos brutos ({{ dinero(libro.totales.ingresos) }}) − comisión del administrador
        ({{ dinero(libro.totales.comision) }}) − egresos operativos ({{ dinero(libro.totales.egresos) }}) = <b>{{ dinero(libro.totales.utilidad) }}</b> (RN-10).
        La comisión se liquida con el informe mensual en I2.</p>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import cliente from "../api/cliente";
import { erroresDeCampo, mensajeGeneral } from "../api/errores";
import Campo from "../components/Campo.vue";
import { ESTADO_CONTRATO, MODALIDAD_CORTA, dinero, fecha, hoyLocal, urlDocumento } from "../etiquetas";

const TIPO_INGRESO = { canon: "Canon de arrendamiento" };
const TIPO_EGRESO = { servicio_basico: "Servicios básicos", alicuota: "Alícuotas", mantenimiento: "Mantenimiento",
  reparacion: "Reparaciones", reposicion: "Reposiciones" };
const NOMBRES_MES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"];

const route = useRoute();
const router = useRouter();
const hoy = hoyLocal();
const propiedades = ref([]);
const propiedadId = ref(null);
const periodoClave = ref(hoy.slice(0, 7));
const libro = ref(null);
const error = ref("");
const exito = ref("");
const form = ref(false);
const guardando = ref(false);
const f = reactive({});
const err = reactive({});
const pagando = ref(null);
const errPago = ref("");
const devolviendo = ref(null);
const dev = reactive({});
const errDev = reactive({});

// Meses desde enero de 2026 hasta el actual (el más reciente primero).
const meses = computed(() => {
  const lista = [];
  let [a, m] = hoy.slice(0, 7).split("-").map(Number);
  while (a > 2026 || (a === 2026 && m >= 1)) {
    lista.push({ clave: `${a}-${String(m).padStart(2, "0")}`, nombre: `${NOMBRES_MES[m - 1]} ${a}` });
    if (--m === 0) { m = 12; a -= 1; }
  }
  return lista;
});
const nombrePeriodo = computed(() => meses.value.find((m) => m.clave === periodoClave.value)?.nombre.toLowerCase() || "");
const temporal = computed(() => libro.value?.propiedad.modalidad === "temporal");
const cerrado = computed(() => libro.value?.periodo.estado === "cerrado");
const limites = computed(() => {
  const [a, m] = periodoClave.value.split("-").map(Number);
  const ultimo = new Date(a, m, 0).getDate();
  return { min: `${periodoClave.value}-01`, max: `${periodoClave.value}-${String(ultimo).padStart(2, "0")}` };
});
const limpiar = (o) => Object.keys(o).forEach((k) => delete o[k]);

function abrirForm() {
  limpiar(err);
  error.value = "";
  exito.value = "";
  const fechaDef = hoy.startsWith(periodoClave.value) ? hoy : limites.value.min;
  Object.assign(f, { naturaleza: "egreso", tipo: "servicio_basico", monto: "", fecha: fechaDef, fecha_vencimiento: "",
    estado_pago: "pendiente", comprobante: null, comprobante_pago: null });
  form.value = true;
}

async function cargar() {
  error.value = "";
  if (!propiedadId.value) return;
  const [anio, mes] = periodoClave.value.split("-").map(Number);
  try {
    libro.value = (await cliente.get(`/propiedades/${propiedadId.value}/libro/`, { params: { anio, mes } })).data;
  } catch (e) {
    libro.value = null;
    error.value = mensajeGeneral(e);
  }
}

async function guardar() {
  limpiar(err);
  error.value = "";
  if (!(Number(f.monto) > 0)) err.monto = "Debe ser mayor que 0";
  if (!f.fecha) err.fecha = "Campo obligatorio";
  if (f.naturaleza === "egreso" && !f.fecha_vencimiento) err.fecha_vencimiento = "Campo obligatorio";
  if (!f.comprobante) err.comprobante = "Adjunte el comprobante: sin él no se guarda (RF-13)";
  if (f.naturaleza === "egreso" && f.estado_pago === "pagado" && !f.comprobante_pago) err.comprobante_pago = "Adjunte el comprobante de pago (CR-02)";
  if (Object.keys(err).length) return;
  const datos = new FormData();
  Object.entries(f).forEach(([k, v]) => {
    if (v === null || v === "") return;
    if (f.naturaleza === "ingreso" && ["fecha_vencimiento", "estado_pago", "comprobante_pago"].includes(k)) return;
    datos.append(k, v);
  });
  guardando.value = true;
  try {
    libro.value = (await cliente.post(`/periodos/${libro.value.periodo.id}/movimientos/`, datos)).data;
    form.value = false;
    exito.value = "Movimiento registrado.";
  } catch (e) {
    Object.assign(err, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  } finally {
    guardando.value = false;
  }
}

async function pagar(m, archivo) {
  if (!archivo) return;
  error.value = "";
  const datos = new FormData();
  datos.append("comprobante_pago", archivo);
  try {
    libro.value = (await cliente.post(`/egresos/${m.id}/pago/`, datos)).data;
    pagando.value = null;
    exito.value = "Pago registrado.";
  } catch (e) {
    errPago.value = Object.values(erroresDeCampo(e))[0] || mensajeGeneral(e);
  }
}

function abrirDevolucion(g) {
  limpiar(errDev);
  Object.assign(dev, { fecha_devolucion: hoy, monto_devuelto: g.monto, motivo_diferencia: "", comprobante: null });
  devolviendo.value = g.id;
}

async function devolver(g) {
  limpiar(errDev);
  error.value = "";
  if (Number(dev.monto_devuelto) > Number(g.monto)) errDev.monto_devuelto = "No puede superar el depósito";
  if (Number(dev.monto_devuelto) < Number(g.monto) && !dev.motivo_diferencia) errDev.motivo_diferencia = "Explique la diferencia";
  if (!dev.comprobante) errDev.comprobante = "Adjunte el comprobante";
  if (Object.keys(errDev).length) return;
  const datos = new FormData();
  Object.entries(dev).forEach(([k, v]) => { if (v !== null && v !== "") datos.append(k, v); });
  try {
    await cliente.post(`/garantias/${g.id}/devolucion/`, datos);
    devolviendo.value = null;
    exito.value = "Devolución de la garantía registrada.";
    await cargar();
  } catch (e) {
    Object.assign(errDev, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  }
}

watch([propiedadId, periodoClave], () => {
  form.value = false;
  devolviendo.value = null;
  exito.value = "";
  router.replace({ query: { propiedad: propiedadId.value, periodo: periodoClave.value } });
  cargar();
});

onMounted(async () => {
  try {
    propiedades.value = (await cliente.get("/finanzas/propiedades/")).data;
    if (meses.value.some((m) => m.clave === route.query.periodo)) periodoClave.value = route.query.periodo;
    const pedida = Number(route.query.propiedad);
    propiedadId.value = (propiedades.value.find((p) => p.id === pedida) || propiedades.value[0])?.id ?? null;
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
});
</script>
