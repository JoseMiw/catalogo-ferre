-- 001_esquema_inicial.sql
-- Extensiones, las 4 tablas del catálogo, índices de búsqueda por texto,
-- trigger de actualizado_en y RLS.
-- Todo va en una transacción: si algo falla, no se aplica nada.

begin;

-- ---------------------------------------------------------------------------
-- Extensiones
-- ---------------------------------------------------------------------------
-- Supabase ya tiene el esquema "extensions"; un PostgreSQL limpio (CI) no.
create schema if not exists extensions;

create extension if not exists vector with schema extensions;   -- tipo vector(384)
create extension if not exists pg_trgm with schema extensions;  -- similitud por trigramas

-- ---------------------------------------------------------------------------
-- grupo: ~12 grupos para el filtro y la imagen genérica
-- ---------------------------------------------------------------------------
create table grupo (
    id                  bigint generated always as identity primary key,
    nombre              text not null check (btrim(nombre) <> ''),
    imagen_generica_url text
);

-- Único sin distinguir mayúsculas: "Otros" y "OTROS" serían el mismo grupo.
create unique index grupo_nombre_unico on grupo (lower(nombre));

-- ---------------------------------------------------------------------------
-- marca: Truper, Pavco, C&A...
-- ---------------------------------------------------------------------------
create table marca (
    id     bigint generated always as identity primary key,
    nombre text not null check (btrim(nombre) <> '')
);

-- Evita "TRUPER" y "Truper" como marcas distintas en el filtro.
create unique index marca_nombre_unico on marca (lower(nombre));

-- ---------------------------------------------------------------------------
-- producto: sin precio, costo, stock, proveedor ni ventas (minimización de datos)
-- ---------------------------------------------------------------------------
create table producto (
    id                   bigint generated always as identity primary key,
    codigo_taqini        text not null unique,      -- clave del upsert; texto por los ceros a la izquierda
    codigo_sayge         text,                      -- se muestra si existe; sin UNIQUE hasta confirmar SAYGE
    nombre_original      text not null,
    nombre_mostrar       text not null,
    categoria_origen     text,                      -- ~15% viene sin categoría
    grupo_id             bigint not null references grupo (id) on delete restrict,
    marca_id             bigint references marca (id) on delete set null,
    imagen_url           text,                      -- NULL: se usa la imagen genérica del grupo
    imagen_miniatura_url text,
    activo               boolean not null default true,
    en_vitrina           boolean not null default false,
    orden_vitrina        smallint check (orden_vitrina > 0),
    texto_normalizado    text not null,             -- nombre limpio + original, normalizados
    embedding            extensions.vector(384),    -- lo llena el script local de embeddings
    actualizado_en       timestamptz not null default now()
);

-- Búsqueda tolerante a errores de tipeo ("tuvo pbc" -> "tubo pvc").
-- GIN: lecturas rápidas; las escrituras solo ocurren al importar.
create index producto_texto_trgm
    on producto using gin (texto_normalizado extensions.gin_trgm_ops);

-- ---------------------------------------------------------------------------
-- sinonimo: sinónimos locales y abreviaturas, editables sin tocar código
-- ---------------------------------------------------------------------------
create table sinonimo (
    id       bigint generated always as identity primary key,
    termino  text not null unique,                  -- un término apunta a un solo canónico
    canonico text not null,
    tipo     text not null check (tipo in ('sinonimo', 'abreviatura'))
);

-- ---------------------------------------------------------------------------
-- Trigger: actualizado_en se renueva en cada UPDATE de producto,
-- venga del importador, de la subida de imágenes, de la vitrina o de SAYGE.
-- ---------------------------------------------------------------------------
create function fijar_actualizado_en()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
    new.actualizado_en := now();
    return new;
end;
$$;

create trigger producto_actualizado_en
    before update on producto
    for each row
    execute function fijar_actualizado_en();

-- ---------------------------------------------------------------------------
-- RLS sin políticas: cierra la API REST automática de Supabase (clave anon).
-- FastAPI se conecta como dueño de las tablas y no se ve afectada.
-- ---------------------------------------------------------------------------
alter table grupo    enable row level security;
alter table marca    enable row level security;
alter table producto enable row level security;
alter table sinonimo enable row level security;

commit;
