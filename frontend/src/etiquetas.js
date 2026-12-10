// Textos de las opciones que define la API (RN-03).
export const TIPO = { casa: "Casa", departamento: "Departamento", local: "Local comercial" };
export const MODALIDAD = { tradicional: "Tradicional (renta fija)", temporal: "Temporal (Airbnb / Booking)" };
export const MODALIDAD_CORTA = { tradicional: "Tradicional", temporal: "Temporal" };
export const ESTADO = { disponible: "Disponible", ocupada: "Ocupada", mantenimiento: "En mantenimiento / No disponible" };
export const CLASE_ESTADO = { disponible: "b-ok", ocupada: "b-info", mantenimiento: "b-tmp" };

export const fecha = (iso) => (iso ? iso.split("-").reverse().join("/") : "");

export const TIPO_CONTRATO = { renta_fija: "Arrendamiento", renta_temporal: "Administración" };
export const ESTADO_CONTRATO = { vigente: "Vigente", vencido: "Vencido", terminado: "Terminado" };
export const CLASE_CONTRATO = { vigente: "b-ok", vencido: "b-err", terminado: "b" };
export const dinero = (v) => (v == null ? "" : Number(v).toLocaleString("es-EC", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
export const condicion = (c) => (c.tipo === "renta_fija" ? `Canon ${dinero(c.canon_mensual)}`
  : c.monto_fijo ? `Monto fijo ${dinero(c.monto_fijo)}` : `${Number(c.porcentaje_comision)} %`);
export const urlDocumento = (uuid, descargar = false) => `/api/documentos/${uuid}/${descargar ? "?descargar=1" : ""}`;

// Fecha de hoy en la zona del navegador (AAAA-MM-DD). toISOString() usa UTC y en Ecuador,
// después de las 19:00, ya da el día siguiente.
export function hoyLocal() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
