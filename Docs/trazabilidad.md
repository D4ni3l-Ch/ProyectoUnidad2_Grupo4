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
| RF-01 | UC-01, UC-02 | COMP-01 | API-01, API-11 / PANT-01, PANT-10 / usuario | `apps/cuentas/models.py` (modelo Usuario) | `test_rf01_*` (3 pruebas del modelo) | En curso: falta API-01 y PANT-01 |
| RF-02, RF-03 | UC-03, UC-04 | COMP-02 | API-02 / PANT-02, PANT-09 / propiedad, propietario_propiedad, historial_modalidad | | | Pendiente |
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
| 09/12/2026 | PC de Christopher (Docker Desktop, Windows 10) | 11,6 MiB | 109 MiB | 47,8 MiB | 168 MiB | En reposo, sin datos ni usuarios. Falta medir en la VM de 1 GB con 3 usuarios y 24 meses de datos (DADS §4) |
| | | | | | | |
