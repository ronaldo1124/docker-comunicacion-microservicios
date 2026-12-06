#!/usr/bin/env bash
# ==============================================================================
# Pipeline común para los servicios de CI en la nube (CircleCI y GitHub Actions)
# Construye las dos imágenes, levanta los contenedores y ejecuta las pruebas.
#
# Uso:   IMAGE_TAG=<etiqueta> [DB_PASSWORD=<secreto>] bash scripts/ci/pipeline.sh
# Requiere: docker (con compose), curl, jq y openssl.
# ==============================================================================
set -euo pipefail

IMAGE_TAG="${IMAGE_TAG:-ci}"
APP_URL="${APP_URL:-http://localhost:${APP_PORT:-5000}}"

paso() { echo; echo "=================================================="; echo " $*"; echo "=================================================="; }

limpiar() {
    status=$?
    if [ "$status" -ne 0 ]; then
        paso "FALLO (código $status): logs de diagnóstico"
        docker compose logs || true
    fi
    paso "Limpieza de contenedores y volúmenes"
    docker compose down -v || true
    exit "$status"
}
trap limpiar EXIT

# ------------------------------------------------------------------------------
paso "1. Preparación del entorno"
# ------------------------------------------------------------------------------
if [ -z "${DB_PASSWORD:-}" ]; then
    # Sin contraseña escrita en el código: si el servicio no define el secreto,
    # se genera una aleatoria que solo vive durante esta ejecución.
    DB_PASSWORD="$(openssl rand -hex 16)"
    echo "[INFO] DB_PASSWORD no definida: se generó una contraseña aleatoria para esta ejecución."
else
    echo "[INFO] DB_PASSWORD tomada del secreto del servicio de CI."
fi
export DB_PASSWORD IMAGE_TAG

grep -v -e '^DB_PASSWORD=' -e '^IMAGE_TAG=' .env.example > .env
printf "DB_PASSWORD='%s'\nIMAGE_TAG=%s\n" "$DB_PASSWORD" "$IMAGE_TAG" >> .env
docker compose config --quiet
echo "[OK] docker-compose.yml válido. Etiqueta de imágenes: $IMAGE_TAG"

# ------------------------------------------------------------------------------
paso "2. Construcción de las imágenes app y db"
# ------------------------------------------------------------------------------
docker compose build --no-cache app db
docker image inspect "microservicios-app:$IMAGE_TAG" "microservicios-db:$IMAGE_TAG" > /dev/null
docker image ls --filter "reference=microservicios-app:$IMAGE_TAG" --filter "reference=microservicios-db:$IMAGE_TAG"
echo "[OK] Imágenes microservicios-app:$IMAGE_TAG y microservicios-db:$IMAGE_TAG construidas."

# ------------------------------------------------------------------------------
paso "3. Despliegue de los contenedores"
# ------------------------------------------------------------------------------
docker compose up -d
for i in $(seq 1 30); do
    STATUS=$(docker inspect --format='{{.State.Health.Status}}' db_service 2>/dev/null || echo "starting")
    echo "Intento $i/30: estado de db_service: $STATUS"
    [ "$STATUS" = "healthy" ] && break
    if [ "$i" -eq 30 ]; then echo "[ERROR] db_service no alcanzó el estado healthy."; exit 1; fi
    sleep 2
done
for i in $(seq 1 30); do
    if curl -s -f "$APP_URL/api/health" > /dev/null; then echo "[OK] API Flask respondiendo."; break; fi
    if [ "$i" -eq 30 ]; then echo "[ERROR] La API Flask no respondió a tiempo."; exit 1; fi
    sleep 2
done
docker compose ps

# ------------------------------------------------------------------------------
paso "4. Pruebas unitarias (pytest dentro del contenedor app)"
# ------------------------------------------------------------------------------
docker compose exec -T app pytest tests/test_app.py -v --tb=short

# ------------------------------------------------------------------------------
paso "5. Comunicación por nombre de servicio 'db'"
# ------------------------------------------------------------------------------
HEALTH=$(curl -s "$APP_URL/api/health")
echo "$HEALTH" | jq .
[ "$(echo "$HEALTH" | jq -r '.comunicacion_contenedor_destino.servicio_configurado')" = "db" ] \
    || { echo "[ERROR] El servicio configurado no es 'db'."; exit 1; }
[ "$(echo "$HEALTH" | jq -r '.verificacion_requisitos.usa_nombre_servicio')" = "true" ] \
    && [ "$(echo "$HEALTH" | jq -r '.verificacion_requisitos.no_usa_localhost')" = "true" ] \
    || { echo "[ERROR] Falló la verificación de requisitos de comunicación."; exit 1; }
echo "[OK] La aplicación se comunica con 'db' ($(echo "$HEALTH" | jq -r '.comunicacion_contenedor_destino.ip_resuelta_por_dns'))."

# ------------------------------------------------------------------------------
paso "6. Comunicación de ida y vuelta (POST y GET)"
# ------------------------------------------------------------------------------
POST_RESP=$(curl -s -X POST "$APP_URL/api/items" -H "Content-Type: application/json" \
    -d '{"titulo": "Registro CI en la nube", "descripcion": "Validación de ida y vuelta"}')
echo "$POST_RESP" | jq .
NEW_ID=$(echo "$POST_RESP" | jq -r '.registro_guardado.id // empty')
[ -n "$NEW_ID" ] || { echo "[ERROR] La escritura no devolvió un registro."; exit 1; }

GET_RESP=$(curl -s "$APP_URL/api/items")
echo "$GET_RESP" | jq .
TOTAL=$(echo "$GET_RESP" | jq -r '.total // 0')
[ "$TOTAL" -ge 1 ] || { echo "[ERROR] No se leyeron registros."; exit 1; }
echo "[OK] Registro #$NEW_ID escrito y $TOTAL registros leídos."

paso "PIPELINE COMPLETADO CON ÉXITO"
