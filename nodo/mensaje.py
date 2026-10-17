"""El mensaje que recorre el anillo y la transformación de cada nodo."""

import uuid

CAMPOS = {"_id", "power_level", "audit_trail"}


class MensajeInvalido(ValueError):
    pass


def crear(power_level):
    """Nodo A: arma el mensaje con un UUID nuevo y la traza vacía."""
    if not isinstance(power_level, int) or isinstance(power_level, bool):
        raise MensajeInvalido("power_level tiene que ser un entero")
    return {"_id": str(uuid.uuid4()), "power_level": power_level, "audit_trail": []}


def validar(mensaje):
    """El enunciado exige exactamente estos tres campos, sin extras."""
    if not isinstance(mensaje, dict) or set(mensaje) != CAMPOS:
        raise MensajeInvalido(f"campos esperados {sorted(CAMPOS)}, llegaron {sorted(mensaje) if isinstance(mensaje, dict) else mensaje!r}")
    if not isinstance(mensaje["power_level"], int) or isinstance(mensaje["power_level"], bool):
        raise MensajeInvalido("power_level tiene que ser un entero")
    if not isinstance(mensaje["audit_trail"], list) or not all(isinstance(x, str) for x in mensaje["audit_trail"]):
        raise MensajeInvalido("audit_trail tiene que ser una lista de textos")
    return mensaje


def procesar_b(mensaje):
    """Nodo B: si es par lo duplica, si es impar le suma 1."""
    validar(mensaje)
    nivel = mensaje["power_level"]
    nivel = nivel * 2 if nivel % 2 == 0 else nivel + 1
    return {**mensaje, "power_level": nivel, "audit_trail": [*mensaje["audit_trail"], "B_processed"]}


def procesar_c(mensaje):
    """Nodo C: le resta 5."""
    validar(mensaje)
    if mensaje["audit_trail"] != ["B_processed"]:
        raise MensajeInvalido("C solo recibe mensajes que ya pasaron por B")
    return {**mensaje, "power_level": mensaje["power_level"] - 5, "audit_trail": [*mensaje["audit_trail"], "C_verified"]}


def cierre_valido(mensaje):
    """Nodo A: el mensaje vuelve completo si pasó por B y por C, en ese orden."""
    validar(mensaje)
    return mensaje["audit_trail"] == ["B_processed", "C_verified"]
