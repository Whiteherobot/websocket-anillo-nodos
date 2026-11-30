# websocket-anillo-nodos

[![CI](https://github.com/Whiteherobot/websocket-anillo-nodos/actions/workflows/ci.yml/badge.svg)](https://github.com/Whiteherobot/websocket-anillo-nodos/actions/workflows/ci.yml)

Tres contenedores conectados en anillo por WebSocket (A → B → C → A) que
transforman un mensaje por turnos. Prueba de Sistemas Distribuidos (noviembre de
2025); el enunciado completo está al final.

```
           POST /disparo {"power_level": 50}
                     │
               ┌─────▼─────┐   ws://nodo-b:3000/ws   ┌───────────┐
  host:8080 ──>│  Nodo A   │────────────────────────>│  Nodo B   │  par: x2, impar: +1
               │ Initiator │                         │Transformer│  + "B_processed"
               └─────▲─────┘                         └─────┬─────┘
                     │ ws://nodo-a:8080/ws                 │ ws://nodo-c:3000/ws
                     │           ┌───────────┐             │
                     └───────────│  Nodo C   │<────────────┘
       "CICLO COMPLETADO: 95"    │  Auditor  │  -5, + "C_verified"
                                 └───────────┘
```

## Uso

```bash
docker compose up --build
curl -X POST http://localhost:8080/disparo -H 'Content-Type: application/json' -d '{"power_level": 50}'
```

```json
{"inicial": 50, "final": 95,
 "mensaje": {"_id": "e9b2d2fc-...", "power_level": 95, "audit_trail": ["B_processed", "C_verified"]}}
```

En los logs de A queda la línea que pedía el enunciado:

```
nodo-a-1  | [Nodo A] disparo {'_id': 'e9b2d2fc-...', 'power_level': 50, 'audit_trail': []}
nodo-a-1  | [Nodo A] recibido {'_id': 'e9b2d2fc-...', 'power_level': 95, 'audit_trail': ['B_processed', 'C_verified']}
nodo-a-1  | CICLO COMPLETADO: 95
```

También se puede disparar desde el navegador en http://localhost:8080. Si el
puerto 8080 está ocupado: `PUERTO_A=8380 docker compose up --build`.

## Cómo está hecho

- Un mismo programa (`nodo/app.py`, FastAPI) corre como A, B o C según la
  variable `NODO`, con una sola imagen (`Dockerfile`). Las reglas están aparte,
  en `nodo/mensaje.py`.
- Cada nodo recibe en `/ws` y mantiene una conexión WebSocket abierta hacia el
  siguiente (`SIGUIENTE`). Si se corta, se reintenta cada segundo y los mensajes
  esperan en cola, así que el orden de arranque no importa.
- Los nodos se llaman por el nombre del servicio del compose, nunca por
  `localhost`. Solo A publica un puerto en el host.
- El mensaje se valida en cada salto: exactamente `_id`, `power_level` (entero)
  y `audit_trail`; un mensaje con campos de más se descarta. A solo da el ciclo
  por terminado si la traza es `["B_processed", "C_verified"]`.
- `POST /disparo` espera la vuelta del mensaje (hasta 10 s) y la empareja por
  `_id`, así que varios disparos a la vez no se mezclan.

## Pruebas

```bash
pip install -r nodo/requirements.txt pytest
pytest                 # reglas de transformación y formato del mensaje
scripts/probar.sh      # con el compose levantado: 50 -> 95, 7 -> 3, 0 -> -5 y el log de A
```

## De dónde sale

El repo de la prueba (antes `PracticaPruebaDockerWecSokets`) tenía el
enunciado, pero el código era un servidor de eco por WebSocket que no
implementaba el anillo ni las reglas, y su `/health` devolvía todas las
variables de entorno del contenedor. En 2026 se implementó lo que pedía el
enunciado, con pruebas y una CI que levanta el anillo y lo recorre.

Licencia MIT.

## Enunciado

Una empresa de seguridad necesita un sistema de procesamiento de datos distribuido y aislado. Se requiere una arquitectura de anillo cerrado compuesta por 3 nodos (contenedores). Un mensaje de seguridad entra en el sistema, es transformado secuencialmente por cada nodo y regresa al origen para su validación final.

El sistema debe desplegarse con un solo comando docker-compose up.

1. La Arquitectura (Topología de Anillo)
Debe implementar tres servicios independientes (puedes usar el lenguaje que prefieras: Node, Python, Go, etc., incluso mezclarlos).

Nodo A (The Initiator):

Inicia el proceso.

Expone el puerto 8080 al host (tu navegador/cliente externo) para recibir un "disparo" inicial.

Se conecta vía WebSocket al Nodo B.

Nodo B (The Transformer):

No expone puertos al host.

Recibe datos del Nodo A.

Se conecta vía WebSocket al Nodo C.

Nodo C (The Auditor):

No expone puertos al host.

Recibe datos del Nodo B.

Se conecta vía WebSocket de vuelta al Nodo A (cerrando el anillo).

2. Reglas de Negocio (La Lógica Anti-IA)
Para evitar soluciones genéricas, se deben cumplir estrictamente las siguientes reglas de transformación de datos. El incumplimiento de cualquier variable anula el punto.

El Objeto Mensaje (JSON):

El mensaje que viaja por el anillo debe tener estrictamente esta estructura JSON. No se permite agregar campos extra:


JSON

{
  "_id": "UUID-generado-en-A",
  "power_level": 10,
  "audit_trail": []
}

El Flujo:

Disparo: Usted envía una petición (HTTP o WS) al Nodo A con un valor numérico inicial (ej: 50).

Paso 1 (Nodo A -> Nodo B): El Nodo A crea el JSON, asigna el power_level recibido y lo envía al Nodo B.

Paso 2 (Nodo B):

Recibe el JSON.

Lógica: Debe comprobar si el power_level es par o impar.

Si es PAR: Multiplica por 2.

Si es IMPAR: Suma 1.

Agrega el string "B_processed" al array audit_trail.

Envía el JSON modificado al Nodo C.

Paso 3 (Nodo C):

Recibe el JSON.

Lógica: Resta 5 al power_level.

Agrega el string "C_verified" al array audit_trail.

Envía el JSON de vuelta al Nodo A.

Cierre (Nodo A):

Recibe el mensaje del Nodo C.

Imprime en la consola de Docker (STDOUT): "CICLO COMPLETADO: [Valor Final]".

3. Requisitos Técnicos de Docker (Docker-Compose)
Los contenedores NO deben usar "localhost" para comunicarse entre sí. Deben usar los alias de servicio definidos en el compose (ej: ws://nodo-b:3000).

Debe haber al menos un Dockerfile personalizado. (No puede usar solo imágenes pre-construidas como node:alpine ejecutando comandos en línea; debe copiar el código fuente y construir la imagen).

Entregables
Repositorio de git con el código fuente de los 3 nodos.

Archivo Dockerfile (al menos uno).

Archivo docker-compose.yaml.

Captura de pantalla de los logs de la terminal donde se vea al Nodo A imprimiendo el mensaje final "CICLO COMPLETADO".

Documento PDF como informe de funcionamiento con una descripción de lo realizado y justificación de la arquitectura seguida.   Incluir detalle de lo alcanzado y/o errores obtenidos

## Licencia

MIT. Ver [LICENSE](LICENSE).
