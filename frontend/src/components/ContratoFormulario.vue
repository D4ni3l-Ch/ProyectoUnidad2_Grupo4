<!-- Formulario de contrato de PANT-02 · RF-04, RF-07; RN-04, RN-11 · API-03.
     Cambia según el tipo: el depósito de garantía solo se pide en arrendamiento. -->
<template>
  <form class="card" style="margin-top:12px" @submit.prevent="guardar" novalidate>
    <div class="hd">
      <h3>{{ anterior ? `Renovar ${anterior.codigo}` : `Nuevo contrato de ${TIPO_CONTRATO[tipo].toLowerCase()}` }}</h3>
      <div style="display:flex;gap:8px">
        <button type="button" class="btn" @click="$emit('cerrar')">Cancelar</button>
        <button class="btn pri" :disabled="guardando">{{ guardando ? "Guardando…" : "Guardar" }}</button>
      </div>
    </div>
    <div class="bd">
      <div v-if="error" class="alerta">{{ error }}</div>
      <p v-if="anterior" class="muted small" style="margin-top:0">La renovación se guarda como un contrato nuevo; el
        {{ anterior.codigo }} se conserva sin cambios (RF-07). Debe empezar después del {{ fecha(anterior.fecha_fin) }}.</p>
      <div class="form" style="grid-template-columns:repeat(3,1fr)">
        <Campo etiqueta="Fecha de firma" obligatorio :error="err.fecha_firma"><input v-model="f.fecha_firma" type="date" /></Campo>
        <Campo etiqueta="Inicio" obligatorio :error="err.fecha_inicio"><input v-model="f.fecha_inicio" type="date" /></Campo>
        <Campo etiqueta="Fin" obligatorio :error="err.fecha_fin"><input v-model="f.fecha_fin" type="date" /></Campo>

        <template v-if="tipo === 'renta_fija'">
          <Campo etiqueta="Inquilino" :obligatorio="!anterior" :error="err.inquilino_nombre"
                 :ayuda="anterior ? `Vacío: sigue ${anterior.inquilino.nombre}` : ''">
            <input v-model.trim="f.inquilino_nombre" />
          </Campo>
          <Campo etiqueta="Correo del inquilino" ayuda="Opcional (RN-11)" :error="err.inquilino_correo">
            <input v-model.trim="f.inquilino_correo" type="email" />
          </Campo>
          <Campo etiqueta="Canon mensual" obligatorio :error="err.canon_mensual">
            <input v-model="f.canon_mensual" type="number" min="0.01" step="0.01" />
          </Campo>
          <Campo etiqueta="Depósito de garantía" :obligatorio="!anterior" :error="err.garantia_monto"
                 ayuda="Es un depósito, no un ingreso (CR-01)">
            <input v-model="f.garantia_monto" type="number" min="0.01" step="0.01" />
          </Campo>
          <Campo etiqueta="Garantía recibida el" :obligatorio="!!f.garantia_monto" :error="err.garantia_fecha_recepcion">
            <input v-model="f.garantia_fecha_recepcion" type="date" />
          </Campo>
        </template>

        <template v-else>
          <Campo etiqueta="Administrador externo" :obligatorio="!anterior" :error="err.administrador_nombre"
                 :ayuda="anterior ? `Vacío: sigue ${anterior.administrador.nombre}` : 'Ej.: Andes Rentals'">
            <input v-model.trim="f.administrador_nombre" />
          </Campo>
          <Campo etiqueta="Contacto" ayuda="Opcional"><input v-model.trim="f.administrador_contacto" /></Campo>
          <Campo etiqueta="Comisión" obligatorio :error="err.porcentaje_comision || err.monto_fijo">
            <div class="chips">
              <button v-for="p in ['20', '25', '30']" :key="p" type="button" class="chip" :class="{ on: f.porcentaje_comision === p }"
                      @click="f.porcentaje_comision = p; f.monto_fijo = ''">{{ p }} %</button>
              <button type="button" class="chip" :class="{ on: usaMontoFijo }" @click="usaMontoFijo = true; f.porcentaje_comision = ''">
                Monto fijo</button>
            </div>
            <input v-if="usaMontoFijo" v-model="f.monto_fijo" type="number" min="0.01" step="0.01" placeholder="Monto mensual"
                   style="margin-top:6px" />
          </Campo>
        </template>

        <Campo etiqueta="Cláusulas de terminación" obligatorio full :error="err.clausulas_terminacion">
          <textarea v-model.trim="f.clausulas_terminacion" rows="2" placeholder="Plazos de aviso, penalidades, entrega del inmueble…" />
        </Campo>
        <Campo etiqueta="Contrato notariado escaneado (PDF, máximo 10 MB)" obligatorio full :error="err.archivo">
          <input type="file" accept="application/pdf,.pdf" @change="f.archivo = $event.target.files[0]" />
        </Campo>
      </div>
    </div>
  </form>
</template>

<script setup>
import { reactive, ref } from "vue";
import cliente from "../api/cliente";
import { erroresDeCampo, mensajeGeneral } from "../api/errores";
import { TIPO_CONTRATO, fecha } from "../etiquetas";
import Campo from "./Campo.vue";

const props = defineProps({ propiedad: Object, anterior: Object });
const emit = defineEmits(["cerrar", "guardado"]);
const tipo = props.anterior?.tipo || (props.propiedad.modalidad === "tradicional" ? "renta_fija" : "renta_temporal");

const f = reactive({
  fecha_firma: "", fecha_inicio: "", fecha_fin: "", clausulas_terminacion: props.anterior?.clausulas_terminacion || "",
  inquilino_nombre: "", inquilino_correo: "", canon_mensual: props.anterior?.canon_mensual || "",
  garantia_monto: "", garantia_fecha_recepcion: "",
  administrador_nombre: "", administrador_contacto: "",
  porcentaje_comision: props.anterior?.porcentaje_comision ? String(Number(props.anterior.porcentaje_comision)) : "",
  monto_fijo: props.anterior?.monto_fijo || "", archivo: null,
});
const usaMontoFijo = ref(!!props.anterior?.monto_fijo);
const err = reactive({});
const error = ref("");
const guardando = ref(false);

async function guardar() {
  Object.keys(err).forEach((k) => delete err[k]);
  for (const k of ["fecha_firma", "fecha_inicio", "fecha_fin", "clausulas_terminacion"]) if (!f[k]) err[k] = "Campo obligatorio";
  if (f.fecha_inicio && f.fecha_fin && f.fecha_fin <= f.fecha_inicio) err.fecha_fin = "Debe ser posterior al inicio";
  if (!f.archivo) err.archivo = "Adjunte el contrato en PDF.";
  else if (f.archivo.size > 10 * 1024 * 1024) err.archivo = "El archivo supera los 10 MB.";
  if (Object.keys(err).length) { error.value = "Revise los campos marcados."; return; }
  const datos = new FormData();
  datos.append("tipo", tipo);
  Object.entries(f).forEach(([k, v]) => { if (v !== "" && v !== null) datos.append(k, v); });
  guardando.value = true;
  error.value = "";
  try {
    const url = props.anterior ? `/contratos/${props.anterior.id}/renovacion/` : `/propiedades/${props.propiedad.id}/contratos/`;
    const { data } = await cliente.post(url, datos);
    emit("guardado", data);
  } catch (e) {
    Object.assign(err, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  } finally {
    guardando.value = false;
  }
}
</script>
