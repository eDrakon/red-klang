#!/bin/sh
# Entrada de la imagen de red-klang.
#
# - Sin argumentos, o con opciones (empiezan por "-"): crea la instancia la
#   primera vez y arranca Red en Klang, añadiendo esas opciones.
# - Con un comando (p. ej. "sh" o "redbot-setup ..."): lo ejecuta tal cual.
#
# Variables:
#   RED_TOKEN      token del bot de Klang (Red lo lee solo; obligatorio la primera vez)
#   RED_PREFIX     prefijos separados por espacios, p. ej. "! ?"
#   RED_OWNER      ID de Klang del dueño, tal como lo copia "Copy ID"
#   RED_INSTANCE   nombre de la instancia (por defecto: klang)
#   RED_DATA_DIR   carpeta de datos de la instancia (por defecto: /data/instance)
set -eu

case "${1:-}" in
    "" | -*) ;;
    *) exec "$@" ;;
esac

INSTANCE="${RED_INSTANCE:-klang}"
DATA_DIR="${RED_DATA_DIR:-/data/instance}"
CONFIG_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/Red-DiscordBot/config.json"

instance_exists() {
    [ -f "$CONFIG_FILE" ] && python -c '
import json, sys
with open(sys.argv[1], encoding="utf-8") as fp:
    sys.exit(0 if sys.argv[2] in json.load(fp) else 1)
' "$CONFIG_FILE" "$INSTANCE"
}

if ! instance_exists; then
    echo "red-klang: creando la instancia \"$INSTANCE\" en $DATA_DIR"
    mkdir -p "$DATA_DIR"
    redbot-setup --no-prompt --instance-name "$INSTANCE" --data-path "$DATA_DIR" --backend json
fi

set -- "$INSTANCE" --no-prompt "$@"
if [ -n "${RED_PREFIX:-}" ]; then
    for prefix in $RED_PREFIX; do
        set -- "$@" --prefix "$prefix"
    done
fi
if [ -n "${RED_OWNER:-}" ]; then
    set -- "$@" --owner "$RED_OWNER"
fi

exec red-klang "$@"
