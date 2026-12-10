<!-- PANT-01 Inicio de sesión · RF-01 · API-01 · UC-01 -->
<template>
  <div class="login">
    <form class="card" @submit.prevent="enviar" novalidate>
      <div class="bd">
        <h2>Gestión Inmobiliaria</h2>
        <p class="muted small">Acceso solo para usuarios internos (RN-01).</p>
        <div v-if="error" class="alerta">{{ error }}</div>
        <div class="f" :class="{ bad: faltaUsuario }">
          <label for="u">Usuario <span class="req">*</span></label>
          <input id="u" v-model.trim="usuario" autocomplete="username" autofocus @blur="tocado.u = true" />
          <span v-if="faltaUsuario" class="msg">Ingrese su usuario</span>
        </div>
        <div class="f" :class="{ bad: faltaClave }" style="margin-top:12px">
          <label for="c">Contraseña <span class="req">*</span></label>
          <input id="c" v-model="contrasena" type="password" autocomplete="current-password" @blur="tocado.c = true" />
          <span v-if="faltaClave" class="msg">Ingrese su contraseña</span>
        </div>
        <button class="btn pri" style="width:100%;margin-top:16px" :disabled="enviando">
          {{ enviando ? "Verificando…" : "Entrar" }}
        </button>
        <p class="muted small" style="margin:12px 0 0">Tras 5 intentos fallidos la cuenta se bloquea 15 minutos.
          Si olvidó su contraseña, pida al Administrador del sistema que la restablezca.</p>
      </div>
    </form>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { mensajeGeneral } from "../api/errores";
import { entrar, inicioPorRol, sesion } from "../sesion";

const router = useRouter();
const route = useRoute();
const usuario = ref("");
const contrasena = ref("");
const tocado = reactive({ u: false, c: false });
const error = ref("");
const enviando = ref(false);
const faltaUsuario = computed(() => tocado.u && !usuario.value);
const faltaClave = computed(() => tocado.c && !contrasena.value);

async function enviar() {
  tocado.u = tocado.c = true;
  if (!usuario.value || !contrasena.value) return;
  enviando.value = true;
  error.value = "";
  try {
    await entrar(usuario.value, contrasena.value);
    router.push(route.query.volver || inicioPorRol(sesion.usuario.rol));
  } catch (e) {
    error.value = mensajeGeneral(e);
    contrasena.value = "";
    tocado.c = false;
  } finally {
    enviando.value = false;
  }
}
</script>

<style scoped>
.login { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #16213a; }
.login .card { width: 360px; }
.login h2 { font-size: 18px; margin-bottom: 4px; }
</style>
