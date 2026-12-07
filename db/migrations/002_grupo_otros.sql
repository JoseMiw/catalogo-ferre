-- 002_grupo_otros.sql
-- Grupo por defecto "Otros": el importador asigna aquí los productos
-- que no encajan en ningún grupo (producto.grupo_id es obligatorio).
-- Idempotente: si "Otros" ya existe, no hace nada.

begin;

insert into grupo (nombre)
values ('Otros')
on conflict (lower(nombre)) do nothing;

commit;
