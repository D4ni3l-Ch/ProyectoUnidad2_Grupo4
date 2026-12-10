// COMP-12 Cliente API: único punto de contacto con el backend (/api/).
// Sesión de Django por cookie y token CSRF en cada petición que modifica datos.
import axios from "axios";

const cliente = axios.create({
  baseURL: "/api",
  withCredentials: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

export default cliente;
