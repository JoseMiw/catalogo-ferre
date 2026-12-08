-- 004_marcas_iniciales.sql
-- Marcas conocidas: detectar_marca las busca dentro del nombre del producto.
-- Se escriben como deben verse en pantalla.
-- Idempotente: lower(nombre) es único, así que una marca existente no se duplica.

begin;

insert into marca (nombre) values
    -- herramientas
    ('Truper'), ('Pretul'), ('Stanley'), ('Bosch'),
    -- gasfitería y PVC
    ('Pavco'), ('Nicoll'), ('C&A'), ('Oatey'),
    -- pinturas
    ('CPP'), ('Vencedor'), ('Tekno'),
    -- electricidad e iluminación
    ('Indeco'), ('Celsa'), ('Ticino'), ('Philips'), ('Opalux'),
    -- cintas y adhesivos
    ('Pegafan'), ('Sika'), ('Tekbond'), ('Terokal'),
    -- cerrajería
    ('Forte'), ('Cantol')
on conflict (lower(nombre)) do nothing;

commit;
