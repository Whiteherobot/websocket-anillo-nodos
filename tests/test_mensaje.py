import uuid

import pytest

from nodo.mensaje import MensajeInvalido, cierre_valido, crear, procesar_b, procesar_c, validar


@pytest.mark.parametrize("inicial,final", [(50, 95), (7, 3), (0, -5), (-3, -7), (1, -3)])
def test_vuelta_completa(inicial, final):
    m = procesar_c(procesar_b(crear(inicial)))
    assert m["power_level"] == final
    assert m["audit_trail"] == ["B_processed", "C_verified"]
    assert cierre_valido(m)


def test_a_crea_el_mensaje_con_exactamente_tres_campos():
    m = crear(10)
    assert set(m) == {"_id", "power_level", "audit_trail"}
    assert uuid.UUID(m["_id"]).version == 4
    assert m["audit_trail"] == []


def test_b_no_modifica_el_mensaje_que_recibe():
    m = crear(4)
    procesar_b(m)
    assert m["power_level"] == 4 and m["audit_trail"] == []


@pytest.mark.parametrize(
    "mensaje",
    [
        {"_id": "x", "power_level": 1, "audit_trail": [], "extra": 1},
        {"_id": "x", "power_level": "10", "audit_trail": []},
        {"_id": "x", "power_level": True, "audit_trail": []},
        {"_id": "x", "audit_trail": []},
        {"_id": "x", "power_level": 1, "audit_trail": [3]},
        "texto",
    ],
)
def test_rechaza_mensajes_fuera_del_formato(mensaje):
    with pytest.raises(MensajeInvalido):
        validar(mensaje)


def test_el_orden_del_anillo_se_respeta():
    with pytest.raises(MensajeInvalido):
        procesar_c(crear(10))  # C sin pasar por B
    with pytest.raises(MensajeInvalido):
        crear(2.5)
    assert not cierre_valido(procesar_b(crear(1)))
