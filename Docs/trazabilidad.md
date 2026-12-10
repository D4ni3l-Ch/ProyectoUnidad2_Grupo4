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
| RNF-04 | — | Todos | DD-01, ADR-01 | `compose.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf` | `test_rnf04_salud_responde_con_api_y_base`; arranque con `docker compose up --build` | Hecho (PR #8) |
| RF-01 | UC-01, UC-02 | COMP-01 | API-01, API-11 / PANT-01, PANT-10 / usuario | `apps/cuentas/` (models, views, serializers, permisos); `views/Pant01Entrar.vue`, `views/Pant10Usuarios.vue`, `router/index.js`, `sesion.js` | `test_rf01_*` (17): login, mensaje genérico, bloqueo de 5 intentos por 15 min, CSRF, sesión de 30 min, usuarios solo para el Administrador, clave temporal, desbloqueo | Hecho (PR #9) |
| RN-01, RN-02 | UC-02, UC-03 | COMP-01, COMP-02 | Matriz rol × endpoint (DADS §9) | `apps/cuentas/permisos.py`, `visibles_para()` en `apps/propiedades/views.py`, `meta.roles` en el router | `test_rn01_*`, `test_rn02_*` (6): cada propietario ve solo lo suyo, el Contador no accede a propiedades, propiedad ajena → 403 | Hecho (PR #9) |
| RF-02 | UC-03 | COMP-02 | API-02 / PANT-02, PANT-09 / propiedad, propietario, propietario_propiedad | `apps/propiedades/` (models, views, serializers); `views/Pant02Cartera.vue`, `views/Pant09Propiedad.vue` | `test_rf02_*` (5), `test_rn03_siguiente_codigo_libre` | Hecho (PR #9) |
| RF-03 | UC-04 | COMP-02, COMP-03 | API-02 (409) / PANT-09 / historial_modalidad | `perform_update()` en `apps/propiedades/views.py`; `contrato_vigente()` en `apps/contratos/servicios.py`; conclusión en `apps/contratos/views.py` | `test_rf03_*` (5): bloqueo con contrato vigente real y cambio permitido tras registrar la conclusión | Hecho (PR #10) |
| RF-04 | UC-05 / DA-01 | COMP-03, COMP-09 | API-03 / PANT-02 / contrato, contrato_renta_fija, contrato_renta_temporal, inquilino, administrador_externo, deposito_garantia | `apps/contratos/` (models, views, serializers, migración 0002 con la especialización total); `components/ContratoFormulario.vue` | `test_rf04_*` (9): datos por tipo, 422 si faltan, porcentaje 20/25/30 o monto fijo, garantía solo en renta fija, solape → 409 (API y base) | Hecho (PR #10) |
| RF-05 | UC-05 | COMP-09 | API-04 / PANT-08 | `apps/documentos/` (servicios, views); resolutor en `apps/contratos/apps.py`; `components/Pant08Respaldos.vue` | `test_rf05_*` (2): el dueño abre y descarga; otro propietario y el Contador reciben 404 | Hecho (PR #10) |
| RF-06 | UC-07 | COMP-03, COMP-08 | API-10 / PANT-02, PANT-07 / aviso | `Contrato.estado_actual()`; `apps/notificaciones/` (servicios, comando `procesar_avisos`, views); `views/Pant07Avisos.vue` | `test_rf06_*` (9): estados, aviso a 7 días a cada propietario, sin duplicados, recupera ejecuciones perdidas, renovado o concluido no avisa, vigencia en la cartera | Hecho (PR #10) |
| RF-07 | UC-06 / DA-01 | COMP-03 | API-03 / PANT-02, PANT-08 / contrato.contrato_anterior_id | `renovacion()` en `apps/contratos/views.py` | `test_rf07_*` (3): contrato nuevo vinculado, el anterior no cambia, sin solape, una sola renovación | Hecho (PR #10) |
| RF-08 | UC-08 | COMP-04 | API-05 / PANT-03 / item_inventario | `apps/inventario/` (models, views, serializers); `views/Pant03Inventario.vue` | `test_rf08_*` (5): atributos, cinco estados, cantidad y precio > 0, fecha no futura, mantener ítem | En revisión (PR de `feat/rf-08-10-inventario`) |
| RN-08 | UC-08, UC-09 | COMP-04 | API-05 / PANT-03 | `inventario_de_propiedad()`, `responsable_de()` | `test_rn08_*` (2): solo amobladas (409), en renta fija y temporal | En revisión (PR de `feat/rf-08-10-inventario`) |
| RF-09 | UC-08 | COMP-04 | API-05 / PANT-02, PANT-03 / v_valor_equipamiento | `valor_activo()` en `apps/inventario/models.py`; migración 0002 con la vista | `test_rf09_*` (4): excluye dados de baja, se recalcula, coincide con la vista, valor en la cartera | En revisión (PR de `feat/rf-08-10-inventario`) |
| RF-10 | UC-09 | COMP-04 | API-05 / PANT-03 / novedad_inventario | `novedades()` en `apps/inventario/views.py` | `test_rf10_*` (4): monto y responsable según la modalidad, pérdida da de baja, campos obligatorios | En revisión (PR de `feat/rf-08-10-inventario`) |
| RF-11 | UC-12 / DA-03 | COMP-05 | API-06 / PANT-04 / periodo_mensual, movimiento, ingreso | `apps/finanzas/` (models, views, serializers, migración 0002 con la especialización total); `views/Pant04Movimientos.vue` | `test_rf11_*` (5): canon por periodo, en renta temporal el ingreso entra por el informe (CR-03), la garantía no suma, fecha dentro del mes, sin meses futuros | En curso (`feat/rf-11-13-23-movimientos`) |
| RF-12 | UC-12 / DA-03 | COMP-05 | API-06 / PANT-04 / egreso | `movimientos()` y `pago()` en `apps/finanzas/views.py` | `test_rf12_*` (5): cinco tipos con vencimiento y estado, pagado exige comprobante (CR-02) en la API y en la base | En curso (`feat/rf-11-13-23-movimientos`) |
| RF-13 | UC-12 | COMP-05, COMP-09 | API-06 / PANT-04 / movimiento.comprobante | `movimientos()`; `apps/documentos/servicios.py`; resolutor en `apps/finanzas/apps.py` | `test_rf13_*` (2): sin comprobante no se guarda; PDF, JPG o PNG | En curso (`feat/rf-11-13-23-movimientos`) |
| RF-23 | UC-12 | COMP-03, COMP-05 | API-03 / PANT-04 / deposito_garantia | `devolucion()` en `apps/contratos/views.py`; migración contratos 0003 | `test_rf23_*` (8): devolución parcial con motivo, sin motivo o mayor que el depósito se rechaza, comprobante, una sola vez, no afecta la utilidad, también el Contador, la base exige el motivo | En curso (`feat/rf-11-13-23-movimientos`) |
| RN-10, RNF-01 | UC-12 | COMP-05 | PANT-04 / NUMERIC(12,2) | `libro_de()` en `apps/finanzas/views.py` | `test_rn10_utilidad_del_mes_con_decimales_exactos` | En curso: la comisión entra en I2 |
| RNF-03 | UC-14 | COMP-05 | API-06 (409) | `exigir_abierto()` | `test_rnf03_mes_cerrado_no_admite_movimientos` | En curso: el cierre (RF-19) y la bitácora llegan en I2 |
| RNF-02 | — | COMP-09 | ADR-02 / API-04 | `apps/documentos/servicios.py` (tipo real por cabecera, ≤ 10 MB, nombre UUID); `frontend/nginx.conf` (sin ruta /media) | `test_rnf02_*` (3) y `test_rf13_comprobante_pdf_jpg_o_png`; `test_rf05_comprobante_lo_abre_el_contador_y_no_un_propietario_ajeno` | En curso (`feat/rf-11-13-23-movimientos`) |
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
| Unicidad de aviso | UNIQUE (tipo, referencia_id, fecha_programada) | Se agrega usuario_id a la clave | Con varios propietarios (CR-06) el segundo aviso se rechazaba | Corregir `db/schema.sql` en DADS v0.5 |
| Conclusión de contrato | RF-03 la exige; API-03 no tiene ruta para registrarla | `POST /api/contratos/<id>/terminacion/` | Sin ella no se puede cambiar la modalidad | Agregar a la fila de API-03 en DADS v0.5 |
| Lista de contratos y vigencias | API-03 solo define POST | `GET /api/propiedades/<id>/contratos/` (historial) y `GET /api/contratos/vigencias/` | PANT-02 muestra el historial y la vigencia en la lista; va en COMP-03 para que COMP-02 no dependa de Contratos | Agregar a API-03 en DADS v0.5 |
| Código de contrato | El prototipo muestra ARR-2025-007 | Se calcula (ARR o ADM, año de inicio, id); no es columna | MLD-01 no tiene código de contrato | Ninguna, o columna en DADS v0.5 si la docente lo pide |
| Renovación | — | El inquilino, el administrador y la garantía pueden quedar como en el contrato anterior | Evita volver a escribir los mismos datos | Ninguna |
| API-05 | GET y POST de ítems; POST de novedades | Además: `PUT/PATCH /api/inventario/<id>/` y `GET /api/inventario/valores/` | RF-08 pide mantener el ítem; PANT-02 muestra el valor activo de cada propiedad | Agregar a API-05 en DADS v0.5 |
| Monto de pérdida | `db/schema.sql` admite 0 | La API exige > 0 | PANT-03 marca el monto en 0 como error | Ninguna (la base es más permisiva) |
| deposito_garantia | Sin columnas para el motivo ni el comprobante de la devolución (RF-23 los exige) | `motivo_diferencia` y `comprobante_devolucion`, con CHECK de motivo si hay diferencia y de comprobante si hay devolución | CR-01 / RF-23 | Agregar a MLD-01 y `db/schema.sql` en DADS v0.5 |
| ingreso.informe_id, egreso.liquidacion_id | En MLD-01 desde I1 | Se agregan en I2 con informe_mensual y liquidacion; mientras tanto solo se aceptan canon y los cinco egresos operativos | Esas tablas son de COMP-06 (I2) | Ninguna: se completa en I2 |
| Libro del mes | API-06 solo define POST | `GET /api/propiedades/<id>/libro/?anio=&mes=` (abre el periodo si no existe) y `GET /api/finanzas/propiedades/` | PANT-04 necesita el libro; el Contador no ve fichas (RN-02) pero elige la propiedad | Agregar a API-06 en DADS v0.5 |
| Devolución de garantía | API-03, junto a contratos | Mismo endpoint, pero también para el Contador | PANT-04 es del Contador y del Propietario (DADS §8) | Ninguna |
| Datos de prueba | — | Comando `cargar_datos_demo` (4 usuarios, las 10 propiedades y sus 10 contratos inventario de P-01 y movimientos del mes en P-03, P-04 y P-10) | Probar las pantallas en local | Solo desarrollo; no se ejecuta en el VPS |
