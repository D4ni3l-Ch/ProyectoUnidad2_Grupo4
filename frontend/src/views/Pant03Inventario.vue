<!-- PANT-03 Inventario valorado y novedades · RF-08 a RF-10; RN-08 · API-05 · UC-08, UC-09 -->
<template>
  <div class="page">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:14px">
      <div class="f" style="display:flex;align-items:center;gap:8px">
        <label style="margin:0">Propiedad</label>
        <select v-model="propiedadId" style="min-width:340px">
          <option v-for="p in propiedades" :key="p.id" :value="p.id">
            {{ p.codigo }} · {{ p.nombre }} ({{ MODALIDAD_CORTA[p.modalidad] }}{{ p.amoblada ? ", amoblada" : "" }})</option>
        </select>
      </div>
      <span v-if="datos" class="muted small" style="margin-left:auto">Responsable de daños en esta propiedad:
        {{ RESPONSABLE[datos.responsable_propuesto].toLowerCase() }} (RN-08)</span>
    </div>
    <div v-if="error" class="alerta">{{ error }}</div>

    <div v-if="datos && !datos.propiedad.amoblada" class="card"><div class="vacio">
      <b>{{ datos.propiedad.codigo }} {{ datos.propiedad.nombre }} no está amoblada.</b><br />El inventario valorado aplica solo a
      propiedades amobladas (RN-08). Si la propiedad pasa a amoblada, actualice su ficha y luego agregue los ítems.<br />
      <RouterLink class="btn" style="margin-top:10px;display:inline-block" :to="`/propiedades/${datos.propiedad.id}/editar`">Ir a la ficha</RouterLink>
    </div></div>

    <template v-else-if="datos">
      <div class="kpis">
        <div class="kpi"><span>Valor del equipamiento activo</span><b>{{ dinero(datos.valor_activo) }}</b></div>
        <div class="kpi"><span>Ítems activos</span><b>{{ datos.items_activos }}</b></div>
        <div class="kpi"><span>Dados de baja</span><b>{{ datos.dados_de_baja }}</b></div>
        <div class="kpi"><span>Pérdidas registradas</span><b>{{ dinero(datos.perdidas) }}</b></div>
      </div>
      <div v-if="danados.length" class="lock small" style="margin-bottom:12px">
        {{ danados.map((i) => i.descripcion).join(", ") }}: en estado Dañado y todavía suma al valor activo. Si no tiene
        reparación, regístrelo como pérdida para darlo de baja.
      </div>

      <section class="card" style="margin-bottom:14px">
        <div class="hd"><h3>Inventario valorado</h3>
          <button v-if="!formItem" class="btn pri" @click="abrirItem(null)">+ Ítem</button></div>
        <form v-if="formItem" class="bd" style="background:#f7faff;border-bottom:1px solid #e1e6ee" @submit.prevent="guardarItem" novalidate>
          <div class="form" style="grid-template-columns:2fr 1fr 1fr 1fr">
            <Campo etiqueta="Descripción" obligatorio :error="err.descripcion"><input v-model.trim="fi.descripcion" /></Campo>
            <Campo etiqueta="Categoría" obligatorio :error="err.categoria">
              <input v-model.trim="fi.categoria" list="categorias" placeholder="Muebles, Menaje…" />
              <datalist id="categorias"><option v-for="c in CATEGORIAS" :key="c" :value="c" /></datalist>
            </Campo>
            <Campo etiqueta="Cantidad" obligatorio :error="err.cantidad"><input v-model.number="fi.cantidad" type="number" min="1" /></Campo>
            <Campo etiqueta="Precio unitario" obligatorio :error="err.precio_unitario">
              <input v-model="fi.precio_unitario" type="number" min="0.01" step="0.01" /></Campo>
            <Campo etiqueta="Estado de conservación" obligatorio :error="err.estado">
              <select v-model="fi.estado"><option v-for="(t, k) in ESTADO_ITEM" :key="k" :value="k">{{ t }}</option></select></Campo>
            <Campo etiqueta="Fecha de registro" obligatorio :error="err.fecha_registro"><input v-model="fi.fecha_registro" type="date" /></Campo>
            <Campo etiqueta="Observaciones" style="grid-column:span 2"><input v-model.trim="fi.observaciones" placeholder="Opcional" /></Campo>
          </div>
          <div style="display:flex;align-items:center;gap:10px;margin-top:10px">
            <span class="muted small">Subtotal {{ fi.cantidad || 0 }} × {{ dinero(fi.precio_unitario || 0) }} = <b>{{ dinero(subtotal) }}</b>;
              {{ fi.estado === "baja" ? "no suma al equipamiento activo" : "suma al equipamiento activo (RF-09)" }}</span>
            <button type="button" class="btn" style="margin-left:auto" @click="formItem = null">Cancelar</button>
            <button class="btn pri" :disabled="guardando">Guardar ítem</button>
          </div>
        </form>
        <div v-if="!datos.items.length && !formItem" class="vacio">Aún no hay ítems. Agregue los bienes y enseres de la propiedad.</div>
        <table v-else-if="datos.items.length" class="tabla">
          <thead><tr><th>Descripción</th><th>Categoría</th><th class="n">Cant.</th><th class="n">Precio unit.</th><th class="n">Subtotal</th>
            <th>Estado</th><th>Registro</th><th>Observaciones</th><th></th></tr></thead>
          <tbody>
            <tr v-for="i in datos.items" :key="i.id" :class="{ off: i.estado === 'baja' }">
              <td class="desc">{{ i.descripcion }}</td><td>{{ i.categoria }}</td><td class="n">{{ i.cantidad }}</td>
              <td class="n">{{ dinero(i.precio_unitario) }}</td><td class="n">{{ i.estado === "baja" ? "—" : dinero(i.subtotal) }}</td>
              <td><span class="b" :class="CLASE_ITEM[i.estado]">{{ ESTADO_ITEM[i.estado] }}</span></td>
              <td>{{ fecha(i.fecha_registro) }}</td><td class="small">{{ i.observaciones }}</td>
              <td><button v-if="i.estado !== 'baja'" class="btn" style="padding:3px 10px" @click="abrirItem(i)">Editar</button></td>
            </tr>
          </tbody>
          <tfoot><tr><td colspan="4"><b>Equipamiento activo</b> (sin dados de baja)</td><td class="n"><b>{{ dinero(datos.valor_activo) }}</b></td><td colspan="4"></td></tr></tfoot>
        </table>
      </section>

      <section class="card">
        <div class="hd"><h3>Novedades: daños y pérdidas</h3></div>
        <div class="bd">
          <div v-for="n in datos.novedades" :key="n.id" class="it" style="cursor:default">
            <div class="nm">{{ n.item_descripcion }} · {{ TIPO_NOVEDAD[n.tipo] }} · pérdida {{ dinero(n.monto_perdida) }}</div>
            <div class="sub">{{ fecha(n.fecha) }} · responsable: {{ RESPONSABLE[n.responsable] }} · {{ n.descripcion }}</div>
          </div>
          <p v-if="!datos.novedades.length" class="muted small">Sin novedades registradas.</p>
          <form v-if="activos.length" style="margin-top:12px" @submit.prevent="guardarNovedad" novalidate>
            <div v-if="exito" class="exito">{{ exito }}</div>
            <div class="form">
              <Campo etiqueta="Ítem" obligatorio :error="errN.item">
                <select v-model="fn.item"><option value="">Elija un ítem…</option>
                  <option v-for="i in activos" :key="i.id" :value="i.id">{{ i.descripcion }} ({{ ESTADO_ITEM[i.estado] }})</option></select></Campo>
              <Campo etiqueta="Tipo de novedad" obligatorio>
                <select v-model="fn.tipo"><option v-for="(t, k) in TIPO_NOVEDAD" :key="k" :value="k">{{ t }}</option></select></Campo>
              <Campo etiqueta="Monto de pérdida" obligatorio :error="errN.monto_perdida">
                <input v-model="fn.monto_perdida" type="number" min="0.01" step="0.01" /></Campo>
              <Campo etiqueta="Responsable" obligatorio ayuda="Propuesto según la modalidad">
                <select v-model="fn.responsable"><option v-for="(t, k) in RESPONSABLE" :key="k" :value="k">{{ t }}</option></select></Campo>
              <Campo etiqueta="Fecha" obligatorio :error="errN.fecha"><input v-model="fn.fecha" type="date" /></Campo>
              <Campo etiqueta="Observación" obligatorio full :error="errN.descripcion">
                <textarea v-model.trim="fn.descripcion" rows="2" placeholder="Qué pasó y cómo se detectó" /></Campo>
              <div class="full" style="text-align:right"><button class="btn pri" :disabled="guardando">Registrar novedad</button></div>
            </div>
          </form>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import cliente from "../api/cliente";
import { erroresDeCampo, mensajeGeneral } from "../api/errores";
import Campo from "../components/Campo.vue";
import { MODALIDAD_CORTA, dinero, fecha, hoyLocal } from "../etiquetas";

const ESTADO_ITEM = { nuevo: "Nuevo", bueno: "Bueno", regular: "Regular", danado: "Dañado", baja: "Dado de baja" };
const CLASE_ITEM = { nuevo: "b-ok", bueno: "b-ok", regular: "b-info", danado: "b-tmp", baja: "b-err" };
const TIPO_NOVEDAD = { dano: "Daño", baja: "Pérdida (da de baja el ítem)" };
const RESPONSABLE = { administrador_externo: "Administrador externo", propietario: "Propietario" };
const CATEGORIAS = ["Muebles", "Electrodomésticos", "Electrónica", "Menaje", "Lencería", "Decoración"];
const hoy = hoyLocal;

const route = useRoute();
const router = useRouter();
const propiedades = ref([]);
const propiedadId = ref(null);
const datos = ref(null);
const error = ref("");
const exito = ref("");
const guardando = ref(false);
const formItem = ref(null);
const fi = reactive({});
const err = reactive({});
const fn = reactive({ item: "", tipo: "dano", monto_perdida: "", responsable: "", fecha: hoy(), descripcion: "" });
const errN = reactive({});

const subtotal = computed(() => (Number(fi.cantidad) || 0) * (Number(fi.precio_unitario) || 0));
const activos = computed(() => (datos.value?.items || []).filter((i) => i.estado !== "baja"));
const danados = computed(() => activos.value.filter((i) => i.estado === "danado"));
const limpiar = (o) => Object.keys(o).forEach((k) => delete o[k]);

function abrirItem(i) {
  limpiar(err);
  Object.assign(fi, i ? { ...i, observaciones: i.observaciones || "" }
    : { id: null, descripcion: "", categoria: "", cantidad: 1, precio_unitario: "", estado: "nuevo", fecha_registro: hoy(), observaciones: "" });
  formItem.value = i ? "editar" : "nuevo";
}

async function cargar() {
  error.value = "";
  if (!propiedadId.value) return;
  try {
    datos.value = (await cliente.get(`/propiedades/${propiedadId.value}/inventario/`)).data;
    fn.responsable = datos.value.responsable_propuesto;
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
}

async function guardarItem() {
  limpiar(err);
  error.value = "";
  if (!fi.descripcion) err.descripcion = "Campo obligatorio";
  if (!fi.categoria) err.categoria = "Campo obligatorio";
  if (!(fi.cantidad >= 1)) err.cantidad = "Debe ser mayor que 0";
  if (!(Number(fi.precio_unitario) > 0)) err.precio_unitario = "Debe ser mayor que 0";
  if (Object.keys(err).length) return;
  guardando.value = true;
  const cuerpo = { ...fi, observaciones: fi.observaciones || null };
  try {
    datos.value = (fi.id ? await cliente.put(`/inventario/${fi.id}/`, cuerpo)
      : await cliente.post(`/propiedades/${propiedadId.value}/inventario/`, cuerpo)).data;
    formItem.value = null;
  } catch (e) {
    Object.assign(err, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  } finally {
    guardando.value = false;
  }
}

async function guardarNovedad() {
  limpiar(errN);
  error.value = "";
  exito.value = "";
  if (!fn.item) errN.item = "Elija el ítem";
  if (!(Number(fn.monto_perdida) > 0)) errN.monto_perdida = "Debe ser mayor que 0";
  if (!fn.descripcion) errN.descripcion = "Campo obligatorio";
  if (Object.keys(errN).length) return;
  guardando.value = true;
  try {
    datos.value = (await cliente.post(`/inventario/${fn.item}/novedades/`, fn)).data;
    exito.value = fn.tipo === "baja" ? "Pérdida registrada: el ítem quedó dado de baja." : "Daño registrado.";
    Object.assign(fn, { item: "", tipo: "dano", monto_perdida: "", fecha: hoy(), descripcion: "" });
  } catch (e) {
    Object.assign(errN, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  } finally {
    guardando.value = false;
  }
}

watch(propiedadId, (id) => {
  formItem.value = null;
  exito.value = "";
  router.replace({ query: { propiedad: id } });
  cargar();
});

onMounted(async () => {
  try {
    propiedades.value = (await cliente.get("/propiedades/")).data;
    const pedida = Number(route.query.propiedad);
    propiedadId.value = (propiedades.value.find((p) => p.id === pedida) || propiedades.value.find((p) => p.amoblada)
      || propiedades.value[0])?.id ?? null;
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
});
</script>
