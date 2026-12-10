// COMP-11 Interfaz Vue 3 (DADS v0.4 §5)
import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";

createApp(App).use(router).mount("#app");
