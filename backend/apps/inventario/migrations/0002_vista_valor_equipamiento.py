"""Vista v_valor_equipamiento de db/schema.sql (RF-09): el valor activo se calcula, no se guarda."""
from django.db import migrations

SQL = """
CREATE VIEW v_valor_equipamiento AS
SELECT propiedad_id, SUM(cantidad * precio_unitario)::NUMERIC(14,2) AS valor_activo
FROM item_inventario
WHERE estado <> 'baja'
GROUP BY propiedad_id;
"""


class Migration(migrations.Migration):
    dependencies = [("inventario", "0001_initial")]
    operations = [migrations.RunSQL(SQL, "DROP VIEW IF EXISTS v_valor_equipamiento;")]
