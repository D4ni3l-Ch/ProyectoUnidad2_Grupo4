<!-- PANT-09 Registro de propiedad · RF-02, RF-03; RN-03, RN-06; RNF-05 · API-02 · UC-03, UC-04 -->
<template>
  <div class="page">
    <div v-if="error" class="alerta">{{ error }}</div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-bottom:12px">
      <RouterLink class="btn" to="/propiedades">Cancelar</RouterLink>
      <button class="btn pri" :disabled="guardando" @click="guardar">{{ guardando ? "Guardando…" : "Guardar" }}</button>
    </div>
    <div style="display:grid;grid-template-columns:1fr 330px;gap:16px;align-items:start">
      <div>
        <section class="card sec"><div class="hd"><h3><span class="num">1</span>Identificación</h3></div>
          <div class="bd form">
            <Campo etiqueta="Código" obligatorio :error="err.codigo" :ayuda="nuevo ? 'Siguiente código libre' : ''">
              <input v-model.trim="f.codigo" @blur="validar('codigo')" />
            </Campo>
            <Campo etiqueta="Tipo" obligatorio :error="err.tipo">
              <select v-model="f.tipo"><option v-for="(t, k) in TIPO" :key="k" :value="k">{{ t }}</option></select>
            </Campo>
            <Campo etiqueta="Nombre" obligatorio full :error="err.nombre">
              <input v-model.trim="f.nombre" placeholder="Ej.: Departamento La Carolina" @blur="validar('nombre')" />
            </Campo>
            <Campo etiqueta="Dirección" obligatorio full :error="err.direccion">
              <input v-model.trim="f.direccion" placeholder="Calle, número y sector" @blur="validar('direccion')" />
            </Campo>
          </div>
        </section>

        <section class="card sec"><div class="hd"><h3><span class="num">2</span>Modalidad, estado y amoblado</h3></div>
          <div class="bd form">
            <Campo etiqueta="Modalidad de renta" obligatorio full :error="err.modalidad">
              <div class="chips">
                <button v-for="(t, k) in MODALIDAD" :key="k" type="button" class="chip" :class="{ on: f.modalidad === k }"
                        @click="f.modalidad = k">{{ t }}</button>
              </div>
            </Campo>
            <div v-if="cambiaModalidad" class="full lock">
              <b>Cambio de modalidad: {{ MODALIDAD_CORTA[original.modalidad] }} → {{ MODALIDAD_CORTA[f.modalidad] }}.</b>
              Si la propiedad tiene un contrato vigente, el sistema no permitirá el cambio hasta registrar su conclusión (RF-03, RN-06).
              <div class="form" style="margin-top:10px">
                <Campo etiqueta="Fecha efectiva del cambio" obligatorio :error="err.fecha_cambio">
                  <input v-model="f.fecha_cambio" type="date" />
                </Campo>
              </div>
            </div>
            <Campo etiqueta="Estado" obligatorio :error="err.estado">
              <select v-model="f.estado"><option v-for="(t, k) in ESTADO" :key="k" :value="k">{{ t }}</option></select>
            </Campo>
            <Campo etiqueta="Condición de amoblado">
              <label style="display:flex;gap:8px;align-items:center;font-weight:400">
                <input v-model="f.amoblada" type="checkbox" style="width:auto" /> Amoblada: llevará inventario valorado (RN-08)
              </label>
            </Campo>
          </div>
        </section>

        <section class="card sec"><div class="hd"><h3><span class="num">3</span>Características (RN-03)</h3></div>
          <div class="bd form" style="grid-template-columns:repeat(3,1fr)">
            <Campo etiqueta="Metros cuadrados" obligatorio :error="err.metros_cuadrados">
              <input v-model="f.metros_cuadrados" type="number" min="0.01" step="0.01" @blur="validar('metros_cuadrados')" />
            </Campo>
            <Campo etiqueta="Espacios" obligatorio :error="err.espacios">
              <input v-model.number="f.espacios" type="number" min="0" @blur="validar('espacios')" />
            </Campo>
            <Campo etiqueta="Habitaciones" obligatorio :error="err.habitaciones">
              <input v-model.number="f.habitaciones" type="number" min="0" @blur="validar('habitaciones')" />
            </Campo>
            <Campo etiqueta="Tipo de cerraduras" obligatorio full :error="err.tipo_cerraduras">
              <input v-model.trim="f.tipo_cerraduras" placeholder="Ej.: electrónica con código" @blur="validar('tipo_cerraduras')" />
            </Campo>
            <Campo etiqueta="Infraestructura" obligatorio full :error="err.infraestructura">
              <textarea v-model.trim="f.infraestructura" rows="2" placeholder="Ascensor, parqueadero, jardín…" @blur="validar('infraestructura')" />
            </Campo>
          </div>
        </section>

        <section class="card sec"><div class="hd"><h3><span class="num">4</span>Propietarios</h3></div>
          <div class="bd">
            <div class="chips">
              <span v-for="id in f.propietarios" :key="id" class="chip on">
                {{ nombrePropietario(id) }} <a href="#" @click.prevent="quitar(id)">✕</a>
              </span>
              <select v-model="agregar" style="border:1px solid #cfd6e2;border-radius:6px;padding:5px 8px" @change="agregarPropietario">
                <option value="">+ Agregar propietario…</option>
                <option v-for="o in disponibles" :key="o.id" :value="o.id">{{ o.nombre }}</option>
              </select>
            </div>
            <div v-if="err.propietarios" class="f bad"><span class="msg">{{ err.propietarios }}</span></div>
            <p v-else class="muted small" style="margin:8px 0 0">Una propiedad puede tener varios propietarios; cualquiera
              de ellos ve sus datos y puede cerrar el mes (CR-06).</p>
          </div>
        </section>
      </div>

      <aside>
        <div v-if="nuevo" class="card"><div class="hd"><h3>Después de registrarla</h3></div>
          <div class="bd small">
            <p>1. Registrar el contrato notariado en la ficha (PANT-02).</p>
            <p>2. Si es amoblada, cargar su inventario (PANT-03).</p>
            <p class="muted">El portafolio inicia con 10 propiedades y admite nuevas adquisiciones (RN-03).</p>
          </div>
        </div>
        <template v-else>
          <div class="card" style="margin-bottom:14px"><div class="hd"><h3>Historial de modalidad</h3></div>
            <div class="bd tl">
              <div v-for="h in original.historial_modalidad" :key="h.desde + h.modalidad" class="ev">
                <b>{{ MODALIDAD_CORTA[h.modalidad] }}</b>
                <span>desde {{ fecha(h.desde) }}{{ h.hasta ? ` hasta ${fecha(h.hasta)}` : " (actual)" }}</span>
              </div>
            </div>
          </div>
          <div class="card" style="border-color:#f3b9b9"><div class="hd"><h3 style="color:#b42f2f">Eliminar propiedad</h3></div>
            <div class="bd small">
              <p style="margin-top:0">La propiedad no se borra: se marca como inactiva y su historial se conserva.</p>
              <button class="btn dan" style="width:100%" @click="darDeBaja">Marcar como inactiva</button>
            </div>
          </div>
        </template>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import cliente from "../api/cliente";
import { erroresDeCampo, mensajeGeneral } from "../api/errores";
import Campo from "../components/Campo.vue";
import { ESTADO, MODALIDAD, MODALIDAD_CORTA, TIPO, fecha } from "../etiquetas";
import { sesion } from "../sesion";

const props = defineProps({ id: String });
const router = useRouter();
const nuevo = !props.id;
const hoy = new Date().toISOString().slice(0, 10);

const f = reactive({
  codigo: "", tipo: "departamento", nombre: "", direccion: "", modalidad: "tradicional", estado: "disponible",
  amoblada: false, metros_cuadrados: "", espacios: 0, habitaciones: 0, tipo_cerraduras: "", infraestructura: "",
  propietarios: [], fecha_cambio: hoy,
});
const original = ref({ historial_modalidad: [] });
const opciones = ref([]);
const err = reactive({});
const error = ref("");
const guardando = ref(false);
const agregar = ref("");

const cambiaModalidad = computed(() => !nuevo && original.value.modalidad && f.modalidad !== original.value.modalidad);
const disponibles = computed(() => opciones.value.filter((o) => !f.propietarios.includes(o.id)));
const nombrePropietario = (id) => opciones.value.find((o) => o.id === id)?.nombre || `#${id}`;

const OBLIGATORIOS = ["codigo", "nombre", "direccion", "tipo_cerraduras", "infraestructura"];
function validar(campo) {
  delete err[campo];
  if (OBLIGATORIOS.includes(campo) && !f[campo]) err[campo] = "Campo obligatorio";
  if (campo === "metros_cuadrados" && !(Number(f.metros_cuadrados) > 0)) err[campo] = "Debe ser mayor que 0";
  if (["espacios", "habitaciones"].includes(campo) && !(Number(f[campo]) >= 0)) err[campo] = "No puede ser negativo";
}
function agregarPropietario() {
  if (agregar.value) f.propietarios.push(agregar.value);
  agregar.value = "";
  delete err.propietarios;
}
function quitar(id) { f.propietarios = f.propietarios.filter((x) => x !== id); }

async function guardar() {
  [...OBLIGATORIOS, "metros_cuadrados", "espacios", "habitaciones"].forEach(validar);
  if (Object.keys(err).length) { error.value = "Revise los campos marcados."; return; }
  guardando.value = true;
  error.value = "";
  const datos = { ...f };
  if (!cambiaModalidad.value) delete datos.fecha_cambio;
  try {
    const { data } = nuevo
      ? await cliente.post("/propiedades/", datos)
      : await cliente.put(`/propiedades/${props.id}/`, datos);
    router.push({ path: "/propiedades", query: { sel: data.id } });
  } catch (e) {
    Object.assign(err, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  } finally {
    guardando.value = false;
  }
}

async function darDeBaja() {
  if (!window.confirm("¿Marcar esta propiedad como inactiva? Dejará de aparecer en la cartera.")) return;
  try {
    await cliente.delete(`/propiedades/${props.id}/`);
    router.push("/propiedades");
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
}

onMounted(async () => {
  try {
    opciones.value = (await cliente.get("/propiedades/propietarios/")).data;
    if (nuevo) {
      f.codigo = (await cliente.get("/propiedades/siguiente-codigo/")).data.codigo;
      // Un Propietario que registra queda como dueño (la API también lo garantiza).
      if (sesion.usuario?.propietario_id) f.propietarios = [sesion.usuario.propietario_id];
    } else {
      const { data } = await cliente.get(`/propiedades/${props.id}/`);
      original.value = data;
      Object.keys(f).forEach((k) => { if (k in data) f[k] = data[k]; });
    }
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
});
</script>
