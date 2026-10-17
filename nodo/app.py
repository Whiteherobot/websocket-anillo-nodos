"""Un nodo del anillo. El mismo código corre como A, B o C según la variable NODO.

Cada nodo recibe por WebSocket en /ws y mantiene una conexión WebSocket
abierta hacia el siguiente (SIGUIENTE), que reintenta si se corta:
A -> B -> C -> A.
"""

import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager

import websockets
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, StrictInt

from . import mensaje as m

NODO = os.environ.get("NODO", "A").upper()
SIGUIENTE = os.environ.get("SIGUIENTE", "ws://localhost:3000/ws")
ESPERA_CICLO = float(os.environ.get("ESPERA_CICLO", 10))

logging.basicConfig(level=logging.INFO, format=f"[Nodo {NODO}] %(message)s")
log = logging.getLogger("nodo")


class Enlace:
    """Conexión saliente hacia el siguiente nodo, con cola y reconexión."""

    def __init__(self, url):
        self.url = url
        self.cola = asyncio.Queue()
        self.conectado = False

    async def correr(self):
        while True:
            try:
                async with websockets.connect(self.url) as ws:
                    self.conectado = True
                    log.info("conectado a %s", self.url)
                    while True:
                        mensaje = await self.cola.get()
                        try:
                            await ws.send(json.dumps(mensaje))
                        except websockets.ConnectionClosed:
                            await self.cola.put(mensaje)  # se reenvía al reconectar
                            raise
            except (OSError, websockets.WebSocketException) as e:
                if self.conectado:
                    log.info("se perdió la conexión con %s (%s)", self.url, e)
                self.conectado = False
                await asyncio.sleep(1)

    async def enviar(self, mensaje):
        await self.cola.put(mensaje)


enlace = Enlace(SIGUIENTE)
pendientes = {}  # solo en A: _id -> future que espera la vuelta


@asynccontextmanager
async def ciclo_de_vida(app):
    tarea = asyncio.create_task(enlace.correr())
    yield
    tarea.cancel()


app = FastAPI(title=f"Nodo {NODO}", lifespan=ciclo_de_vida)


async def recibir(mensaje):
    """Lo que hace cada nodo con un mensaje que le llega del anterior."""
    if NODO == "B":
        await enlace.enviar(m.procesar_b(mensaje))
    elif NODO == "C":
        await enlace.enviar(m.procesar_c(mensaje))
    else:
        if not m.cierre_valido(mensaje):
            raise m.MensajeInvalido(f"el mensaje volvió con la traza {mensaje['audit_trail']}")
        print(f"CICLO COMPLETADO: {mensaje['power_level']}", flush=True)
        futuro = pendientes.pop(mensaje["_id"], None)
        if futuro and not futuro.done():
            futuro.set_result(mensaje)


@app.websocket("/ws")
async def entrada(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            texto = await ws.receive_text()
            try:
                datos = json.loads(texto)
                log.info("recibido %s", datos)
                await recibir(datos)
            except (json.JSONDecodeError, m.MensajeInvalido) as e:
                log.warning("mensaje descartado: %s", e)
    except WebSocketDisconnect:
        pass


@app.get("/health")
async def health():
    return {"nodo": NODO, "siguiente": SIGUIENTE, "conectado": enlace.conectado}


if NODO == "A":

    class Disparo(BaseModel):
        power_level: StrictInt

    @app.post("/disparo")
    async def disparo(datos: Disparo):
        """Crea el mensaje, lo manda a B y espera a que vuelva desde C."""
        if not enlace.conectado:
            raise HTTPException(503, "El nodo A todavía no se conecta con B.")
        mensaje = m.crear(datos.power_level)
        futuro = asyncio.get_running_loop().create_future()
        pendientes[mensaje["_id"]] = futuro
        log.info("disparo %s", mensaje)
        await enlace.enviar(mensaje)
        try:
            final = await asyncio.wait_for(futuro, ESPERA_CICLO)
        except asyncio.TimeoutError:
            pendientes.pop(mensaje["_id"], None)
            raise HTTPException(504, f"El mensaje no volvió en {ESPERA_CICLO:g} s.")
        return {"inicial": datos.power_level, "final": final["power_level"], "mensaje": final}

    @app.get("/")
    async def pagina():
        return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))
