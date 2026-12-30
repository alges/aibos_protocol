#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate and check APS v1.0 test vectors. Requires cryptography.

Run verify.py to reproduce bytes and check both editions, semantics and
scenarios. Add --validator "cddl {schema} validate {cbor}" for CDDL.
Each validator command must return zero only for valid input. Cases with
error_semantico must pass CDDL and fail the indicated semantic check.

Validation is split into parts to bound backtracking. One subprocess runs
at a time under memory and time limits. tps_cddl ignores .regexp and will
therefore accept n05 and n08. See README.es.md for the Spanish CLI.
"""
import argparse, hashlib, json, math, os, re, shlex, signal, struct, subprocess, sys, tempfile, time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

AQUI = Path(__file__).resolve().parent


class Tag:
    def __init__(self, n, v): self.n, self.v = n, v


def cabeza(mayor, n):
    if n < 24: return bytes([mayor << 5 | n])
    for ai, f, tope in ((24, ">B", 2**8), (25, ">H", 2**16), (26, ">I", 2**32), (27, ">Q", 2**64)):
        if n < tope: return bytes([mayor << 5 | ai]) + struct.pack(f, n)
    raise ValueError("entero fuera de rango")


def cod(x):
    """CBOR determinista, RFC 8949 seccion 4.2.1."""
    if x is None: return b"\xf6"
    if x is True: return b"\xf5"
    if x is False: return b"\xf4"
    if isinstance(x, int): return cabeza(0, x) if x >= 0 else cabeza(1, -1 - x)
    if isinstance(x, float):
        if not math.isfinite(x) or (x == 0 and math.copysign(1, x) < 0):
            raise ValueError("APS no admite NaN, infinitos ni cero negativo")
        for pre, f in ((b"\xf9", ">e"), (b"\xfa", ">f"), (b"\xfb", ">d")):
            try:
                b = struct.pack(f, x)
            except OverflowError:
                continue
            if struct.unpack(f, b)[0] == x: return pre + b
    if isinstance(x, bytes): return cabeza(2, len(x)) + x
    if isinstance(x, str): b = x.encode(); return cabeza(3, len(b)) + b
    if isinstance(x, (list, tuple)): return cabeza(4, len(x)) + b"".join(map(cod, x))
    if isinstance(x, dict):
        pares = sorted((cod(k), cod(v)) for k, v in x.items())
        return cabeza(5, len(pares)) + b"".join(k + v for k, v in pares)
    if isinstance(x, Tag): return cabeza(6, x.n) + cod(x.v)
    raise TypeError(type(x))


def firmar(clave, contenido):
    pub = clave.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    prot = cod({1: -19, 4: hashlib.sha256(pub).digest()})
    return Tag(18, [prot, {}, contenido, clave.sign(cod(["Signature1", prot, b"", contenido]))])


def descriptor(campos, cadencia=None, alias=None, catalogo="1.0"):
    d = {3: campos, 5: catalogo}
    ident = hashlib.sha256(cod(d)).digest()
    d[0] = ident
    if alias is not None: d[1] = alias
    if cadencia is not None: d[4] = cadencia
    return ident, [1, d]


# ---- Datos comunes de los ejemplos (ficticios) ----
T0 = 1_798_632_000_000_000            # 2026-12-30T12:00:00Z
NODO = bytes(range(16)); PACK = bytes(range(16, 32)); APP = bytes(range(32, 48))
ENT = {0: 1, 1: PACK}
CDC = {n: i + 1 for i, n in enumerate(
    "Measurement MeasurementVector Counter State Alarm Limit Estimate Forecast Opaque Text".split())}
CAT = json.loads((AQUI / "catalog-v1.0.json").read_text())
SENAL = {s["id"]: s for s in CAT["signals"]}
P = "aibos.pack."


def sobre(cuerpo, seq, proc=None, dominio=1, **k):
    e = {0: 1, 1: ENT, 3: NODO, 5: T0, 7: {0: 5, 1: 50_000}, 8: seq,
         10: proc or [1, {0: {0: 4, 1: PACK}, 1: "jbd/1"}], 11: dominio, 12: cuerpo}
    e.update({int(c[1:]): v for c, v in k.items()})
    return e


def campo(ident, unidad=None, **k):
    s = SENAL[ident]
    f = {0: ident, 1: CDC[s["cdc"]], 2: unidad or s["unit"]}
    if "enum" in s: f[8] = s["enum"]
    f.update({int(c[1:]): v for c, v in k.items()})
    return f


CUERPOS = ("announce descriptor telemetry event command set-control configure result "
           "query bulk describe sync opaque-msg telemetry-self").split()


def partes(x, interior=None):
    """Descompone un mensaje en pares (esquema, valor) que se validan por separado."""
    if isinstance(x, Tag): return [("firmado", x)] + partes(interior)
    if x.get(0) == "APS": return [("archivo", x)]     # sus mensajes son otros vectores
    cuerpo = x[12]
    r = [("sobre", x), (CUERPOS[cuerpo[0]], cuerpo)]
    if cuerpo[0] not in (0, 13): return r
    if cuerpo[0] == 0: r += [("entrada", e) for e in cuerpo[1].get(8, [])]
    valores = cuerpo[1].get(3, {}) if cuerpo[0] == 0 else cuerpo[1][0]
    regla = "optional-value" if cuerpo[0] == 13 else "typed-value"
    for senal, valor in valores.items(): r += [("senal", senal), (regla, valor)]
    return r


def esquemas(texto):
    """Esquema de cada parte: una regla raíz, sin repetir lo que valida otra parte."""
    def con(raiz, *cambios):
        t = texto
        for a, b in cambios:
            assert t.count(a) >= 1, a
            t = t.replace(a, b)
        return f"raiz = {raiz}\n{t}"
    return {
        # Mantener el discriminante para comprobar la presencia de correlation.
        "sobre": con("envelope", ("12 => correlated-body", "12 => [4..9, any]"),
                     ("12 => other-body", "12 => [0..3 / 10..13, any]")),
        **{c: con(c) for c in CUERPOS},
        # Los mensajes de Bulk se validan también como vectores individuales.
        "bulk": con("bulk", ("bstr .cbor aps-message", "bstr")),
        "announce": con("announce", ("? 3 => {+ signal-id => typed-value},   ", "? 3 => {+ tstr => any},"),
                        ("? 8 => [+ catalog-entry],", "? 8 => [+ any],")),
        "entrada": con("catalog-entry"),
        "telemetry-self": con("telemetry-self", ("0 => {+ signal-id => optional-value},", "0 => {+ tstr => any},")),
        "senal": con("signal-id"), "typed-value": con("typed-value"),
        "optional-value": con("optional-value"),
        "firmado": con("signed-envelope", ("bstr .cbor envelope", "bstr")),
        "archivo": con("aps-file", ("bstr .cbor aps-message", "bstr")),
    }


def error_semantico(e, catalogo, descriptores):
    """Reglas de los vectores que necesitan el catálogo o un Descriptor previo."""
    if e.get(0) == "APS": return None
    tipo, d = e[12]
    if tipo == 1:
        for f in d[3]:
            if f[0] in catalogo and f[1] != CDC[catalogo[f[0]]["cdc"]]:
                return "clase-descriptor"
        if d[0] != descriptor(d[3], catalogo=d[5])[0]: return "identificador"
    elif tipo == 2:
        campos = descriptores.get(d[0])
        if campos is None: return "descriptor-no-resuelto"
        if len(campos) != len(d[1]): return "cardinalidad"
        for f, valor in zip(campos, d[1]):
            if valor is not None and not valor_posicional(f[1], valor):
                return "clase-posicional"
    elif tipo == 3 and d[3] == 9:
        if 5 in d and d[5] == d.get(6): return "sin-cambio"
    else:
        # Mapas de valores tipados en Announce, Command, Configure, Result y TelemetrySelf.
        claves = {0: 3, 4: 1, 6: 0, 7: 3, 13: 0}
        if tipo == 3:
            pares = [(d[0], d[k]) for k in (1, 2) if k in d]
        elif tipo in claves:
            pares = d.get(claves[tipo], {}).items()
        else:
            return None
        for senal, valor in pares:
            if valor is not None and senal in catalogo and valor[0] != CDC[catalogo[senal]["cdc"]]:
                return "clase-catalogo"


def valor_posicional(clase, valor):
    """Distingue las formas que la unión cdc-value admite en cualquier posición."""
    tipos = (float, list, int, int, bool, float, float, list, bytes, str)
    if type(valor[0]) is not tipos[clase - 1]: return False
    if clase == CDC["State"] and not 0 <= valor[0] <= 255: return False
    if clase == CDC["Counter"] and valor[0] < 0: return False
    campos = {
        1: (), 2: (3, 4), 3: (3,), 4: (), 5: (3, 4, 5, 6, 7),
        6: (3,), 7: (3, 4, 5), 8: (3, 4, 5, 6, 7), 9: (3,), 10: (),
    }
    if any(k < 64 and k not in (0, 1, 2) + campos[clase] for k in valor): return False
    if clase in (5, 6, 7, 8, 9) and 3 not in valor: return False
    if clase == 2:
        return all(k not in valor or isinstance(valor[k], list) for k in (3, 4))
    if clase == 6: return type(valor[3]) is int
    if clase == 7: return isinstance(valor[3], dict)
    if clase == 8: return 4 in valor and 5 in valor
    return True


def comprobar_relaciones(mensajes, descriptores):
    """Comprueba las referencias entre ejemplos, incluidas las que no expresa CDDL."""
    for solicitud, respuesta in (("10-query", "22-bulk"), ("11-set-control", "21-result")):
        a, b = mensajes[solicitud], mensajes[respuesta]
        if a[1] != b[1] or a[9] != b[9]:
            raise ValueError(f"{respuesta} no corresponde a {solicitud}")

    cambio = mensajes["19-schema-changed"][12][1]
    antes = mensajes["03-telemetry"][12][1]
    despues = mensajes["20-telemetry"][12][1]
    if (cambio[5], cambio[6]) != (antes[0], despues[0]):
        raise ValueError("el cambio de esquema no enlaza las dos lecturas")

    def por_senal(lectura):
        return {campo[0]: valor for campo, valor in zip(descriptores[lectura[0]], lectura[1])}

    if por_senal(antes) != por_senal(despues):
        raise ValueError("el cambio de orden alteró la lectura")


DESCRIPTIONS = {
    "01-announce": "L0 battery announcement. The operator declared the chemistry. The parallel cell count is unknown.",
    "02-descriptor": "Telemetry stream schema.",
    "03-telemetry": "Discharge reading with negative current. Cell three provided no reading.",
    "04-telemetry-null": "Current was unobserved (null). SoC repeats a reading from 12 seconds ago (stale).",
    "05-telemetry-self": "Self-describing charging reading. The device has no cell temperature sensors.",
    "06-event": "Undervoltage protection activated.",
    "07-estimate": "Estimated SoC with equally weighted samples and assumed SoH.",
    "08-forecast": "SoC forecast with three 15-minute steps and two trajectories per step.",
    "09-sim": "The same reading produced by a simulator.",
    "10-query": "Request messages 3 through 5.",
    "11-set-control": "Signed setpoint limiting charging to 20 A for ten minutes before returning to 0 A.",
    "12-file": "Self-contained file with two messages and their descriptor.",
    "13-system": "Node-computed values for two batteries connected in parallel.",
    "14-announce-attributes": "Text attributes and definitions of two private signals.",
    "15-alert": "Model alert with probability 0.93.",
    "16-threshold": "An operator changes the alert threshold from 0.15 to 0.2.",
    "17-telemetry-self-null": "Unobserved current is represented by null.",
    "18-descriptor": "The stream now reports current before voltage.",
    "19-schema-changed": "Descriptor 18 replaces 02. Both full identifiers are present.",
    "20-telemetry": "Same quantities as in vector 03, in the order of descriptor 18.",
    "21-result": "Final result of order 11 with its correlation identifier.",
    "22-bulk": "Final response to query 10 with three readings and their descriptor.",
    "23-command": "Idempotent simulated command with expiration and correlation.",
    "24-configure": "The simulated write request expires. The applied parameter persists.",
    "n01-sin-procedencia": "Missing provenance.",
    "n02-entero": "Voltage encoded as an integer.",
    "n03-modelo": "Estimate without a model.",
    "n04-reversion": "Setpoint without a fallback value.",
    "n05-senal": "Signal identifier containing uppercase letters.",
    "n06-clase": "The declared class does not match the value.",
    "n07-calidad": "Unassigned quality bit.",
    "n08-ruta": "Unknown path segment type.",
    "n09-texto": "Number in a text signal.",
    "n10-announce-null": "An Announce attribute cannot be null.",
    "n11-query": "Query without correlation.",
    "n12-bulk": "Bulk without correlation.",
    "n13-command": "Command without correlation.",
    "n14-set-control": "SetControl without correlation.",
    "n15-configure": "Configure without correlation.",
    "n16-result": "Result without correlation.",
    "n17-expiracion": "Configure without request expiration.",
    "n18-schema-incompleto": "Missing previous descriptor identifier.",
    "n19-schema-alias": "An alias cannot replace a full identifier.",
    "n20-schema-senal": "A schema change uses the wrong signal-event format.",
    "n21-sin-cambio": "The two descriptor identifiers are identical.",
    "n22-catalogo": "A valid State value is supplied for current, which requires Measurement.",
    "n23-posicion": "The first field of descriptor 02 requires a measurement but receives an integer.",
    "n24-cardinalidad": "The final position of descriptor 02 is missing.",
    "n25-descriptor": "The descriptor assigns class State to current."
}


def construir():
    ok, mal = [], []
    mensajes = {}
    catalogo, descriptores = dict(SENAL), {}

    def agregar(lista, nombre, desc, x, interior=None, error=None):
        e = interior if interior is not None else x
        obtenido = error_semantico(e, catalogo, descriptores)
        if obtenido != error:
            raise ValueError(f"{nombre}: se esperaba {error}, se obtuvo {obtenido}")
        vector = {"nombre": nombre, "description": DESCRIPTIONS[nombre], "descripcion": desc, "cbor": cod(x).hex()}
        if error: vector["error_semantico"] = error
        lista.append((vector, partes(x, interior)))

    def v(nombre, desc, x, interior=None):
        agregar(ok, nombre, desc, x, interior)
        if isinstance(x, dict) and x.get(0) == "APS": return
        e = interior if interior is not None else x
        mensajes[nombre] = e
        tipo, d = e[12]
        if tipo == 0:
            catalogo.update((s["id"], s) for s in d.get(8, []))
        if tipo == 1:
            descriptores[d[0]] = d[3]
            if 1 in d: descriptores[d[1]] = d[3]

    def m(nombre, desc, x, error=None):
        agregar(mal, nombre, desc, x, error=error)
    modelo = {0: "battery.n2", 1: "1.0.0", 2: bytes.fromhex("1f773924bbc6")}

    campos = [campo(P + "voltage.terminal", "V"), campo(P + "current", "A"),
              campo(P + "temperature.max", "K", _4=0.1, _5=-273.15),
              campo(P + "soc.reported", "%", _4=0.01),
              campo(P + "charge_enabled"), campo(P + "discharge_enabled"), campo(P + "protection_state"),
              campo("aibos.cell.voltage", "mV", _4=0.001, _6=4, _7=2)]
    ident, desc = descriptor(campos, cadencia=1_000_000, alias=1)
    est = {P + "capacity.nominal": [1, {0: 100.0}], P + "voltage.nominal": [1, {0: 12.8}],
           P + "chemistry": [4, {0: 1, 1: 1 << 2}],
           P + "topology.series_count": [3, {0: 4}]}
    v("01-announce", "Presentación de una batería L0. La química la declaró el operador; falta el número de celdas en paralelo.",
      sobre([0, {0: [0], 1: ["1.0"], 2: "1.0", 3: est, 4: [ident], 5: [P + "topology.parallel_count"], 6: "America/Santiago"}], 1))
    v("02-descriptor", "Esquema del flujo de telemetría.", sobre(desc, 2))
    lectura = [{0: 13.2}, {0: -5.5}, {0: 19.65}, {0: 0.52}, {0: 1}, {0: 1}, {0: 0}, {0: [3.301, 3.299, None, 3.3]}]
    v("03-telemetry", "Lectura en descarga (corriente negativa). La tercera celda no entregó valor.",
      sobre([2, {0: ident, 1: lectura}], 3))
    v("04-telemetry-null", "La corriente no se observó (null) y el SoC es una repetición de hace 12 s (stale).",
      sobre([2, {0: ident, 1: [{0: 13.2}, None, {0: 19.65}, {0: 0.52, 1: 1 << 3, 2: -12_000_000}, {0: 1}, {0: 1}, {0: 0}, {0: [3.301, 3.299, 3.302, 3.3]}]}], 4))
    v("05-telemetry-self", "Lectura autodescriptiva en carga. El equipo no tiene sensores de temperatura en las celdas.",
      sobre([13, {0: {P + "voltage.terminal": [1, {0: 13.2}], P + "current": [1, {0: 5.5}],
                      "aibos.cell.temperature": [2, {0: []}]}}], 5))
    v("06-event", "Activación de la protección por subtensión.",
      sobre([3, {0: P + "protection_state", 1: [4, {0: 3}], 2: [4, {0: 0}], 3: 1}], 6))
    muestras = [0.505, 0.515, 0.52, 0.525, 0.535]
    entrada = {0: NODO, 1: ENT, 2: 0, 3: 3}
    v("07-estimate", "SoC estimado con muestras de igual peso y SoH supuesto, no estimado.",
      sobre([13, {0: {"aibos.estimate.soc": [7, {0: 0.52, 3: modelo, 4: {3: muestras}}],
                      "aibos.estimate.soh": [7, {0: 1.0, 3: modelo, 5: 2}]}}], 7,
            [2, {0: modelo, 2: [entrada], 3: ["SoH fijado en su valor inicial"], 4: 42}]))
    v("08-forecast", "Pronóstico de SoC en tres pasos de 15 minutos con dos trayectorias por paso.",
      sobre([13, {0: {"aibos.forecast.soc": [8, {0: [0.5, 0.475, 0.45], 3: modelo, 4: T0, 5: {0: 900_000_000},
                      7: {0: True, 1: [[0.495, 0.505], [0.465, 0.485], [0.435, 0.465]]}}]}}], 8,
            [2, {0: modelo, 2: [{0: NODO, 1: ENT, 2: 0, 3: 7}]}]))
    v("09-sim", "La misma lectura producida por un simulador.",
      sobre([2, {0: ident, 1: lectura}], 9, [3, {0: "descarga-constante", 1: 7}], 2))
    emisor = [1, {0: {0: 10, 1: APP}}]                                # quien emite la orden
    v("10-query", "Solicitud de los mensajes 3 a 5.", sobre([8, {0: {0: NODO, 1: 0, 2: 3, 3: 5}}], 1, emisor, _3=APP, _9=bytes(16)))

    raiz = Ed25519PrivateKey.from_private_bytes(bytes([1]) * 32)      # claves de prueba, no usar
    suj = Ed25519PrivateKey.from_private_bytes(bytes([2]) * 32)
    pub = suj.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    cons = P + "setpoint.charge_current.max"
    cap = {0: "propietario", 1: pub, 2: [{0: "/site/casa/**", 1: [1, 2], 2: [cons], 3: {cons: [0.0, 50.0]}}],
           3: T0, 4: T0 + 86_400_000_000}
    fin = T0 + 600_000_000
    ctrl = sobre([5, {0: bytes([7]) * 16, 1: [{0: cons, 1: 20.0, 3: fin, 4: 0.0}], 2: fin}], 2, emisor,
                 _2="/site/casa/pack/0", _3=APP, _9=bytes([9]) * 16, _15=cod(firmar(raiz, cod(cap))))
    v("11-set-control", "Consigna firmada: limitar la carga a 20 A durante diez minutos y volver a 0 A.",
      firmar(suj, cod(ctrl)), ctrl)
    registros = [{0: bytes.fromhex(vec["cbor"]), 1: T0 + 20_000, 2: NODO}
                 for vec, _ in ok if vec["nombre"][:2] in ("03", "07")]
    bat = lambda n: {0: 1, 1: bytes([n]) * 16}
    # dos baterías en paralelo: 13.2 V, -5.5 A, SoC 0.52 y 13.2 V, -4.5 A, SoC 0.48; 100 Ah y 12.8 V nominales
    V, I, Q, E = [13.2, 13.2], [-5.5, -4.5], [0.52, 0.48], [1280.0, 1280.0]
    r = lambda x: round(x, 6)
    Y = "aibos.system."
    agregado = {Y + "voltage.terminal": [1, {0: r(sum(V) / 2)}],
                Y + "current": [1, {0: r(sum(I))}], Y + "power": [1, {0: r(sum(v * i for v, i in zip(V, I)))}],
                Y + "energy.nominal": [1, {0: r(sum(E))}],
                Y + "soc.reported": [1, {0: r(sum(q * e for q, e in zip(Q, E)) / sum(E))}],
                Y + "soc.reported.min": [1, {0: min(Q)}],
                Y + "batteries.total": [1, {0: 2.0}], Y + "batteries.reporting": [1, {0: 2.0}]}
    v("12-file", "Archivo autocontenido con dos mensajes y su Descriptor.",
      {0: "APS", 1: "1.0", 2: "1.0", 3: [[1, {k: x for k, x in desc[1].items() if k != 1}]], 4: [], 5: registros})

    v("13-system", "Valores de un sistema de dos baterías en paralelo, calculados por el nodo.",
      sobre([13, {0: agregado}], 1, [5, {1: [bat(0xA1), bat(0xA2)]}], _1={0: 9, 1: bytes([0xB0]) * 16}))

    def privada(ident, cdc, unidad, desc):
        return {"id": ident, "cdc": cdc, "unit": unidad, "scope": "pack", "status": "provisional",
                "since": "1.0", "description": desc}
    alerta, umbral = "vendor.ejemplo.alert.soc_critico", "vendor.ejemplo.threshold.soc_critico"
    v("14-announce-attributes", "Atributos de texto y definición de dos señales privadas.",
      sobre([0, {0: [0], 1: ["1.0"], 2: "1.0",
                 3: {P + "manufacture.date": [10, {0: "2025-03-14"}], P + "bms.firmware_version": [10, {0: "4.2"}]},
                 8: [privada(alerta, "Alarm", "1", "Estado de carga crítico"),
                     privada(umbral, "Limit", "1", "Umbral de la alerta de estado de carga crítico")]}], 10))
    v("15-alert", "Alerta de un modelo, con probabilidad 0.93.",
      sobre([3, {0: alerta, 1: [5, {0: True, 3: 5, 6: 0.93, 7: "Estado de carga crítico"}], 3: 2}], 11,
            [2, {0: modelo, 2: [{0: NODO, 1: ENT, 2: 0, 3: 7}]}]))
    v("16-threshold", "Un operador cambia el umbral de la alerta de 0.15 a 0.2.",
      sobre([3, {0: umbral, 1: [6, {0: 0.2, 3: 2}], 2: [6, {0: 0.15, 3: 2}], 3: 8, 4: "operador"}], 12,
            [1, {0: {0: 10, 1: NODO}}]))

    v("17-telemetry-self-null", "La corriente no observada se representa con null.",
      sobre([13, {0: {P + "current": None}}], 13))
    nuevo, desc2 = descriptor([campos[1], campos[0], *campos[2:]], cadencia=1_000_000, alias=2)
    v("18-descriptor", "El flujo pasa a informar la corriente antes de la tensión.", sobre(desc2, 14))
    cambio = {3: 9, 5: ident, 6: nuevo}
    v("19-schema-changed", "El descriptor 18 sustituye al 02. Se usan los dos identificadores completos.",
      sobre([3, cambio], 15))
    v("20-telemetry", "Las mismas magnitudes del vector 03, en el orden del descriptor 18.",
      sobre([2, {0: nuevo, 1: [lectura[1], lectura[0], *lectura[2:]]}], 16))
    v("21-result", "Resultado final de la orden 11, con su misma correlación.",
      sobre([7, {0: 3}], 17, _9=ctrl[9]))
    v("22-bulk", "Respuesta final a la consulta 10 con las tres lecturas y su descriptor.",
      sobre([9, {0: [bytes.fromhex(vec["cbor"]) for vec, _ in ok if vec["nombre"][:2] in ("03", "04", "05")],
                 1: False, 2: [desc]}], 18, _9=bytes(16)))
    comando = [4, {0: "aibos.action.telemetry.refresh", 2: fin, 3: True}]
    config = [6, {0: {umbral: [6, {0: 0.2, 3: 2}]}, 1: fin}]
    def sim(cuerpo, seq, **k):
        return sobre(cuerpo, seq, emisor, dominio=2, _3=APP, **k)
    v("23-command", "Orden idempotente en simulación, con expiración y correlación.",
      sim(comando, 3, _9=bytes([10]) * 16))
    v("24-configure", "La solicitud de escritura en simulación expira. El parámetro aplicado persiste.",
      sim(config, 4, _9=bytes([11]) * 16))

    s = sobre([2, {0: ident, 1: lectura}], 3)
    m("n01-sin-procedencia", "Falta la procedencia.", {k: x for k, x in s.items() if k != 10})
    m("n02-entero", "Tensión codificada como entero.", sobre([13, {0: {P + "voltage.terminal": [1, {0: 13}]}}], 5))
    m("n03-modelo", "Estimación sin modelo.", sobre([13, {0: {"aibos.estimate.soc": [7, {0: 0.5}]}}], 5))
    m("n04-reversion", "Consigna sin valor de reversión.",
      sim([5, {0: bytes(16), 1: [{0: cons, 1: 20.0, 3: fin}], 2: fin}], 2, _9=ctrl[9]))
    m("n05-senal", "Identificador de señal con mayúsculas.", sobre([13, {0: {"aibos.Pack.current": [1, {0: 1.0}]}}], 5))
    m("n06-clase", "La clase declarada no corresponde al valor.", sobre([13, {0: {P + "charge_enabled": [4, {0: 1.5}]}}], 5))
    m("n07-calidad", "Bit de calidad no asignado.", sobre([13, {0: {P + "current": [1, {0: 1.0, 1: 1 << 9}]}}], 5))
    m("n08-ruta", "Tipo de segmento inexistente.", {**s, 2: "/casa/1"})
    m("n09-texto", "Número en una señal de texto.", sobre([13, {0: {P + "bms.firmware_version": [10, {0: 4.2}]}}], 5))
    m("n10-announce-null", "Un atributo de Announce no admite null.",
      sobre([0, {0: [], 1: ["1.0"], 2: "1.0", 3: {P + "chemistry": None}}], 1))
    m("n11-query", "Query sin correlación.", sobre([8, {}], 1, emisor, _3=APP))
    m("n12-bulk", "Bulk sin correlación.", sobre([9, {0: [], 1: False, 2: []}], 18))
    m("n13-command", "Command sin correlación.", sim(comando, 3))
    m("n14-set-control", "SetControl sin correlación.", sim(ctrl[12], 2))
    m("n15-configure", "Configure sin correlación.", sim(config, 4))
    m("n16-result", "Result sin correlación.", sobre([7, {0: 3}], 17))
    m("n17-expiracion", "Configure sin expiración de la solicitud.",
      sim([6, {0: config[1][0]}], 4, _9=bytes([11]) * 16))
    m("n18-schema-incompleto", "Falta el identificador del descriptor anterior.",
      sobre([3, {3: 9, 6: nuevo}], 15))
    m("n19-schema-alias", "El alias no sustituye al identificador completo.",
      sobre([3, {**cambio, 6: 2}], 15))
    m("n20-schema-senal", "Un cambio de esquema no es un cambio de señal.",
      sobre([3, {3: 9, 0: P + "current", 1: [1, {0: 1.0}]}], 15))
    m("n21-sin-cambio", "Ambos identificadores de descriptor son iguales.",
      sobre([3, {**cambio, 6: ident}], 15), "sin-cambio")
    m("n22-catalogo", "El estado es válido como State, pero la corriente exige Measurement.",
      sobre([13, {0: {P + "current": [4, {0: 1}]}}], 5), "clase-catalogo")
    m("n23-posicion", "El primer campo del descriptor 02 exige una medida y recibe un entero.",
      sobre([2, {0: ident, 1: [{0: 1}, *lectura[1:]]}], 3), "clase-posicional")
    m("n24-cardinalidad", "Falta la última posición del descriptor 02.",
      sobre([2, {0: ident, 1: lectura[:-1]}], 3), "cardinalidad")
    m("n25-descriptor", "El descriptor asigna la clase State a la corriente.",
      sobre(descriptor([{**campos[1], 1: CDC["State"]}])[1], 2), "clase-descriptor")
    comprobar_relaciones(mensajes, descriptores)
    return ok, mal, escenarios(ctrl, suj)


def escenarios(ctrl, suj):
    """Casos con estado previo. Las entradas numéricas son ficticias."""
    respaldos = []
    for limite, anterior, respaldo, esperado in [
        ("charge_voltage.max", 14.0, 15.0, 14.0),
        ("discharge_voltage.min", 11.0, 10.0, 11.0),
        ("discharge_voltage.min", 11.0, 12.0, 12.0),
        ("charge_current.max", 30.0, 20.0, 20.0),
        ("discharge_current.max", 15.0, None, 0.0),
        ("charge_voltage.max", 14.0, None, None),
    ]:
        senal = P + "limit." + limite
        if respaldo is None:
            efectivo = 0.0 if SENAL[senal]["unit"] == "A" else None
        else:
            op = {"min": min, "max": max}[SENAL[senal]["restrictive"]]
            efectivo = op(anterior, respaldo)
        if efectivo != esperado: raise ValueError(f"respaldo incorrecto: {senal}")
        respaldos.append(dict(senal=senal, anterior=anterior, respaldo=respaldo, efectivo=esperado))

    # Misma clave, entidad y época. La orden 11 ya produjo el resultado 21.
    reintentos = []
    original = cod(firmar(suj, cod(ctrl)))
    for candidato, esperado in [
        (ctrl, "devolver-21"),
        ({**ctrl, 9: bytes([12]) * 16}, "rechazar-secuencia"),
        ({**ctrl, 8: ctrl[8] + 1}, "rechazar-correlacion"),
    ]:
        datos = cod(firmar(suj, cod(candidato)))
        if datos == original: accion = "devolver-21"
        elif candidato[9] == ctrl[9]: accion = "rechazar-correlacion"
        elif (candidato.get(14, 0), candidato[8]) <= (ctrl.get(14, 0), ctrl[8]):
            accion = "rechazar-secuencia"
        else: accion = "nueva"
        if accion != esperado: raise ValueError(f"reintento incorrecto: {accion}")
        reintentos.append(dict(previa="11-set-control", cbor=datos.hex(), accion=esperado, ejecuciones_adicionales=0))
    return {"respaldo": respaldos, "reintentos": reintentos}


EDITIONS = {
    "en": ("Annex", "valid", "invalid", "description"),
    "es": ("Anexo", "válido", "inválido", "descripcion"),
}


def comprobar_anexo_c(doc):
    sections = {}
    for lang, (annex, valid, invalid, description) in EDITIONS.items():
        text = (AQUI / lang / "APS_v1.0.md").read_text(encoding="utf-8")
        sections[lang] = re.findall(r"^#{2,4} (?:(?:Annex|Anexo) )?([A-F0-9]+(?:[.][0-9]+)*)[. ]", text, re.M)
        examples = text.split(f"## {annex} C.", 1)[1].split(f"## {annex} D.", 1)[0]
        expected = [f"| `{v['nombre']}` | {status} | {v[description]} |"
                    for group, status in (("validos", valid), ("invalidos", invalid))
                    for v in doc[group]]
        if expected != [line for line in examples.splitlines() if line.startswith("| `")]:
            raise ValueError(f"{lang}: Annex C differs from the test vectors")
    if sections["en"] != sections["es"]:
        raise ValueError("Section numbering differs between editions")


def comprobar_catalogo():
    ids = [s["id"] for s in CAT["signals"]]
    assert len(ids) == len(set(ids)), "identificadores repetidos"
    esquema = (AQUI / "aps-v1.0.cddl").read_text()
    unidades = set(re.findall(r'"([^"]+)"', esquema.split("unit-code =")[1].split("; ---- 3.2")[0]))
    for s in CAT["signals"]:
        assert re.fullmatch(r"[a-z][a-z0-9_]{0,31}(\.[a-z][a-z0-9_]{0,31})*", s["id"]) and len(s["id"]) <= 128, s["id"]
        assert s["unit"] in unidades and s["cdc"] in CDC, s["id"]
        assert (s["cdc"] == "State") == ("enum" in s), s["id"]
        if "enum" in s: assert s["enum"] in CAT["enumerations"], s["id"]
        if s["scope"] in ("module", "system", "site") and s["cdc"] == "Measurement": assert "aggregation" in s, s["id"]
        if ".limit." in s["id"] or ".setpoint." in s["id"]: assert "restrictive" in s, s["id"]
        if s["status"] == "stable" and "enum" in s:
            assert CAT["enumerations"][s["enum"]]["status"] == "stable", s["id"]
    for n, e in CAT["enumerations"].items(): assert "255" in e["codes"], n
    for lang in EDITIONS:
        texto = (AQUI / lang / "APS_v1.0.md").read_text(encoding="utf-8")
        assert esquema.rstrip() in texto, "el anexo A difiere del esquema"
        for i in ids + [a["id"] for a in CAT["actions"]]: assert f"`{i}`" in texto, f"{i} no figura en el texto"
        for i in set(re.findall(r"`(aibos\.[a-z0-9_.]+[a-z0-9_])`", texto)):
            assert i in ids or i in [a["id"] for a in CAT["actions"]] or i == "aibos.sync.v1", f"{i} no está en el catálogo"
    return len(ids)


class Corte(Exception): pass


def ejecutar(orden, memoria, tiempo):
    """Ejecuta un proceso con tope de memoria residente (MB) y de tiempo (s)."""
    with tempfile.TemporaryFile() as salida:
        p = subprocess.Popen(orden, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)
        inicio = time.monotonic()
        try:
            while p.poll() is None:
                r = subprocess.run(["ps", "-o", "rss=", "-g", str(p.pid)] if sys.platform.startswith("linux")
                                   else ["ps", "-o", "rss=", "-p", str(p.pid)], capture_output=True, text=True).stdout
                mb = sum(map(int, r.split())) / 1024
                if mb > memoria: raise Corte(f"tope de memoria: {mb:.0f} MB")
                if time.monotonic() - inicio > tiempo: raise Corte(f"tope de tiempo: {tiempo} s")
                time.sleep(0.05)
        finally:
            if p.poll() is None: os.killpg(p.pid, signal.SIGKILL); p.wait()
        salida.seek(0)
        return p.returncode, salida.read()[-600:].decode(errors="replace")


def main():
    ap = argparse.ArgumentParser(description="Verify APS v1.0 in English and Spanish.")
    ap.add_argument("--write", "--escribir", dest="escribir", action="store_true")
    ap.add_argument("--validator", "--validador", dest="validador", action="append", default=[],
                    metavar="COMMAND", help="e.g. cddl {schema} validate {cbor}")
    ap.add_argument("--memory", "--memoria", dest="memoria", type=int, default=512, metavar="MB")
    ap.add_argument("--timeout", "--tiempo", dest="tiempo", type=int, default=20, metavar="SECONDS")
    a = ap.parse_args()
    n = comprobar_catalogo()
    ok, mal, casos = construir()
    doc = {"spec": "1.0", "nota": "Datos y claves ficticios.",
           "validos": [vec for vec, _ in ok], "invalidos": [vec for vec, _ in mal],
           "escenarios": casos}
    f = AQUI / "test-vectors-v1.0.json"
    if a.escribir: f.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    if json.loads(f.read_text()) != doc:
        raise ValueError("los vectores publicados no coinciden con los generados")
    comprobar_anexo_c(doc)
    print(f"Catalog: {n} signals, {len(ok)} valid vectors, {len(mal)} invalid vectors, "
          f"{sum(map(len, casos.values()))} scenarios")
    if not a.validador: print("CDDL skipped. Use --validator to check structure.")
    malos = total = 0
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for n, e in esquemas((AQUI / "aps-v1.0.cddl").read_text()).items(): (t / f"{n}.cddl").write_text(e)
        for c in a.validador:
            for (vec, ps), valido in [(x, True) for x in ok] + [(x, False) for x in mal]:
                nombre = vec["nombre"]
                debe = valido or "error_semantico" in vec
                fallas = []
                for esq, valor in ps:
                    (t / "p.cbor").write_bytes(cod(valor))
                    orden = [w.format(schema=t / f"{esq}.cddl", esquema=t / f"{esq}.cddl", cbor=t / "p.cbor") for w in shlex.split(c)]
                    try: rc, salida = ejecutar(orden, a.memoria, a.tiempo)
                    except Corte as e:
                        print(f"STOPPED at {nombre}, part {esq}: {e}"); return 2
                    if rc: fallas.append((esq, salida))
                total += 1
                bien = (not fallas) == debe
                malos += not bien
                resultado = "CDDL rejected: " + ", ".join(e for e, _ in fallas) if fallas else "CDDL accepted"
                if "error_semantico" in vec: resultado += ", semantic rejection: " + vec["error_semantico"]
                print("PASS" if bien else "FAIL", nombre, resultado)
                if not bien and fallas: print(fallas[0][1])
        if a.validador: print(f"Validations: {total}, failures: {malos}")
    return 1 if malos else 0


if __name__ == "__main__":
    sys.exit(main())
