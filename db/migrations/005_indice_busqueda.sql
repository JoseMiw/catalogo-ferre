-- 005_indice_busqueda.sql
-- Índice de full-text para la búsqueda: encuentra rápido los productos que tienen
-- TODAS las palabras de la consulta (con la medida exacta, ej. '3/4').
-- Complementa al índice de trigramas de la 001, que tolera errores de tipeo.
--
-- 'spanish': entiende plurales ("tubos" = "tubo") e ignora palabras vacías ("para").
-- La consulta debe usar EXACTAMENTE la misma expresión para aprovechar el índice:
--     to_tsvector('spanish', texto_normalizado)

begin;

create index producto_texto_fts
    on producto using gin (to_tsvector('spanish', texto_normalizado));

commit;
