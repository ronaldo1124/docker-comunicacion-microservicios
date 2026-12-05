# ==============================================================================
# Contenedor 2: Base de Datos (PostgreSQL)
# Imagen base oficial con versión fija (no «latest»)
# ==============================================================================
FROM postgres:16-alpine

LABEL description="Contenedor 2 - PostgreSQL con el esquema inicial de la aplicación"

# Los scripts de /docker-entrypoint-initdb.d se ejecutan una sola vez,
# cuando el volumen de datos está vacío (primer arranque).
COPY init.sql /docker-entrypoint-initdb.d/01-init.sql
