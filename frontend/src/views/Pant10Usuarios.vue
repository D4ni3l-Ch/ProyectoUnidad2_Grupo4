<!-- PANT-10 Usuarios y propietarios · RF-01; RN-01, RN-02 · API-11 · UC-02 -->
<template>
  <div class="page">
    <div v-if="error" class="alerta">{{ error }}</div>
    <div v-if="clave" class="exito">
      Contraseña temporal de <b>{{ clave.usuario }}</b>: <code style="font-size:15px">{{ clave.valor }}</code>.
      Entréguela a la persona; no se volverá a mostrar.
      <button class="btn" style="margin-left:8px" @click="clave = null">Listo</button>
    </div>
    <div class="split">
      <section class="card list">
        <div class="hd"><h3>Usuarios <span class="muted small">({{ usuarios.length }})</span></h3>
          <button class="btn pri" @click="nuevo">+ Usuario</button></div>
        <div v-for="u in usuarios" :key="u.id" class="it" :class="{ on: u.id === f.id }" @click="editar(u)">
          <div class="nm">{{ u.nombre }}</div>
          <div class="sub">{{ u.usuario }}</div>
          <div class="bs">
            <span class="b" :class="{ propietario: 'b-ok', administrador: 'b-tmp', contador: 'b-info' }[u.rol]">{{ ROLES[u.rol] }}</span>
            <span v-if="u.estado !== 'activo'" class="b b-err">{{ u.estado === "bloqueado" ? "Bloqueado" : "Inactivo" }}</span>
          </div>
        </div>
        <p class="muted small" style="padding:10px 14px;margin:0">Inquilinos y administradores externos no tienen cuenta (RN-01).</p>
      </section>

      <section class="card">
        <div class="hd">
          <h3>{{ f.id ? `Usuario ${f.usuario}` : "Nuevo usuario" }}</h3>
          <button class="btn pri" :disabled="guardando" @click="guardar">{{ guardando ? "Guardando…" : "Guardar" }}</button>
        </div>
        <div class="bd">
          <div v-if="f.estado === 'bloqueado'" class="lock" style="margin-bottom:12px">
            Cuenta bloqueada por 5 intentos fallidos.
            <button class="btn" style="margin-left:8px" @click="accion('desbloqueo')">Desbloquear</button>
          </div>
          <div class="form">
            <Campo etiqueta="Nombre completo" obligatorio :error="err.nombre"><input v-model.trim="f.nombre" /></Campo>
            <Campo etiqueta="Usuario" obligatorio :error="err.usuario"><input v-model.trim="f.usuario" /></Campo>
            <Campo etiqueta="Rol" obligatorio :error="err.rol">
              <select v-model="f.rol"><option v-for="(t, k) in ROLES" :key="k" :value="k">{{ t }}</option></select>
            </Campo>
            <Campo v-if="f.id" etiqueta="Estado">
              <label style="display:flex;gap:8px;align-items:center;font-weight:400">
                <input v-model="f.activo" type="checkbox" style="width:auto" /> Cuenta activa
              </label>
            </Campo>
            <template v-if="f.rol === 'propietario'">
              <Campo etiqueta="Identificación" :obligatorio="!f.identificacionGuardada" :error="err.identificacion">
                <input v-model.trim="f.identificacion" :disabled="!!f.identificacionGuardada" />
              </Campo>
              <Campo etiqueta="Correo" obligatorio :error="err.correo"><input v-model.trim="f.correo" type="email" /></Campo>
              <Campo etiqueta="Propiedades que gestiona" full :error="err.propiedades">
                <div class="chips">
                  <label v-for="p in propiedades" :key="p.id" class="chip" :class="{ on: f.propiedades.includes(p.id) }">
                    <input v-model="f.propiedades" type="checkbox" :value="p.id" style="display:none" />{{ p.codigo }} · {{ p.nombre }}
                  </label>
                </div>
              </Campo>
            </template>
          </div>
          <div v-if="f.id" style="margin-top:16px;display:flex;gap:8px">
            <button class="btn" @click="accion('contrasena')">Restablecer contraseña</button>
          </div>
          <p v-if="!f.id" class="muted small">Al guardar se genera una contraseña temporal para entregar a la persona.</p>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import cliente from "../api/cliente";
import { erroresDeCampo, mensajeGeneral } from "../api/errores";
import Campo from "../components/Campo.vue";
import { ROLES } from "../sesion";

const usuarios = ref([]);
const propiedades = ref([]);
const vacio = () => ({ id: null, nombre: "", usuario: "", rol: "propietario", activo: true, estado: "activo",
  identificacion: "", identificacionGuardada: "", correo: "", propiedades: [] });
const f = reactive(vacio());
const err = reactive({});
const error = ref("");
const clave = ref(null);
const guardando = ref(false);

function limpiar() { Object.keys(err).forEach((k) => delete err[k]); error.value = ""; }
function nuevo() { limpiar(); Object.assign(f, vacio()); }
function editar(u) {
  limpiar();
  Object.assign(f, vacio(), u, { identificacion: u.identificacion || "", identificacionGuardada: u.identificacion || "",
    correo: u.correo || "", propiedades: [...u.propiedades] });
}

async function cargar() {
  usuarios.value = (await cliente.get("/usuarios/")).data;
  propiedades.value = (await cliente.get("/propiedades/")).data;
}

async function guardar() {
  limpiar();
  guardando.value = true;
  const datos = { nombre: f.nombre, usuario: f.usuario, rol: f.rol, activo: f.activo,
    propiedades: f.rol === "propietario" ? f.propiedades : [] };
  if (f.rol === "propietario") {
    datos.correo = f.correo;
    if (!f.identificacionGuardada) datos.identificacion = f.identificacion;
  }
  try {
    const { data } = f.id ? await cliente.put(`/usuarios/${f.id}/`, datos) : await cliente.post("/usuarios/", datos);
    if (data.contrasena_temporal) clave.value = { usuario: data.usuario, valor: data.contrasena_temporal };
    await cargar();
    editar(usuarios.value.find((u) => u.id === data.id));
  } catch (e) {
    Object.assign(err, erroresDeCampo(e));
    error.value = mensajeGeneral(e);
  } finally {
    guardando.value = false;
  }
}

async function accion(nombre) {
  limpiar();
  try {
    const { data } = await cliente.post(`/usuarios/${f.id}/${nombre}/`);
    if (data.contrasena_temporal) clave.value = { usuario: f.usuario, valor: data.contrasena_temporal };
    await cargar();
    editar(usuarios.value.find((u) => u.id === f.id));
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
}

onMounted(async () => {
  try {
    await cargar();
    if (usuarios.value.length) editar(usuarios.value[0]);
  } catch (e) {
    error.value = mensajeGeneral(e);
  }
});
</script>
