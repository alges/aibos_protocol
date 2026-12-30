# APS · Protocolo AIBOS

[English](README.md) · **Español**

**Borrador público v1.0** · [Especificación en español](es/APS_v1.0.md) · [English specification](en/APS_v1.0.md) · [Licencias](LICENSE.es.md)

APS permite que fabricantes de baterías, integradores y desarrolladores intercambien lecturas, eventos, estimaciones y órdenes con las mismas unidades y convenciones. El Laboratorio ALGES del Advanced Mining Technology Center (AMTC), Universidad de Chile, administra el estándar.

## Primera lectura

El [vector 03](test-vectors-v1.0.json) muestra una batería de cuatro celdas en descarga. Su [descriptor](es/APS_v1.0.md#322-descriptor) está en el vector 02. Los dos primeros valores son 13,2 V y −5,5 A. En APS, la corriente es negativa durante la descarga. La tercera celda figura como `null` porque falta esa observación.

Para probar un lector, decodifique el campo hexadecimal `cbor` de esos dos vectores. Repita la lectura con los vectores 18 a 20. Al cambiar el orden de los campos, el lector debe recuperar los mismos valores por señal.

| Archivo | Para qué sirve |
|---|---|
| [Especificación v1.0](es/APS_v1.0.md) | Interpretar señales, mensajes, calidad de datos y niveles de conformidad |
| [Esquema CDDL](aps-v1.0.cddl) | Comprobar la estructura de mensajes y archivos CBOR |
| [Catálogo v1.0](catalog-v1.0.json) | Consultar las clases, unidades y enumeraciones de 75 señales |
| [Vectores de prueba](test-vectors-v1.0.json) | Probar 24 casos válidos, 25 inválidos y 9 escenarios con estado previo |
| [Verificador](verify.py) | Reproducir los ejemplos y comprobar su coherencia |

## Comprobar el paquete

Desde la raíz del repositorio, con Python 3 y el paquete `cryptography`, ejecute lo siguiente.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install cryptography
python3 verify.py
```

Para validar también la estructura de los mensajes, instale la gema de Ruby `cddl` y ejecute el verificador con el validador externo.

```sh
gem install cddl
python3 verify.py --validador "cddl {esquema} validate {cbor}"
```

El resultado esperado es **49 validaciones y 0 fallos**. De los 25 negativos, 20 incumplen el esquema y 5 requieren comprobar la semántica. Las claves y los datos de los ejemplos son ficticios.

## Alcance de esta versión

El catálogo, el control, el egreso hacia convertidores, la seguridad y el anexo B son provisionales. El control y el egreso siguen pendientes de validación en equipos. Las protecciones de la batería residen en el dispositivo. Consulte las secciones 0.4, 11 y 12 antes de declarar conformidad.

Para proponer una corrección, [abre una incidencia](https://github.com/alges/aibos_protocol/issues) con el número de sección y un ejemplo concreto. Las propuestas de cambio al catálogo deben seguir la sección 2.2.1 de la especificación.

## Historial del borrador

[@aehrenfeld](https://github.com/aehrenfeld) aportó el [borrador original en español de APS v1.0](https://github.com/alges/aibos_protocol/commit/ced56ceb5916a1edf76b759f457efc21c95bcfd7), junto con el esquema, el catálogo, los vectores de prueba y el verificador. Los cinco archivos se importaron sin cambios desde el proyecto AIBOS. [@fnavarrov](https://github.com/fnavarrov) publicó el [borrador bilingüe para revisión](https://github.com/alges/aibos_protocol/commit/3bc20017eac1ea95db8c8aef2bf58d1f2cf10634) con las pruebas actualizadas y las licencias.

## Licencias

El texto y esta guía se distribuyen bajo [CC BY 4.0](LICENSES/CC-BY-4.0.txt), con atribución a ALGES. El esquema, incluido el bloque CDDL del anexo A, el catálogo, los vectores y el verificador se distribuyen bajo [Apache 2.0](LICENSES/Apache-2.0.txt). La [guía de licencias](LICENSE.es.md) incluye un ejemplo de atribución y las condiciones para redistribuir los componentes.
