#!/usr/bin/env bash
# Con el compose levantado: dispara el anillo y revisa el valor final y el log de A.
#   scripts/probar.sh [http://localhost:8080]
set -uo pipefail
a="${1:-http://localhost:8080}"
fallas=0

for _ in $(seq 30); do curl -s "$a/health" | grep -q '"conectado":true' && break; sleep 1; done

for par in "50 95" "7 3" "0 -5"; do
  set -- $par
  final=$(curl -s -X POST "$a/disparo" -H 'Content-Type: application/json' -d "{\"power_level\": $1}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["final"])' 2>/dev/null)
  if [[ "$final" == "$2" ]]; then echo "ok     $1 vuelve como $2"; else echo "FALLA  $1 volvió como '$final' (esperado $2)"; fallas=$((fallas + 1)); fi
done

codigo=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$a/disparo" -H 'Content-Type: application/json' -d '{"power_level": "50"}')
[[ "$codigo" == 422 ]] && echo "ok     rechaza un power_level que no es entero" || { echo "FALLA  texto aceptado ($codigo)"; fallas=$((fallas + 1)); }

if docker compose logs nodo-a 2>/dev/null | grep -q "CICLO COMPLETADO: 95"; then echo "ok     A imprime CICLO COMPLETADO"; else echo "FALLA  no está el CICLO COMPLETADO en el log de A"; fallas=$((fallas + 1)); fi

echo "$fallas fallas"
exit $((fallas > 0))
