<!-- Campo de formulario con obligatorio marcado y error al salir del campo (RNF-05). -->
<template>
  <div class="f" :class="{ bad: !!error, full }">
    <label>{{ etiqueta }} <span v-if="obligatorio" class="req">*</span></label>
    <slot />
    <span v-if="error" class="msg">{{ error }}</span>
    <span v-else-if="ayuda" class="hint">{{ ayuda }}</span>
  </div>
</template>

<script setup>
defineProps({ etiqueta: String, obligatorio: Boolean, error: String, ayuda: String, full: Boolean });
</script>
