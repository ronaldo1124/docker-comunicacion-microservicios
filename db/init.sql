-- Esquema inicial de la aplicación (se ejecuta en el primer arranque del contenedor db)
CREATE TABLE IF NOT EXISTS items (
    id SERIAL PRIMARY KEY,
    titulo VARCHAR(120) NOT NULL,
    descripcion TEXT NOT NULL,
    host_origen VARCHAR(80),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
