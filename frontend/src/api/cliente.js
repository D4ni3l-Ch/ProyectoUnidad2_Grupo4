// COMP-12 Cliente API: único punto de contacto con el backend (/api/).
// Sesión de Django por cookie y token CSRF en cada petición que modifica datos.
import axios from "axios";

const cliente = axios.create({
  baseURL: "/api",
  withCredentials: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

// Si la sesión venció (30 min), la API responde 403 sin usuario: se vuelve a PANT-01.
cliente.interceptors.response.use(
  (r) => r,
  async (e) => {
    const url = e.config?.url || "";
    if (e.response?.status === 403 && !url.startsWith("/auth/")) {
      const { data } = await cliente.get("/auth/yo/");
      if (!data.autenticado) window.location.assign("/entrar");   // recarga y limpia el estado
    }
    return Promise.reject(e);
  },
);

export default cliente;
