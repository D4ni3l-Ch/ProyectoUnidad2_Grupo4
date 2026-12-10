import { createRouter, createWebHistory } from "vue-router";
import Inicio from "../views/Inicio.vue";

// PANT-01 a PANT-11 se agregan aquí en las ramas de cada RF.
const routes = [{ path: "/", name: "inicio", component: Inicio }];

export default createRouter({ history: createWebHistory(), routes });
