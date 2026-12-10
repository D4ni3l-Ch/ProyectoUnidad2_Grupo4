# Trazabilidad requisito → diseño → código → prueba

Extiende la matriz del DADS v0.4 §11 hasta el código. Se actualiza en cada pull request: quien agrega o cambia código de un RF completa su fila en el mismo PR.

## Convenciones

| Elemento | Regla | Ejemplo |
| :--- | :--- | :--- |
| App de Django | Una por componente del DADS (DCOMP-01) | `backend/apps/contratos` = COMP-03 |
| Encabezado de archivo | Docstring con componente, API y RF | `"""COMP-05 · API-06 · RF-11 a RF-13"""` |
| Rama | `feat/rf-XX-...` con los RF que cubre | `feat/rf-11-13-23-movimientos` |
| Commit | Empieza con los RF o RNF que toca | `RF-12: exigir comprobante para marcar pagado` |
| Prueba | El nombre empieza con el RF o RNF que verifica | `test_rf12_pagado_sin_comprobante_se_rechaza` |
| Pantalla Vue | Archivo con el ID de la pantalla | `frontend/src/views/Pant04Movimientos.vue` |
| Pull request | Título con los RF; lo aprueba AMTO321 | `RF-11 a RF-13 y RF-23: ingresos, egresos y garantía` |

Para ver todas las pruebas de un requisito: `docker compose exec backend python manage.py test -k rf12`.

## Componentes y apps

| Componente | App o carpeta | RF / RNF |
| :--- | :--- | :--- |
| COMP-01 Autenticación y roles | `backend/apps/cuentas` | RF-01 |
| COMP-02 Propiedades | `backend/apps/propiedades` | RF-02, RF-03, RF-20 |
| COMP-03 Contratos | `backend/apps/contratos` | RF-04 a RF-07, RF-23 |
| COMP-04 Inventario | `backend/apps/inventario` | RF-08 a RF-10 |
| COMP-05 Finanzas y periodos | `backend/apps/finanzas` | RF-11 a RF-13, RF-16 a RF-19 |
| COMP-06 Liquidaciones | `backend/apps/liquidaciones` | RF-14, RF-15 |
| COMP-07 Reportes y exportación | `backend/apps/reportes` | RF-16 a RF-18, RF-20 |
| COMP-08 Notificaciones | `backend/apps/notificaciones` | RF-06, RF-21, RF-22 |
| COMP-09 Documentos protegidos | `backend/apps/documentos` | RF-05; RNF-02 |
| COMP-10 Auditoría | `backend/apps/auditoria` | RNF-03 |
| COMP-11 Interfaz Vue 3 | `frontend/src` (vistas y rutas) | PANT-01 a PANT-11 |
| COMP-12 Cliente API | `frontend/src/api/cliente.js` | Todas las API |

## Matriz del Incremento 1

Estados: **Pendiente**, **En curso** (rama abierta), **Hecho** (PR integrado, con el número).

| RF / RNF | Caso de uso | Componente | Diseño (API / PANT / tabla) | Código | Pruebas | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| RNF-04 | — | Todos | DD-01, ADR-01 | `compose.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf` | `test_rnf04_salud_responde_con_api_y_base`; arranque con `docker compose up --build` | En curso (`feat/estructura-base`) |
| RF-01 | UC-01, UC-02 | COMP-01 | API-01, API-11 / PANT-01, PANT-10 / usuario | `apps/cuentas/` (models, views, serializers, permisos); `views/Pant01Entrar.vue`, `views/Pant10Usuarios.vue`, `router/index.js`, `sesion.js` | `test_rf01_*` (17): login, mensaje genérico, bloqueo de 5 intentos por 15 min, CSRF, sesión de 30 min, usuarios solo para el Administrador, clave temporal, desbloqueo | En curso (`feat/rf-01-02-acceso-propiedades`) |
| RN-01, RN-02 | UC-02, UC-03 | COMP-01, COMP-02 | Matriz rol × endpoint (DADS §9) | `apps/cuentas/permisos.py`, `visibles_para()` en `apps/propiedades/views.py`, `meta.roles` en el router | `test_rn01_*`, `test_rn02_*` (6): cada propietario ve solo lo suyo, el Contador no accede a propiedades, propiedad ajena → 403 | En curso (`feat/rf-01-02-acceso-propiedades`) |
| RF-02 | UC-03 | COMP-02 | API-02 / PANT-02, PANT-09 / propiedad, propietario, propietario_propiedad | `apps/propiedades/` (models, views, serializers); `views/Pant02Cartera.vue`, `views/Pant09Propiedad.vue` | `test_rf02_*` (5), `test_rn03_siguiente_codigo_libre` | En curso (`feat/rf-01-02-acceso-propiedades`) |
| RF-03 | UC-04 | COMP-02, COMP-03 | API-02 (409) / PANT-09 / historial_modalidad | `perform_update()` en `apps/propiedades/views.py`; `apps/contratos/servicios.py` | `test_rf03_*` (3). El 409 se prueba simulando un contrato vigente; la prueba con contratos reales entra con RF-04 | En curso: `contrato_vigente()` se completa con RF-04 a RF-07 |
| RF-04 a RF-07 | UC-05 a UC-07 | COMP-03, COMP-08, COMP-09 | API-03, API-04, API-10 / PANT-02, PANT-07, PANT-08 / contrato y subtipos | | | Pendiente |
| RF-08 a RF-10 | UC-08, UC-09 | COMP-04 | API-05 / PANT-03 / item_inventario, novedad_inventario | | | Pendiente |
| RF-11 a RF-13 | UC-12 | COMP-05, COMP-09 | API-06 / PANT-04 / movimiento, ingreso, egreso, periodo_mensual | | | Pendiente |
| RF-23 | UC-12 | COMP-03, COMP-05 | API-03 / PANT-04 / deposito_garantia | | | Pendiente |
| RNF-01 | — | COMP-05 | NUMERIC(12,2) en MLD-01 | | | Pendiente |
| RNF-02 | — | COMP-09 | ADR-02 / API-04 | `frontend/nginx.conf` (sin ruta /media) | | Pendiente |
| RNF-05 | UC-03, UC-12 | COMP-11 | PANT-04, PANT-09 | | Prueba cronometrada | Pendiente |

## Registro de memoria (DADS §4)

Se completa en la primera semana del I1 con `docker stats --no-stream` y `free -m`.

| Fecha | Equipo | frontend | backend | db | Total contenedores | Observación |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 09/12/2026 | PC de Christopher (Docker Desktop, Windows 10) | 11,6 MiB | 109 MiB | 47,8 MiB | 168 MiB | En reposo, sin datos ni usuarios. Falta medir en la VM de 1 GB con 3 usuarios y 24 meses de datos (DADS §4) |

## Diferencias entre el código y el diseño

Cada diferencia se resuelve en la siguiente versión del DADS (v0.5) o se corrige en el código.

| Elemento | Diseño (DADS v0.4) | Código | Motivo | Acción |
| :--- | :--- | :--- | :--- | :--- |
| propiedad.nombre, propiedad.direccion | PANT-09 los pide; MLD-01 y `db/schema.sql` no los tienen | Columnas agregadas | Sin nombre ni dirección la cartera no se puede leer | Agregar a MLD-01 y `db/schema.sql` en DADS v0.5 |
| propiedad.tipo | MLD-01 lo tiene; PANT-09 no lo muestra | Campo «Tipo» en el bloque 1 de PANT-09 | Es obligatorio en el esquema | Actualizar la figura de PANT-09 en DADS v0.5 |
| usuario.intentos_fallidos, usuario.bloqueado_hasta | API-01 pide el bloqueo de 15 min; MLD-01 no tiene dónde guardarlo | Dos columnas en usuario | Necesarias para el bloqueo | Agregar a MLD-01 en DADS v0.5 |
| API-02 | GET, POST, PUT | Además: DELETE (marca inactiva), `reactivar`, `propietarios` y `siguiente-codigo` | RF-02 pide eliminar; PANT-09 pide «siguiente código libre» y la lista de propietarios | Completar la fila de API-02 en DADS v0.5 |
| API-01 | login, logout, yo | `yo` también entrega la cookie CSRF | Sesión de Django + CSRF (DADS §7) | Ninguna |
| Datos de prueba | — | Comando `cargar_datos_demo` (4 usuarios y las 10 propiedades del prototipo) | Probar las pantallas en local | Solo desarrollo; no se ejecuta en el VPS |
