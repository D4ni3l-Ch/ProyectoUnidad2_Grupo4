"""Especialización disjunta y total de CONTRATO (MER-01), igual que db/schema.sql.

Disjunta: cada subtipo apunta al par (id, tipo) del contrato, así un contrato de renta fija no puede
tener fila en contrato_renta_temporal. Total: trigger diferido que exige la fila del subtipo al confirmar.
"""
from django.db import migrations

SQL = """
ALTER TABLE contrato_renta_fija ADD CONSTRAINT crf_contrato_tipo_fk
    FOREIGN KEY (contrato_id, tipo) REFERENCES contrato (id, tipo) ON DELETE CASCADE;
ALTER TABLE contrato_renta_temporal ADD CONSTRAINT crt_contrato_tipo_fk
    FOREIGN KEY (contrato_id, tipo) REFERENCES contrato (id, tipo) ON DELETE CASCADE;

CREATE FUNCTION fn_exigir_subtipo_contrato() RETURNS trigger AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM contrato WHERE id = NEW.id) THEN
        RETURN NULL;   -- se borró en la misma transacción
    END IF;
    IF NOT EXISTS (SELECT 1 FROM contrato_renta_fija WHERE contrato_id = NEW.id)
       AND NOT EXISTS (SELECT 1 FROM contrato_renta_temporal WHERE contrato_id = NEW.id) THEN
        RAISE EXCEPTION 'El contrato % no tiene datos de renta fija ni de renta temporal', NEW.id
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER tg_contrato_subtipo
    AFTER INSERT ON contrato DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION fn_exigir_subtipo_contrato();
"""

REVERSA = """
DROP TRIGGER IF EXISTS tg_contrato_subtipo ON contrato;
DROP FUNCTION IF EXISTS fn_exigir_subtipo_contrato();
ALTER TABLE contrato_renta_temporal DROP CONSTRAINT IF EXISTS crt_contrato_tipo_fk;
ALTER TABLE contrato_renta_fija DROP CONSTRAINT IF EXISTS crf_contrato_tipo_fk;
"""


class Migration(migrations.Migration):
    dependencies = [("contratos", "0001_initial")]
    operations = [migrations.RunSQL(SQL, REVERSA)]
