# ProyectoUnidad2_Grupo4
## Sistema Web de Gestión Inmobiliaria

**Estado:** Incremento 1 en desarrollo | **Documentos vigentes:** SRS v2.1 · DAS v0.3 · DADS v0.4  
**Modelo de desarrollo:** Incremental Evolutivo  
**Normativa aplicada:** ISO/IEC/IEEE 12207:2026 | ISO/IEC/IEEE 29148:2018 | ISO/IEC/IEEE 15289:2019

Aplicación web diseñada para centralizar y ordenar la administración operativa, contractual y contable de una empresa familiar de bienes raíces con un portafolio inicial de **10 propiedades** (casas, departamentos y locales comerciales) bajo modalidades de **renta tradicional** y **renta temporal**.

- **Asignatura:** Modelos de Procesos de Desarrollo de Software
- **Institución:** Universidad de las Fuerzas Armadas - ESPE
- **Equipo de Desarrollo (Grupo 4):**
  - Fernando Chicaiza
  - Christopher Benavides
  - Alejandro Rivadeneira
  - Mikael Hidalgo
  - Adrián Toapanta

---

## Tabla de Contenidos
1. [Descripción y Justificación](#descripción-y-justificación)
2. [Alcance y Módulos del Sistema](#alcance-y-módulos-del-sistema)
3. [Roles de Usuario](#roles-de-usuario)
4. [Arquitectura y Stack Tecnológico](#arquitectura-y-stack-tecnológico)
5. [Planificación por Incrementos](#planificación-por-incrementos)
6. [Estructura del Repositorio](#estructura-del-repositorio)

---

## Descripción y Justificación

Actualmente, la gestión inmobiliaria del negocio se realiza de forma manual mediante documentos físicos, recibos sueltos y comunicaciones dispersas, lo que dificulta el seguimiento oportuno de los contratos y hace propenso a errores el cálculo de ingresos, egresos y comisiones.

Este sistema sustituye dicho flujo por una plataforma interna centralizada, trazable y verificable, desarrollada bajo el modelo **Incremental Evolutivo** y alineada con los estándares **ISO/IEC/IEEE 12207:2026**, **29148:2018** y **15289:2019**.

---

## Alcance y Módulos del Sistema

El sistema opera como un **entorno cerrado de uso interno** (sin portal público ni integraciones API directas con plataformas como Airbnb o Booking) y se organiza en **6 módulos principales**:

1. **Portafolio de Propiedades y Rentas:** Gestión de fichas técnicas de inmuebles, características físicas y cambio controlado entre *Renta Tradicional* y *Renta Temporal* una vez concluido el contrato vigente.
2. **Gestión Documental de Contratos (PDF):** Respaldo seguro de contratos notarizados en formato `.pdf` (almacenados fuera de la base de datos), control de vigencia, historial de renovaciones sin sobrescritura y alertas tempranas de vencimiento.
3. **Inventario Valorizado:** Control detallado de bienes y enseres en propiedades amobladas, cálculo automático del valor patrimonial activo y registro de novedades, daños o pérdidas.
4. **Control de Ingresos y Egresos:** Registro de cánones, reservas temporales, garantías y gastos operativos con exigencia obligatoria de comprobante digital adjunto.
5. **Liquidación de Comisiones:** Registro y asiento contable de comisiones de administradores externos (**20 %, 25 % o 30 %** según contrato) a partir de los informes mensuales de renta temporal.
6. **Reportes Financieros y Cierre de Mes:** Cálculo exacto de utilidad neta (`Ingresos Brutos - Comisión - Egresos Operativos`), gráficos comparativos, exportación formal en **PDF / Excel (CSV)** y bloqueo contable mediante *Cierre de Mes*.

---

## Roles de Usuario

- **Propietario / Gestor General:** Gestión de sus propias propiedades, consulta de reportes financieros y cierre de mes. Una propiedad puede tener varios propietarios; cualquiera de ellos puede cerrar el mes.
- **Administrador del Sistema:** Control operativo integral sobre todas las propiedades, contratos en PDF, inventario valorizado y registros del portafolio.
- **Asistente / Contador:** Registro y validación de facturas de ingresos y egresos, comprobantes, liquidación de comisiones y consulta de reportes contables.

> *Nota: Los inquilinos y los administradores externos de estancias cortas no tienen usuario ni acceso directo a la plataforma.*

---

## Arquitectura y Stack Tecnológico

- **Base de Datos:** PostgreSQL 17 (uso estricto de tipos `NUMERIC`/`DECIMAL` para precisión financiera).
- **Almacenamiento de Archivos:** Volúmenes persistentes en servidor (los archivos `.pdf` no se almacenan como binarios en la base de datos, únicamente sus rutas y metadatos).
- **Frontend:** Vue 3 + Vite servido por Nginx.
- **Backend:** Django 5 + Django REST Framework + Gunicorn (API REST en `/api/`).
- **Contenerización y Despliegue:** Docker Compose con tres contenedores (frontend, backend y db) sobre un VPS Ubuntu Server 22.04 (DigitalOcean); Apache2 publica el sistema con HTTPS como proxy inverso hacia `127.0.0.1:8080`.
- **Diseño UI/UX:** prototipo navegable en HTML (`Docs/DADS/ui/prototipo.html`).
- **Control de Versiones:** Git y GitHub.

---

## Planificación por Incrementos

| Hito / Fase | Fecha Prevista | Entregables Principales |
| :--- | :--- | :--- |
| **Actividad N.º 1 (Inicio y Requisitos)** | 18/11/2026 | Acta de Inicio (`ACT-INM-001`), SRS v1.0, Estructura Git y `README.md`. |
| **Incremento 1 (I1 - Entrega Parcial)** | 18/12/2026 | Autenticación por roles, gestión de propiedades, contratos PDF, inventario valorizado y registro base de ingresos/egresos. |
| **Incremento 2 (I2 - Entrega Final)** | 01–04/02/2027 | Liquidación de comisiones, reportes financieros (PDF/Excel), gráficos, cierre de mes y despliegue final en VPS. |

---

## Cómo levantar el sistema en local

Requisitos: Docker Desktop con WSL 2 (Windows) o Docker Engine (Linux).

```bash
copy .env.example .env          # en Linux: cp .env.example .env  (y cambiar las claves)
docker compose up --build       # primera vez; luego basta con docker compose up
```

Abrir http://localhost:8080. La página de inicio muestra si frontend, backend y base de datos responden.

| Tarea | Comando |
| :--- | :--- |
| Datos de demostración (usuarios, 10 propiedades y sus contratos) | `docker compose exec backend python manage.py cargar_datos_demo` |
| Revisión diaria de avisos (RF-06) | `docker compose exec backend python manage.py procesar_avisos` |
| Pruebas del backend | `docker compose exec backend python manage.py test` |
| Pruebas de un requisito | `docker compose exec backend python manage.py test -k rf01` |
| Memoria por contenedor | `docker stats --no-stream` |
| Detener | `docker compose down` (los datos quedan en los volúmenes) |

En el VPS la revisión de avisos corre cada día a las 07:00 con una línea en el crontab del servidor:
`0 7 * * * cd /ruta/del/proyecto && docker compose exec -T backend python manage.py procesar_avisos`

La trazabilidad requisito → código → prueba está en [`Docs/trazabilidad.md`](Docs/trazabilidad.md).

---

## Estructura del Repositorio

```text
ProyectoUnidad2_Grupo4/
├── Docs/
│   ├── Acta_Inicio/
│   │   └── Grupo4_Acta_Inicio.pdf      # Acta de Inicio y Autorización (ACT-INM-001)
│   ├── SRS/
│   │   └── Grupo4_SRS.pdf              # Especificación de Requisitos de Software
│   ├── DAS/
│   │   ├── Grupo4_DAS.pdf              # Documento de Análisis del Sistema
│   │   └── modelos/                    # Fuentes .drawio y .png del DAS
│   │       ├── contexto/               # DAS-01
│   │       ├── actividades/            # DA-01 a DA-03
│   │       ├── casos_uso/              # UC-01 a UC-15
│   │       └── conceptual/             # DAS-02 (modelo entidad-relación)
│   ├── DADS/
│   │   ├── Grupo4_DADS.pdf             # Documento de Arquitectura y Diseño del Sistema
│   │   ├── diagramas/                  # DCOMP-01, DD-01, DS-01, MER-01 y MLD-01 (.drawio y .png)
│   │   └── ui/                         # prototipo.html navegable y capturas PANT-01 a PANT-11
│   ├── trazabilidad.md                 # RF → diseño → código → prueba
│   └── Cronograma_Gestion_Inmobiliaria_Equipo4.xlsx
├── backend/                            # COMP-01 a COMP-10: Django + DRF (una app por componente)
│   ├── apps/                           # cuentas, propiedades, contratos, inventario, finanzas, ...
│   ├── config/                         # settings, urls, wsgi
│   └── Dockerfile
├── frontend/                           # COMP-11 y COMP-12: Vue 3 + Vite servido por Nginx
│   ├── src/
│   ├── nginx.conf
│   └── Dockerfile
├── compose.yaml                        # frontend, backend y db (DADS §4)
├── .env.example                        # variables de entorno sin claves reales
├── db/
│   ├── schema.sql                      # Esquema de PostgreSQL 17 (MER-01 y MLD-01)
│   └── pruebas_schema.sql              # Pruebas de restricciones del esquema
├── Evidencias/                         # Evidencias de las actividades
└── README.md
```

### Versiones de los documentos

Cada documento conserva el mismo nombre de archivo; sus versiones están en el historial de Git y se identifican con tags.

| Documento | Versión | Fecha | Tag |
| :--- | :--- | :--- | :--- |
| Acta de Inicio | v0.1 | 18/11/2026 | `acta-v0.1` |
| Acta de Inicio | v1.0 | 24/11/2026 | `acta-v1.0` |
| SRS | v0.1 | 18/11/2026 | `srs-v0.1` |
| SRS | v1.0 | 24/11/2026 | `srs-v1.0` |
| SRS | v2.0 | 02/12/2026 | `srs-v2.0` |
| DAS | v0.1 | 02/12/2026 | `das-v0.1` |
| DADS | v0.1 | 02/12/2026 | `dads-v0.1` |
| DAS | v0.2 | 05/12/2026 | `das-v0.2` |
| DADS | v0.2 | 05/12/2026 | `dads-v0.2` |
| DADS | v0.3 | 05/12/2026 | `dads-v0.3` |
| SRS | v2.1 | 08/12/2026 | `srs-v2.1` |
| DAS | v0.3 | 08/12/2026 | `das-v0.3` |
| DADS | v0.4 | 08/12/2026 | `dads-v0.4` |

Las versiones SRS v2.1, DAS v0.3 y DADS v0.4 recogen las solicitudes de cambio CR-01 a CR-06, aprobadas por la Ing. Eleana Jerez por indicación verbal del 08/12/2026 y registradas por el equipo.

Para ver una versión anterior: `git show srs-v1.0:Docs/SRS/Grupo4_SRS.pdf > Grupo4_SRS_v1.0.pdf` (antes de la reorganización la ruta era `Docs/Grupo4_SRS.pdf`).
