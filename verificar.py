#!/usr/bin/env python3
"""Genera y comprueba los vectores de prueba de APS v1.0.

Uso: verificar.py [--escribir] [--validador "ORDEN CON {esquema} Y {cbor}"]...
                  [--memoria MB] [--tiempo S]
Requiere el paquete `cryptography`. El validador debe devolver 0 sólo si el
archivo es válido. Con la herramienta de referencia (gema `cddl`):
    verificar.py --validador "cddl {esquema} validate {cbor}"

Los mensajes se validan por partes (sobre, cuerpo, señales y valores): sobre el
mensaje completo algunos validadores retroceden de forma exponencial y agotan la
memoria. Se ejecuta un solo proceso a la vez, con tope de memoria y de tiempo, y
la verificación se detiene en el primer proceso que alcance un tope.

La herramienta `tps_cddl` no aplica `.regexp`: acepta por ello los vectores n05 y
n08, que sólo se distinguen por la forma de un identificador.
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
CAT = json.loads((AQUI / "catalogo-v1.0.json").read_text())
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
    for senal, valor in valores.items(): r += [("senal", senal), ("valor", valor)]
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
        "sobre": con("envelope", ("  12 => body,", "  12 => any,")),
        **{c: con(c) for c in CUERPOS},
        "announce": con("announce", ("? 3 => {+ signal-id => typed-value},   ", "? 3 => {+ tstr => any},"),
                        ("? 8 => [+ catalog-entry],", "? 8 => [+ any],")),
        "entrada": con("catalog-entry"),
        "telemetry-self": con("telemetry-self", ("0 => {+ signal-id => typed-value / null},", "0 => {+ tstr => any},")),
        "senal": con("signal-id"), "valor": con("typed-value"),
        "firmado": con("signed-envelope", ("bstr .cbor envelope", "bstr")),
        "archivo": con("aps-file", ("bstr .cbor aps-message", "bstr")),
    }


def construir():
    ok, mal = [], []
    def v(nombre, desc, x, interior=None): ok.append((nombre, desc, cod(x), partes(x, interior)))
    def m(nombre, desc, x): mal.append((nombre, desc, cod(x), partes(x)))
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
    registros = [{0: b, 1: T0 + 20_000, 2: NODO} for n, _, b, _ in ok if n[:2] in ("03", "07")]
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

    s = sobre([2, {0: ident, 1: lectura}], 3)
    m("n01-sin-procedencia", "Falta la procedencia.", {k: x for k, x in s.items() if k != 10})
    m("n02-entero", "Tensión codificada como entero.", sobre([13, {0: {P + "voltage.terminal": [1, {0: 13}]}}], 5))
    m("n03-modelo", "Estimación sin modelo.", sobre([13, {0: {"aibos.estimate.soc": [7, {0: 0.5}]}}], 5))
    m("n04-reversion", "Consigna sin valor de reversión.",
      sobre([5, {0: bytes(16), 1: [{0: cons, 1: 20.0, 3: fin}], 2: fin}], 2, emisor, _3=APP))
    m("n05-senal", "Identificador de señal con mayúsculas.", sobre([13, {0: {"aibos.Pack.current": [1, {0: 1.0}]}}], 5))
    m("n06-clase", "La clase declarada no corresponde al valor.", sobre([13, {0: {P + "current": [4, {0: 1.5}]}}], 5))
    m("n07-calidad", "Bit de calidad no asignado.", sobre([13, {0: {P + "current": [1, {0: 1.0, 1: 1 << 9}]}}], 5))
    m("n08-ruta", "Tipo de segmento inexistente.", {**s, 2: "/casa/1"})
    m("n09-texto", "Número en una señal de texto.", sobre([13, {0: {P + "bms.firmware_version": [10, {0: 4.2}]}}], 5))
    return ok, mal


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
    md = (AQUI / "APS_ESPECIFICACION_v1.0.md")
    if md.exists():
        texto = md.read_text()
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--escribir", action="store_true"); ap.add_argument("--validador", action="append", default=[])
    ap.add_argument("--memoria", type=int, default=512); ap.add_argument("--tiempo", type=int, default=20)
    a = ap.parse_args()
    n = comprobar_catalogo()
    ok, mal = construir()
    doc = {"spec": "1.0", "nota": "Datos y claves ficticios.",
           "validos": [{"nombre": x, "descripcion": d, "cbor": b.hex()} for x, d, b, _ in ok],
           "invalidos": [{"nombre": x, "descripcion": d, "cbor": b.hex()} for x, d, b, _ in mal]}
    f = AQUI / "vectores-v1.0.json"
    if a.escribir: f.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    assert json.loads(f.read_text()) == doc, "los vectores publicados no coinciden con los generados"
    print(f"catalogo: {n} señales; vectores: {len(ok)} válidos, {len(mal)} inválidos")
    malos = total = 0
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for n, e in esquemas((AQUI / "aps-v1.0.cddl").read_text()).items(): (t / f"{n}.cddl").write_text(e)
        for c in a.validador:
            for (nombre, _, _, ps), debe in [(x, True) for x in ok] + [(x, False) for x in mal]:
                fallas = []
                for esq, valor in ps:
                    (t / "p.cbor").write_bytes(cod(valor))
                    orden = [w.format(esquema=t / f"{esq}.cddl", cbor=t / "p.cbor") for w in shlex.split(c)]
                    try: rc, salida = ejecutar(orden, a.memoria, a.tiempo)
                    except Corte as e:
                        print(f"DETENIDO en {nombre}, parte {esq}: {e}"); return 2
                    if rc: fallas.append((esq, salida))
                total += 1
                bien = (not fallas) == debe
                malos += not bien
                print("bien " if bien else "FALLA", nombre, "rechaza: " + ", ".join(e for e, _ in fallas) if fallas else "acepta")
                if not bien and fallas: print(fallas[0][1])
        if a.validador: print(f"validaciones: {total}, fallas: {malos}")
    return 1 if malos else 0


if __name__ == "__main__":
    sys.exit(main())
