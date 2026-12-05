-- =====================================================================
-- Sistema Web de Gestión Inmobiliaria · Grupo 4
-- db/schema.sql · esquema inicial para PostgreSQL 17 (MER-01, DADS v0.1)
-- Evidencia académica: en la implementación lo generan las migraciones
-- de Django. No contiene contraseñas ni datos personales reales.
-- Incluye CR-01 (devolución de garantía), CR-02 (comprobante de pago)
-- y CR-03 (ingreso bruto tomado del informe mensual). Especializaciones
-- CONTRATO (renta fija / renta temporal) y MOVIMIENTO (ingreso / egreso).
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS btree_gist;  -- necesaria para EXCLUDE con fechas

-- ---------- Usuarios y roles (en Django: auth_user + grupos) ----------
CREATE TABLE usuario (
    id              BIGSERIAL PRIMARY KEY,
    username        VARCHAR(150) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,             -- Argon2/PBKDF2, nunca texto plano
    rol             VARCHAR(20)  NOT NULL CHECK (rol IN ('administrador', 'propietario', 'contador')),
    activo          BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE propietario (
    id              BIGSERIAL PRIMARY KEY,
    usuario_id      BIGINT UNIQUE REFERENCES usuario(id) ON DELETE RESTRICT,
    nombre          VARCHAR(150) NOT NULL,
    identificacion  VARCHAR(20)  NOT NULL UNIQUE,
    correo          VARCHAR(254) NOT NULL
);

-- ---------- Propiedades (RF-02, RF-03) ----------
CREATE TABLE propiedad (
    id                BIGSERIAL PRIMARY KEY,
    codigo            VARCHAR(30)  NOT NULL UNIQUE,
    tipo              VARCHAR(20)  NOT NULL CHECK (tipo IN ('casa', 'departamento', 'local')),
    metros_cuadrados  NUMERIC(8,2) NOT NULL CHECK (metros_cuadrados > 0),
    espacios          SMALLINT     NOT NULL CHECK (espacios >= 0),
    habitaciones      SMALLINT     NOT NULL CHECK (habitaciones >= 0),
    tipo_cerraduras   VARCHAR(60),
    infraestructura   TEXT,
    amoblada          BOOLEAN      NOT NULL DEFAULT FALSE,
    modalidad         VARCHAR(12)  NOT NULL CHECK (modalidad IN ('tradicional', 'temporal')),
    estado            VARCHAR(20)  NOT NULL DEFAULT 'disponible'
                      CHECK (estado IN ('disponible', 'ocupada', 'mantenimiento')),
    activa            BOOLEAN      NOT NULL DEFAULT TRUE   -- se inactiva si tiene historial (no se borra)
);

-- PROPIETARIO gestiona PROPIEDAD es N:M (revisión docente; CR-06): una propiedad
-- puede tener varios propietarios y un propietario varias propiedades.
CREATE TABLE propietario_propiedad (
    propietario_id  BIGINT NOT NULL REFERENCES propietario(id) ON DELETE RESTRICT,
    propiedad_id    BIGINT NOT NULL REFERENCES propiedad(id) ON DELETE CASCADE,
    PRIMARY KEY (propietario_id, propiedad_id)
);

CREATE TABLE historial_modalidad (
    id            BIGSERIAL PRIMARY KEY,
    propiedad_id  BIGINT NOT NULL REFERENCES propiedad(id) ON DELETE CASCADE,
    modalidad     VARCHAR(12) NOT NULL CHECK (modalidad IN ('tradicional', 'temporal')),
    desde         DATE NOT NULL,
    hasta         DATE,
    CHECK (hasta IS NULL OR hasta >= desde)
);

-- ---------- Contratos (RF-04 a RF-07) ----------
CREATE TABLE inquilino (
    id      BIGSERIAL PRIMARY KEY,
    nombre  VARCHAR(150) NOT NULL,
    correo  VARCHAR(254)                           -- dato de contacto opcional (RN-11)
);

CREATE TABLE administrador_externo (
    id        BIGSERIAL PRIMARY KEY,
    nombre    VARCHAR(150) NOT NULL,
    contacto  VARCHAR(150)
);

-- CONTRATO es el supertipo; CONTRATO_RENTA_FIJA y CONTRATO_RENTA_TEMPORAL sus
-- subtipos (especialización disjunta y total, MER-01). Una tabla por entidad:
-- el subtipo comparte la clave del supertipo. Disjunta: el par (id, tipo)
-- obliga a que cada subtipo apunte a un contrato de su mismo tipo.
-- Total: trigger diferido que exige la fila del subtipo al confirmar.
CREATE TABLE contrato (
    id                    BIGSERIAL PRIMARY KEY,
    propiedad_id          BIGINT NOT NULL REFERENCES propiedad(id) ON DELETE RESTRICT,
    tipo                  VARCHAR(14) NOT NULL CHECK (tipo IN ('renta_fija', 'renta_temporal')),  -- discriminador
    fecha_firma           DATE NOT NULL,
    fecha_inicio          DATE NOT NULL,
    fecha_fin             DATE NOT NULL,
    estado                VARCHAR(10) NOT NULL DEFAULT 'vigente' CHECK (estado IN ('vigente', 'vencido', 'terminado')),
    fecha_terminacion     DATE,
    motivo_terminacion    TEXT,
    clausulas_terminacion TEXT NOT NULL,
    archivo_pdf           VARCHAR(255) NOT NULL,   -- ruta relativa en el volumen /media (RNF-02)
    contrato_anterior_id  BIGINT REFERENCES contrato(id),  -- renovación sin sobrescribir (RF-07)
    UNIQUE (id, tipo),
    CHECK (fecha_fin > fecha_inicio),
    CHECK (estado <> 'terminado' OR (fecha_terminacion IS NOT NULL AND motivo_terminacion IS NOT NULL)),
    -- una propiedad no puede tener dos contratos no terminados que se solapen (RF-07: la renovación empieza donde termina el anterior)
    EXCLUDE USING gist (propiedad_id WITH =, daterange(fecha_inicio, fecha_fin, '[]') WITH &&)
        WHERE (estado <> 'terminado')
);

-- Contrato de arrendamiento: inquilino con canon mensual (RN-11)
CREATE TABLE contrato_renta_fija (
    contrato_id    BIGINT PRIMARY KEY,
    tipo           VARCHAR(14) NOT NULL DEFAULT 'renta_fija' CHECK (tipo = 'renta_fija'),
    inquilino_id   BIGINT NOT NULL REFERENCES inquilino(id) ON DELETE RESTRICT,
    canon_mensual  NUMERIC(12,2) NOT NULL CHECK (canon_mensual > 0),
    FOREIGN KEY (contrato_id, tipo) REFERENCES contrato(id, tipo) ON DELETE CASCADE
);

-- Contrato de administración: administrador externo con porcentaje o monto fijo (RN-04, RN-11)
CREATE TABLE contrato_renta_temporal (
    contrato_id          BIGINT PRIMARY KEY,
    tipo                 VARCHAR(14) NOT NULL DEFAULT 'renta_temporal' CHECK (tipo = 'renta_temporal'),
    administrador_id     BIGINT NOT NULL REFERENCES administrador_externo(id) ON DELETE RESTRICT,
    porcentaje_comision  NUMERIC(5,2),
    monto_fijo           NUMERIC(12,2),
    FOREIGN KEY (contrato_id, tipo) REFERENCES contrato(id, tipo) ON DELETE CASCADE,
    CHECK ((porcentaje_comision IN (20, 25, 30) AND monto_fijo IS NULL)
           OR (porcentaje_comision IS NULL AND monto_fijo > 0))
);

-- CR-01: la garantía es un depósito, no un ingreso; solo existe en renta fija
CREATE TABLE deposito_garantia (
    id                BIGSERIAL PRIMARY KEY,
    contrato_id       BIGINT NOT NULL UNIQUE REFERENCES contrato_renta_fija(contrato_id) ON DELETE RESTRICT,
    monto             NUMERIC(12,2) NOT NULL CHECK (monto > 0),
    fecha_recepcion   DATE NOT NULL,
    fecha_devolucion  DATE,
    monto_devuelto    NUMERIC(12,2),
    CHECK ((fecha_devolucion IS NULL) = (monto_devuelto IS NULL)),
    CHECK (monto_devuelto IS NULL OR (monto_devuelto >= 0 AND monto_devuelto <= monto))
);


-- ---------- Inventario (RF-08 a RF-10) ----------
CREATE TABLE item_inventario (
    id               BIGSERIAL PRIMARY KEY,
    propiedad_id     BIGINT NOT NULL REFERENCES propiedad(id) ON DELETE RESTRICT,
    descripcion      VARCHAR(150) NOT NULL,
    categoria        VARCHAR(60)  NOT NULL,
    cantidad         INTEGER      NOT NULL CHECK (cantidad > 0),
    precio_unitario  NUMERIC(12,2) NOT NULL CHECK (precio_unitario > 0),
    estado           VARCHAR(12)  NOT NULL DEFAULT 'nuevo'
                     CHECK (estado IN ('nuevo', 'bueno', 'regular', 'danado', 'baja')),
    fecha_registro   DATE NOT NULL DEFAULT CURRENT_DATE,
    observaciones    TEXT
);

CREATE TABLE novedad_inventario (
    id              BIGSERIAL PRIMARY KEY,
    item_id         BIGINT NOT NULL REFERENCES item_inventario(id) ON DELETE RESTRICT,
    fecha           DATE NOT NULL,
    tipo            VARCHAR(5) NOT NULL CHECK (tipo IN ('dano', 'baja')),
    monto_perdida   NUMERIC(12,2) NOT NULL CHECK (monto_perdida >= 0),
    responsable     VARCHAR(25) NOT NULL CHECK (responsable IN ('administrador_externo', 'propietario')),
    descripcion     TEXT NOT NULL
);

-- valor del equipamiento activo (RF-09): se calcula, no se guarda
CREATE VIEW v_valor_equipamiento AS
SELECT propiedad_id, SUM(cantidad * precio_unitario)::NUMERIC(14,2) AS valor_activo
FROM item_inventario
WHERE estado <> 'baja'
GROUP BY propiedad_id;

-- ---------- Periodos, informes, liquidaciones y movimientos ----------
CREATE TABLE periodo_mensual (
    id            BIGSERIAL PRIMARY KEY,
    propiedad_id  BIGINT NOT NULL REFERENCES propiedad(id) ON DELETE RESTRICT,
    anio          SMALLINT NOT NULL CHECK (anio BETWEEN 2026 AND 2100),
    mes           SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    estado        VARCHAR(7) NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto', 'cerrado')),
    cerrado_por   BIGINT REFERENCES usuario(id),
    fecha_cierre  TIMESTAMPTZ,
    UNIQUE (propiedad_id, anio, mes),
    CHECK (estado = 'abierto' OR (cerrado_por IS NOT NULL AND fecha_cierre IS NOT NULL))  -- RNF-03
);

CREATE TABLE informe_mensual (
    id               BIGSERIAL PRIMARY KEY,
    periodo_id       BIGINT NOT NULL UNIQUE REFERENCES periodo_mensual(id) ON DELETE RESTRICT,
    numero_reservas  INTEGER NOT NULL CHECK (numero_reservas >= 0),
    ingreso_bruto    NUMERIC(12,2) NOT NULL CHECK (ingreso_bruto >= 0),
    archivo_pdf      VARCHAR(255) NOT NULL
);

CREATE TABLE liquidacion (
    id                   BIGSERIAL PRIMARY KEY,
    informe_id           BIGINT NOT NULL UNIQUE REFERENCES informe_mensual(id) ON DELETE RESTRICT,
    contrato_id          BIGINT NOT NULL REFERENCES contrato_renta_temporal(contrato_id) ON DELETE RESTRICT,
    porcentaje_aplicado  NUMERIC(5,2),                -- NULL si el contrato pacta monto fijo
    comision             NUMERIC(12,2) NOT NULL CHECK (comision >= 0),
    creada_en            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- MOVIMIENTO es el supertipo; INGRESO y EGRESO sus subtipos (disjunta y total)
CREATE TABLE movimiento (
    id           BIGSERIAL PRIMARY KEY,
    periodo_id   BIGINT NOT NULL REFERENCES periodo_mensual(id) ON DELETE RESTRICT,
    naturaleza   VARCHAR(7) NOT NULL CHECK (naturaleza IN ('ingreso', 'egreso')),  -- discriminador
    fecha        DATE NOT NULL,
    monto        NUMERIC(12,2) NOT NULL CHECK (monto > 0),
    comprobante  VARCHAR(255) NOT NULL,          -- RF-13: sin comprobante no se guarda
    UNIQUE (id, naturaleza)
);

CREATE TABLE ingreso (
    movimiento_id  BIGINT PRIMARY KEY,
    naturaleza     VARCHAR(7) NOT NULL DEFAULT 'ingreso' CHECK (naturaleza = 'ingreso'),
    tipo           VARCHAR(13) NOT NULL CHECK (tipo IN ('canon', 'ingreso_bruto')),
    informe_id     BIGINT UNIQUE REFERENCES informe_mensual(id),   -- CR-03
    FOREIGN KEY (movimiento_id, naturaleza) REFERENCES movimiento(id, naturaleza) ON DELETE CASCADE,
    CHECK ((tipo = 'ingreso_bruto') = (informe_id IS NOT NULL))     -- el ingreso bruto viene del informe
);

CREATE TABLE egreso (
    movimiento_id      BIGINT PRIMARY KEY,
    naturaleza         VARCHAR(7) NOT NULL DEFAULT 'egreso' CHECK (naturaleza = 'egreso'),
    tipo               VARCHAR(25) NOT NULL CHECK (tipo IN ('servicio_basico', 'alicuota', 'mantenimiento',
                           'reparacion', 'reposicion', 'servicio_administracion')),
    fecha_vencimiento  DATE NOT NULL,
    estado_pago        VARCHAR(9) NOT NULL DEFAULT 'pendiente' CHECK (estado_pago IN ('pendiente', 'pagado')),
    comprobante_pago   VARCHAR(255),
    liquidacion_id     BIGINT UNIQUE REFERENCES liquidacion(id),
    FOREIGN KEY (movimiento_id, naturaleza) REFERENCES movimiento(id, naturaleza) ON DELETE CASCADE,
    CHECK (estado_pago = 'pendiente' OR comprobante_pago IS NOT NULL),                   -- CR-02
    CHECK ((tipo = 'servicio_administracion') = (liquidacion_id IS NOT NULL))            -- la comisión nace de la liquidación
);


-- ---------- Auditoría y avisos ----------
CREATE TABLE bitacora (
    id          BIGSERIAL PRIMARY KEY,
    usuario_id  BIGINT REFERENCES usuario(id),
    fecha       TIMESTAMPTZ NOT NULL DEFAULT now(),
    accion      VARCHAR(20) NOT NULL CHECK (accion IN ('crear', 'modificar', 'eliminar', 'cerrar_mes')),
    entidad     VARCHAR(40) NOT NULL,
    entidad_id  BIGINT NOT NULL,
    detalle     JSONB
);

CREATE TABLE aviso (                                      -- todos los avisos son en la plataforma
    id                BIGSERIAL PRIMARY KEY,
    tipo              VARCHAR(25) NOT NULL CHECK (tipo IN ('vencimiento_contrato', 'pago_pendiente', 'cierre_pendiente')),
    usuario_id        BIGINT NOT NULL REFERENCES usuario(id),  -- destinatario: el Propietario
    referencia_id     BIGINT NOT NULL,                        -- contrato, egreso o periodo
    fecha_programada  DATE NOT NULL,
    generado_en       TIMESTAMPTZ,
    leido             BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (tipo, referencia_id, fecha_programada)            -- el comando diario no duplica avisos
);

-- ---------- Especialización total (MER-01) ----------
-- Al confirmar la transacción, cada supertipo debe tener su fila de subtipo.
CREATE FUNCTION fn_exigir_subtipo() RETURNS trigger AS $$
BEGIN
    IF TG_TABLE_NAME = 'contrato' THEN
        IF NOT EXISTS (SELECT 1 FROM contrato_renta_fija WHERE contrato_id = NEW.id)
           AND NOT EXISTS (SELECT 1 FROM contrato_renta_temporal WHERE contrato_id = NEW.id) THEN
            RAISE EXCEPTION 'El contrato % no tiene datos de renta fija ni de renta temporal', NEW.id
                USING ERRCODE = 'check_violation';
        END IF;
    ELSE
        IF NOT EXISTS (SELECT 1 FROM ingreso WHERE movimiento_id = NEW.id)
           AND NOT EXISTS (SELECT 1 FROM egreso WHERE movimiento_id = NEW.id) THEN
            RAISE EXCEPTION 'El movimiento % no es ingreso ni egreso', NEW.id
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION fn_exigir_propietario() RETURNS trigger AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM propietario_propiedad WHERE propiedad_id = NEW.id) THEN
        RAISE EXCEPTION 'La propiedad % no tiene propietario (participación (1,N))', NEW.id
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_propiedad_propietario AFTER INSERT ON propiedad
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION fn_exigir_propietario();

CREATE CONSTRAINT TRIGGER trg_contrato_subtipo AFTER INSERT ON contrato
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION fn_exigir_subtipo();
CREATE CONSTRAINT TRIGGER trg_movimiento_subtipo AFTER INSERT ON movimiento
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION fn_exigir_subtipo();

-- ---------- Bloqueo de periodos cerrados (RF-19, RNF-03) ----------
-- Defensa en profundidad: la vista de Django ya lo impide; la base lo garantiza.
CREATE FUNCTION fn_bloquear_periodo_cerrado() RETURNS trigger AS $$
DECLARE
    v_periodo BIGINT;
BEGIN
    IF TG_TABLE_NAME = 'movimiento' THEN
        v_periodo := COALESCE(NEW.periodo_id, OLD.periodo_id);
    ELSIF TG_TABLE_NAME IN ('ingreso', 'egreso') THEN
        SELECT m.periodo_id INTO v_periodo FROM movimiento m
        WHERE m.id = COALESCE(NEW.movimiento_id, OLD.movimiento_id);
    ELSE  -- liquidacion: el periodo se obtiene del informe
        SELECT i.periodo_id INTO v_periodo FROM informe_mensual i
        WHERE i.id = COALESCE(NEW.informe_id, OLD.informe_id);
    END IF;
    IF EXISTS (SELECT 1 FROM periodo_mensual WHERE id = v_periodo AND estado = 'cerrado') THEN
        RAISE EXCEPTION 'El periodo % está cerrado y no admite cambios', v_periodo
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_movimiento_periodo_cerrado
    BEFORE INSERT OR UPDATE OR DELETE ON movimiento
    FOR EACH ROW EXECUTE FUNCTION fn_bloquear_periodo_cerrado();

CREATE TRIGGER trg_ingreso_periodo_cerrado
    BEFORE INSERT OR UPDATE OR DELETE ON ingreso
    FOR EACH ROW EXECUTE FUNCTION fn_bloquear_periodo_cerrado();

CREATE TRIGGER trg_egreso_periodo_cerrado
    BEFORE INSERT OR UPDATE OR DELETE ON egreso
    FOR EACH ROW EXECUTE FUNCTION fn_bloquear_periodo_cerrado();

CREATE TRIGGER trg_liquidacion_periodo_cerrado
    BEFORE INSERT OR UPDATE OR DELETE ON liquidacion
    FOR EACH ROW EXECUTE FUNCTION fn_bloquear_periodo_cerrado();

-- El cierre exige servicios básicos y comisión pagados (RN-12)
CREATE FUNCTION fn_validar_cierre() RETURNS trigger AS $$
BEGIN
    IF NEW.estado = 'cerrado' AND OLD.estado = 'abierto' THEN
        IF NOT EXISTS (SELECT 1 FROM propietario_propiedad pp JOIN propietario p ON p.id = pp.propietario_id
                       WHERE pp.propiedad_id = NEW.propiedad_id AND p.usuario_id = NEW.cerrado_por) THEN
            RAISE EXCEPTION 'Solo un propietario de la propiedad puede cerrar el mes (RF-19, CR-06)'
                USING ERRCODE = 'check_violation';
        END IF;
        IF EXISTS (SELECT 1 FROM movimiento m JOIN egreso e ON e.movimiento_id = m.id
                   WHERE m.periodo_id = NEW.id
                     AND e.tipo IN ('servicio_basico', 'servicio_administracion')
                     AND e.estado_pago = 'pendiente') THEN
            RAISE EXCEPTION 'No se puede cerrar: hay servicios básicos o comisión pendientes de pago'
                USING ERRCODE = 'check_violation';
        END IF;
    ELSIF OLD.estado = 'cerrado' THEN
        RAISE EXCEPTION 'Un periodo cerrado no se reabre' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validar_cierre
    BEFORE UPDATE ON periodo_mensual
    FOR EACH ROW EXECUTE FUNCTION fn_validar_cierre();

-- ---------- Índices (solo en claves foráneas y campos de filtro, RNF-06) ----------
CREATE INDEX ix_propiedad_propietarios  ON propietario_propiedad (propiedad_id);
CREATE INDEX ix_contrato_propiedad_fin  ON contrato (propiedad_id, fecha_fin);
CREATE INDEX ix_contrato_fin_vigente    ON contrato (fecha_fin) WHERE estado = 'vigente';
CREATE INDEX ix_crf_inquilino           ON contrato_renta_fija (inquilino_id);
CREATE INDEX ix_crt_administrador       ON contrato_renta_temporal (administrador_id);
CREATE INDEX ix_item_propiedad          ON item_inventario (propiedad_id);
CREATE INDEX ix_novedad_item            ON novedad_inventario (item_id);
CREATE INDEX ix_movimiento_periodo      ON movimiento (periodo_id);
CREATE INDEX ix_egreso_pendientes       ON egreso (fecha_vencimiento) WHERE estado_pago = 'pendiente';
CREATE INDEX ix_liquidacion_contrato    ON liquidacion (contrato_id);
CREATE INDEX ix_bitacora_entidad        ON bitacora (entidad, entidad_id);
CREATE INDEX ix_aviso_no_leido         ON aviso (usuario_id) WHERE NOT leido;

-- ---------- Utilidad neta mensual por propiedad (RF-16, RN-10) ----------
CREATE VIEW v_utilidad_mensual AS
SELECT p.propiedad_id, p.anio, p.mes,
       COALESCE(SUM(m.monto) FILTER (WHERE m.naturaleza = 'ingreso'), 0)                          AS ingresos_brutos,
       COALESCE(SUM(m.monto) FILTER (WHERE e.tipo = 'servicio_administracion'), 0)                AS comision,
       COALESCE(SUM(m.monto) FILTER (WHERE m.naturaleza = 'egreso'
                                       AND e.tipo <> 'servicio_administracion'), 0)               AS egresos_operativos,
       COALESCE(SUM(CASE WHEN m.naturaleza = 'ingreso' THEN m.monto ELSE -m.monto END), 0)         AS utilidad_neta
FROM periodo_mensual p
LEFT JOIN movimiento m ON m.periodo_id = p.id
LEFT JOIN egreso e     ON e.movimiento_id = m.id
GROUP BY p.propiedad_id, p.anio, p.mes;
