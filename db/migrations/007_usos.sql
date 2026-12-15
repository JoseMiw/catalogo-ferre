-- 007_usos.sql
-- "¿Para qué sirve?": qué buscar cuando el cliente describe un uso y no el nombre.
-- Ej.: "algo para destapar el desagüe" -> desatorador (ningún producto dice "destapar").
--
--   palabras:  tienen que estar TODAS en lo que escribe el vendedor, en cualquier
--              orden. Se comparan con full-text 'spanish': "destapar" también
--              encuentra "destapa".
--   buscar:    lo que se busca en su lugar (todas sus palabras en el nombre).
--   prioridad: 1 sale primero.
--
-- Si un producto de la lista no existe en un catálogo, esa fila no hace nada.
-- Todo en minúsculas y sin tildes, igual que el texto normalizado.
-- Idempotente: se puede correr otra vez; no pisa cambios hechos a mano.

begin;

create table if not exists uso (
    id        bigint generated always as identity primary key,
    palabras  text not null,
    buscar    text not null,
    prioridad smallint not null default 1,
    unique (palabras, buscar)
);

-- RLS sin políticas, como las demás tablas: cierra la API REST de Supabase.
alter table uso enable row level security;

insert into uso (palabras, buscar, prioridad) values
    -- Desagüe y agua
    ('destapar',          'desatorador',         1),
    ('desatorar',         'desatorador',         1),
    ('atorado',           'desatorador',         1),
    ('gotea cano',        'vastago',             1),
    ('gotea cano',        'empaque',             2),
    ('gotea cano',        'teflon',              3),
    ('goteando cano',     'vastago',             1),
    ('goteando cano',     'empaque',             2),
    ('goteando cano',     'teflon',              3),
    ('fuga agua',         'teflon',              1),
    ('fuga agua',         'silicona',            2),
    ('humedad pared',     'salitre',             1),
    ('humedad pared',     'imperm',              2),

    -- Protección
    ('proteger manos',    'guante',              1),
    ('proteger ojos',     'gafas',               1),
    ('proteger ojos',     'lente seguridad',     1),
    ('proteger cabeza',   'casco',               1),
    ('proteger oidos',    'tapon oido',          1),
    ('proteger polvo',    'mascarilla',          1),
    ('proteger polvo',    'respirador',          2),
    ('proteccion manos',  'guante',              1),
    ('proteccion ojos',   'gafas',               1),
    ('proteccion ojos',   'lente seguridad',     1),

    -- Cortar y perforar
    ('cortar fierro',     'disco corte metal',   1),
    ('cortar fierro',     'arco sierra',         2),
    ('cortar fierro',     'cizalla',             3),
    ('cortar metal',      'disco corte metal',   1),
    ('cortar metal',      'arco sierra',         2),
    ('cortar madera',     'serrucho',            1),
    ('cortar madera',     'disco madera',        2),
    ('cortar mayolica',   'disco continuo',      1),
    ('cortar mayolica',   'disco diam',          2),
    ('cortar vidrio',     'corta vidrio',        1),
    ('cortar tubo',       'corta tubo',          1),
    ('cortar tubo',       'arco sierra',         2),
    ('perforar pared',    'broca conc',          1),
    ('perforar pared',    'broca concreto',      1),
    ('hacer hueco',       'broca conc',          1),
    ('hacer hueco',       'broca concreto',      1),
    ('perforar madera',   'broca madera',        1),
    ('perforar metal',    'broca hss',           1),

    -- Pegar
    ('pegar tubo',        'pegamento pvc',       1),
    ('pegar mayolica',    'pegamento extra',     1),
    ('pegar mayolica',    'pegamento mayolica',  1),
    ('pegar madera',      'cola sint',           1),
    ('pegar madera',      'pegamento contacto',  2),
    ('pegar zapato',      'pegamento cont',      1),
    ('pegar zapato',      'pegamento contacto',  1),

    -- Pintar y lijar
    ('pintar',            'brocha',              1),
    ('pintar',            'rodillo',             2),
    ('pintar pared',      'latex',               1),
    ('pintar pared',      'rodillo',             2),
    ('pintar pared',      'brocha',              3),
    ('sacar pintura',     'removedor pintura',   1),
    ('sacar oxido',       'removedor oxido',     1),
    ('tapar hueco',       'masilla pared',       1),
    ('tapar hueco',       'masilla',             2),

    -- Plagas
    ('matar rata',        'raticida',            1),
    ('matar rata',        'trampa rata',         2),
    ('matar rata',        'trampa ratonera',     3),
    ('matar raton',       'raticida',            1),
    ('matar raton',       'trampa ratonera',     2),
    ('matar cucaracha',   'cucaracha',           1),
    ('matar hormiga',     'hormiga',             1),

    -- Otros
    ('aflojar perno',     'aceite spray',        1),
    ('aflojar tornillo',  'aceite spray',        1),
    ('medir corriente',   'multitester',         1),
    ('medir corriente',   'probador corriente',  2),
    ('tapar cable',       'cinta aisla',         1),
    ('tapar cable',       'cinta aislante',      1),
    ('puerta chirria',    'aceite spray',        1),
    ('puerta chirria',    'grasa',               2)
on conflict (palabras, buscar) do nothing;

commit;
