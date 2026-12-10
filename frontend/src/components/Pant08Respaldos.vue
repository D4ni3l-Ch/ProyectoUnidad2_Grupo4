<!-- PANT-08 Panel de respaldos (drawer) · RF-05, RF-07; RNF-02 · API-04.
     Los comprobantes e informes se agregan con RF-11 a RF-13; la bitácora, con RNF-03. -->
<template>
  <div class="velo" @click.self="$emit('cerrar')">
    <aside class="drawer">
      <div class="hd" style="display:flex;justify-content:space-between;align-items:center;padding:14px 16px;border-bottom:1px solid #eef1f5">
        <h3>Respaldos · {{ propiedad.codigo }}</h3>
        <button class="btn" @click="$emit('cerrar')">Cerrar</button>
      </div>
      <div style="padding:12px 16px">
        <div class="tabs">
          <button :class="{ on: tab === 'doc' }" @click="tab = 'doc'">Documentos</button>
          <button :class="{ on: tab === 'his' }" @click="tab = 'his'">Historial</button>
        </div>
        <div v-if="!contratos.length" class="vacio">Sin documentos cargados.</div>
        <template v-else-if="tab === 'doc'">
          <div v-if="porVencer" class="lock small" style="margin-bottom:10px">
            El contrato {{ porVencer.codigo }} vence en {{ porVencer.dias_para_vencer }} días. Registre la renovación como un
            contrato nuevo (RF-07).
          </div>
          <div v-for="c in contratos" :key="c.id" class="it" style="cursor:default">
            <div class="nm">Contrato {{ c.codigo }} <span class="b" :class="CLASE_CONTRATO[c.estado]">{{ ESTADO_CONTRATO[c.estado] }}</span></div>
            <div class="sub">{{ TIPO_CONTRATO[c.tipo] }} · {{ fecha(c.fecha_inicio) }} a {{ fecha(c.fecha_fin) }} · PDF notariado</div>
            <div style="margin-top:6px;display:flex;gap:6px">
              <a class="btn" :href="urlDocumento(c.documento)" target="_blank" rel="noopener">Abrir</a>
              <a class="btn" :href="urlDocumento(c.documento, true)">Descargar</a>
            </div>
          </div>
          <p class="muted small">Los archivos se entregan solo a usuarios con permiso sobre la propiedad (RNF-02).</p>
        </template>
        <div v-else class="tl">
          <div v-for="c in contratos" :key="c.id" class="ev">
            <b>{{ c.codigo }} · {{ ESTADO_CONTRATO[c.estado] }}</b>
            <span>{{ fecha(c.fecha_inicio) }} a {{ fecha(c.fecha_fin) }}
              <template v-if="c.contrato_anterior"> · renueva al {{ codigoDe(c.contrato_anterior) }}</template>
              <template v-if="c.fecha_terminacion"> · terminado el {{ fecha(c.fecha_terminacion) }}: {{ c.motivo_terminacion }}</template>
            </span>
          </div>
        </div>
      </div>
    </aside>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { CLASE_CONTRATO, ESTADO_CONTRATO, TIPO_CONTRATO, fecha, urlDocumento } from "../etiquetas";

const props = defineProps({ propiedad: Object, contratos: Array });
defineEmits(["cerrar"]);
const tab = ref("doc");
const porVencer = computed(() => props.contratos.find((c) => c.estado === "vigente" && !c.renovado_por && c.dias_para_vencer <= 7));
const codigoDe = (id) => props.contratos.find((c) => c.id === id)?.codigo || `#${id}`;
</script>

<style scoped>
.velo { position: fixed; inset: 0; background: rgba(22, 33, 58, .35); z-index: 20; }
.drawer { position: absolute; top: 0; right: 0; bottom: 0; width: 460px; background: #fff; overflow-y: auto; box-shadow: -8px 0 24px rgba(0,0,0,.15); }
</style>
