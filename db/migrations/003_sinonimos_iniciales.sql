-- 003_sinonimos_iniciales.sql
-- Abreviaturas del export y sinónimos de mostrador conocidos hasta ahora.
-- La normalización (expandir_terminos) cambia cada termino por su canonico.
-- Todo en minúsculas y sin tildes, igual que el texto normalizado.
-- Idempotente: si un termino ya existe, no se toca (respeta cambios hechos a mano).

begin;

insert into sinonimo (termino, canonico, tipo) values
    ('torn',      'tornillo',    'abreviatura'),
    ('pint',      'pintura',     'abreviatura'),
    ('pegam',     'pegamento',   'abreviatura'),
    ('desatorad', 'desatorador', 'abreviatura'),
    ('gl',        'galon',       'abreviatura'),
    ('bsa',       'bolsa',       'abreviatura'),
    ('bco',       'blanco',      'abreviatura'),
    ('c/r',       'con rosca',   'abreviatura'),
    ('s/t',       'sin tapa',    'abreviatura'),
    ('c/t',       'con tuerca',  'abreviatura'),
    ('und',       'unidades',    'abreviatura'),
    ('p/',        'para',        'abreviatura'),
    ('empalme',   'union',       'sinonimo')
on conflict (termino) do nothing;

commit;
