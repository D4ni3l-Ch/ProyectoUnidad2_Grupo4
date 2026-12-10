// Convierte las respuestas de error de la API (400, 403, 409) en mensajes para la pantalla.
export function erroresDeCampo(e) {
  const d = e.response?.data;
  if ([400, 422].includes(e.response?.status) && d && typeof d === "object" && !d.detail && !d.detalle) {
    return Object.fromEntries(Object.entries(d).map(([k, v]) => [k, Array.isArray(v) ? v.join(" ") : String(v)]));
  }
  return {};
}

export function mensajeGeneral(e) {
  const d = e.response?.data;
  if (!e.response) return "No hay conexión con el servidor. Intente de nuevo.";
  if (d?.detalle) return d.detalle;
  if (d?.detail) return d.detail;
  if (d?.non_field_errors) return d.non_field_errors.join(" ");
  if ([400, 422].includes(e.response.status)) return "Revise los campos marcados.";
  return `Error ${e.response.status}.`;
}
