// Textos de las opciones que define la API (RN-03).
export const TIPO = { casa: "Casa", departamento: "Departamento", local: "Local comercial" };
export const MODALIDAD = { tradicional: "Tradicional (renta fija)", temporal: "Temporal (Airbnb / Booking)" };
export const MODALIDAD_CORTA = { tradicional: "Tradicional", temporal: "Temporal" };
export const ESTADO = { disponible: "Disponible", ocupada: "Ocupada", mantenimiento: "En mantenimiento / No disponible" };
export const CLASE_ESTADO = { disponible: "b-ok", ocupada: "b-info", mantenimiento: "b-tmp" };

export const fecha = (iso) => (iso ? iso.split("-").reverse().join("/") : "");
