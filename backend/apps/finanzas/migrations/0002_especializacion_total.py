"""Especialización disjunta y total de MOVIMIENTO (MER-01), igual que db/schema.sql."""
from django.db import migrations

SQL = """
ALTER TABLE ingreso ADD CONSTRAINT ingreso_movimiento_naturaleza_fk
    FOREIGN KEY (movimiento_id, naturaleza) REFERENCES movimiento (id, naturaleza) ON DELETE CASCADE;
ALTER TABLE egreso ADD CONSTRAINT egreso_movimiento_naturaleza_fk
    FOREIGN KEY (movimiento_id, naturaleza) REFERENCES movimiento (id, naturaleza) ON DELETE CASCADE;

CREATE FUNCTION fn_exigir_subtipo_movimiento() RETURNS trigger AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM movimiento WHERE id = NEW.id) THEN
        RETURN NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM ingreso WHERE movimiento_id = NEW.id)
       AND NOT EXISTS (SELECT 1 FROM egreso WHERE movimiento_id = NEW.id) THEN
        RAISE EXCEPTION 'El movimiento % no es ingreso ni egreso', NEW.id USING ERRCODE = 'check_violation';
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER tg_movimiento_subtipo
    AFTER INSERT ON movimiento DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION fn_exigir_subtipo_movimiento();
"""

REVERSA = """
DROP TRIGGER IF EXISTS tg_movimiento_subtipo ON movimiento;
DROP FUNCTION IF EXISTS fn_exigir_subtipo_movimiento();
ALTER TABLE egreso DROP CONSTRAINT IF EXISTS egreso_movimiento_naturaleza_fk;
ALTER TABLE ingreso DROP CONSTRAINT IF EXISTS ingreso_movimiento_naturaleza_fk;
"""


class Migration(migrations.Migration):
    dependencies = [("finanzas", "0001_initial")]
    operations = [migrations.RunSQL(SQL, REVERSA)]
