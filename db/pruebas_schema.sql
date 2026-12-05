-- Pruebas de db/schema.sql con datos ficticios. Cada bloque marcado Ex debe fallar (E1 a E11).
-- Ejecutar sobre una base vacía después de schema.sql: psql -f db/pruebas_schema.sql
\set ON_ERROR_STOP off
INSERT INTO usuario(username,password_hash,rol) VALUES ('prop','x','propietario'),('cont','x','contador'),('prop2','x','propietario');
INSERT INTO propietario(usuario_id,nombre,identificacion,correo) VALUES (1,'P','1700000000','p@x.ec'),(3,'P2','1700000001','p2@x.ec');
BEGIN;
INSERT INTO propiedad(codigo,tipo,metros_cuadrados,espacios,habitaciones,modalidad) VALUES ('D-01','departamento',80,4,2,'temporal'),('C-01','casa',120,6,3,'tradicional');
INSERT INTO propietario_propiedad VALUES (1,1),(2,1),(1,2);   -- D-01 tiene dos propietarios
COMMIT;
SELECT 'E10 propiedad sin propietario'; INSERT INTO propiedad(codigo,tipo,metros_cuadrados,espacios,habitaciones,modalidad) VALUES ('L-01','local',50,1,0,'tradicional');
INSERT INTO administrador_externo(nombre) VALUES ('Admin');
INSERT INTO inquilino(nombre) VALUES ('I');
BEGIN;
INSERT INTO contrato(propiedad_id,tipo,fecha_firma,fecha_inicio,fecha_fin,clausulas_terminacion,archivo_pdf) VALUES (1,'renta_temporal','2026-01-01','2026-01-01','2026-12-31','c','c.pdf');
INSERT INTO contrato_renta_temporal(contrato_id,administrador_id,porcentaje_comision) VALUES (1,1,25);
COMMIT;
BEGIN;
INSERT INTO contrato(propiedad_id,tipo,fecha_firma,fecha_inicio,fecha_fin,clausulas_terminacion,archivo_pdf) VALUES (2,'renta_fija','2026-01-01','2026-01-01','2026-12-31','c','c.pdf');
INSERT INTO contrato_renta_fija(contrato_id,inquilino_id,canon_mensual) VALUES (2,1,500);
COMMIT;
INSERT INTO deposito_garantia(contrato_id,monto,fecha_recepcion) VALUES (2,500,'2026-01-01');
-- fallan:
SELECT 'E1 garantia en renta temporal'; INSERT INTO deposito_garantia(contrato_id,monto,fecha_recepcion) VALUES (1,500,'2026-01-01');
SELECT 'E2 subtipo cruzado'; INSERT INTO contrato_renta_fija(contrato_id,inquilino_id,canon_mensual) VALUES (1,1,500);
SELECT 'E3 sin subtipo'; INSERT INTO contrato(propiedad_id,tipo,fecha_firma,fecha_inicio,fecha_fin,clausulas_terminacion,archivo_pdf) VALUES (2,'renta_fija','2027-01-01','2027-01-01','2027-12-31','c','c.pdf');
INSERT INTO periodo_mensual(propiedad_id,anio,mes) VALUES (1,2026,11);
INSERT INTO informe_mensual(periodo_id,numero_reservas,ingreso_bruto,archivo_pdf) VALUES (1,12,1000,'i.pdf');
SELECT 'E4 liquidacion con contrato fijo'; INSERT INTO liquidacion(informe_id,contrato_id,porcentaje_aplicado,comision) VALUES (1,2,25,250);
INSERT INTO liquidacion(informe_id,contrato_id,porcentaje_aplicado,comision) VALUES (1,1,25,250);
BEGIN; INSERT INTO movimiento(periodo_id,naturaleza,fecha,monto,comprobante) VALUES (1,'ingreso','2026-11-30',1000,'i.pdf');
INSERT INTO ingreso(movimiento_id,tipo,informe_id) VALUES (currval('movimiento_id_seq'),'ingreso_bruto',1); COMMIT;
BEGIN; INSERT INTO movimiento(periodo_id,naturaleza,fecha,monto,comprobante) VALUES (1,'egreso','2026-11-30',250,'l.pdf');
INSERT INTO egreso(movimiento_id,tipo,fecha_vencimiento,liquidacion_id) VALUES (currval('movimiento_id_seq'),'servicio_administracion','2026-12-10',(SELECT id FROM liquidacion)); COMMIT;
BEGIN; INSERT INTO movimiento(periodo_id,naturaleza,fecha,monto,comprobante) VALUES (1,'egreso','2026-11-20',40,'luz.pdf');
INSERT INTO egreso(movimiento_id,tipo,fecha_vencimiento) VALUES (currval('movimiento_id_seq'),'servicio_basico','2026-12-05'); COMMIT;
SELECT 'E5 ingreso sobre movimiento egreso'; INSERT INTO ingreso(movimiento_id,tipo) VALUES (3,'canon');
SELECT 'E6 pagado sin comprobante'; UPDATE egreso SET estado_pago='pagado' WHERE movimiento_id=3;
SELECT 'E7 cierre con pendientes'; UPDATE periodo_mensual SET estado='cerrado',cerrado_por=1,fecha_cierre=now() WHERE id=1;
UPDATE egreso SET estado_pago='pagado',comprobante_pago='p.pdf';
SELECT 'E11 cierre por un usuario que no es propietario'; UPDATE periodo_mensual SET estado='cerrado',cerrado_por=2,fecha_cierre=now() WHERE id=1;
UPDATE periodo_mensual SET estado='cerrado',cerrado_por=3,fecha_cierre=now() WHERE id=1;   -- cierra el copropietario
SELECT 'E8 borrar en mes cerrado'; DELETE FROM movimiento WHERE id=3;
SELECT 'E9 editar egreso en mes cerrado'; UPDATE egreso SET comprobante_pago='x.pdf' WHERE movimiento_id=3;
SELECT * FROM v_utilidad_mensual;
