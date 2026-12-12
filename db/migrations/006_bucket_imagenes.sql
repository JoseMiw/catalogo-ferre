-- 006_bucket_imagenes.sql
-- Bucket de Supabase Storage para las fotos de los productos (WebP en dos tamaños).
--
-- public = true: cualquiera puede VER las fotos con su dirección pública (el
-- catálogo las muestra sin login). Para SUBIR o BORRAR hace falta la clave
-- secreta, que solo tiene la API; por eso no se crean políticas de escritura.
--
-- La API ya convierte todo a WebP y nunca pasa de ~1 MB; los límites de aquí
-- son una segunda barrera por si algo falla.

begin;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('imagenes', 'imagenes', true, 5242880, array['image/webp'])  -- 5 MB
on conflict (id) do update
set public             = excluded.public,
    file_size_limit    = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

commit;
