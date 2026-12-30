# APS — AIBOS Protocol Semantic
## Especificación v1.0

[English](../en/APS_v1.0.md) · **Español** · [Guía de uso](../README.es.md)

**Estado:** borrador público para revisión en [alges/aibos_protocol](https://github.com/alges/aibos_protocol). La versión definitiva sigue pendiente de publicación.

**Fecha:** 30 de diciembre de 2026.

**Administrador del estándar:** Laboratorio ALGES, Advanced Mining Technology Center (AMTC), Universidad de Chile.

**Origen:** Proyecto AIBOS.

**Licencias:** el texto se distribuye bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), con atribución al Laboratorio ALGES. El esquema CDDL, incluida su reproducción en el anexo A, el catálogo, los vectores de prueba y el verificador se distribuyen bajo [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). Véase la [guía de licencias y atribución](../LICENSE.es.md).

**Reemplaza a:** APS v0, borrador de trabajo sin valor normativo.

| Archivo | Contenido |
|---|---|
| `APS_v1.0.md` | este documento |
| [aps-v1.0.cddl](../aps-v1.0.cddl) | esquema normativo, reproducido en el anexo A |
| [catalog-v1.0.json](../catalog-v1.0.json) | catálogo de señales, enumeraciones y acciones en forma procesable |
| [test-vectors-v1.0.json](../test-vectors-v1.0.json) | vectores válidos e inválidos y escenarios con estado previo |
| [verify.py](../verify.py) | generación y comprobación de los vectores |
| [`LICENSE.es.md`](../LICENSE.es.md) | licencia aplicable a cada archivo y textos legales incluidos en `LICENSES/` |

---

## 0. Preámbulo

### 0.1 Alcance

APS es un lenguaje común para producir y consumir datos de sistemas de baterías, con independencia del fabricante, del medio físico y del protocolo de enlace. Está dirigido a fabricantes de baterías y de sistemas de gestión (BMS), a integradores y a quienes desarrollan aplicaciones de monitoreo, estimación y control.

La especificación define:

- un **modelo de información**: qué magnitudes existen, cómo se nombran, en qué unidad se expresan y con qué signo;
- un **modelo de mensajes**: el sobre común y los tipos de mensaje;
- las reglas de **calidad**, **tiempo** y **procedencia** que acompañan a cada dato;
- la **codificación** de los mensajes y el formato de los archivos;
- el **contrato** que debe cumplir cualquier transporte;
- los **niveles de conformidad**.

### 0.2 Fuera de alcance

1. Protección de la batería. APS no reemplaza ninguna función de protección (§1.2).
2. Escritura de umbrales de protección (§6.5).
3. Perfiles de equipos concretos y mapeos a otros modelos de información. Se publicarán en versiones 1.x (anexo E).
4. Comunicación entre nodos en malla.
5. Emisión, distribución y revocación de claves.
6. Entidades que no son baterías ni sus equipos asociados, como consumos, generadores, estaciones de carga y misiones. Dependen de cada aplicación y no se han contrastado entre casos de uso.
7. Recomendaciones y estados derivados, como «fin de descarga» o «fin de vida». Resultan de criterios y umbrales de cada aplicación. Una aplicación **PUEDE** transportarlos en el espacio `vendor.`.

### 0.3 Convenciones

Las palabras **DEBE**, **NO DEBE**, **DEBERÍA**, **NO DEBERÍA** y **PUEDE** expresan requisitos. **DEBE** indica una condición absoluta de conformidad. **DEBERÍA** admite excepciones justificadas. **PUEDE** indica una opción.

El esquema del anexo A usa CDDL [RFC 8610] y es normativo. El esquema decide la estructura de los mensajes y este texto decide su significado. Los números entre paréntesis que acompañan a los campos son sus claves en el esquema.

### 0.4 Estabilidad

Cada sección y cada entrada del catálogo tiene una de estas marcas:

| Marca | Significado |
|---|---|
| **[E] Estable** | No cambiará de manera incompatible en ninguna versión 1.x. |
| **[P] Provisional** | Está definida para permitir su uso y su prueba. Puede cambiar en una versión 1.x, con anotación en el registro de cambios. |

Son estables los tres planos, el sobre, las clases de dato, la calidad, el tiempo, la procedencia, la codificación y la persistencia. Son provisionales el catálogo completo de señales y enumeraciones, el control, el egreso hacia convertidores, la seguridad y el anexo B.

La marca provisional tiene una razón concreta en cada caso. El control, el egreso y la seguridad no se han implementado ni probado en equipos. Las señales, incluidas las del conjunto L0, no se han contrastado con otros modelos de información del sector, como los de SunSpec e IEC 61850-7-420. La estructura del catálogo y las reglas de unidades y signo son estables; los nombres y las definiciones de cada señal pueden cambiar hasta completar esa comparación.

Una implementación que dependa de una parte provisional **DEBE** indicar la versión exacta de la especificación que implementa.

### 0.5 Premisas de despliegue

Cada instancia de APS está bajo el control de su propietario. APS es un acuerdo entre instancias independientes, sin servicio central. De ahí se siguen dos consecuencias: dos partes que intercambian datos no comparten necesariamente ninguna infraestructura, y todo archivo debe poder interpretarse por sí solo (§9.3).

---

## 1. Arquitectura [E]

### 1.1 Los tres planos

| Plano | Contenido | Secciones |
|---|---|---|
| **Modelo de información** | identidad, señales, clases de dato, calidad, unidades | §2 |
| **Modelo de mensajes** | sobre, mensajes, tiempo, procedencia, control, seguridad | §3 a §7 |
| **Bindings** | codificación, persistencia y transporte | §8 a §10 |

Un plano **NO DEBE** depender de propiedades del plano que lo transporta. En particular, el modelo de información **NO DEBE** contener elementos motivados por una limitación del transporte, como el tamaño de una trama o la necesidad de sondear.

### 1.2 Invariante de supervisión

> **Ninguna función de protección de un sistema de baterías DEBE depender de la entrega oportuna de un mensaje APS.**

APS no garantiza latencia ni entrega. Por ello:

1. la protección reside siempre en el dispositivo;
2. toda consigna lleva un instante de término y un valor de reversión (§6.2);
3. los límites propios del dispositivo prevalecen sobre cualquier mensaje.

### 1.3 Roles

| Rol | Definición |
|---|---|
| **Dispositivo** | Fuente o destino de datos: BMS, convertidor, sensor o controlador. |
| **Nodo** | Agrega dispositivos, traduce sus protocolos a APS y conserva el registro. |
| **Repositorio** | Recibe y conserva mensajes de uno o más nodos. |
| **Aplicación** | Produce o consume mensajes a través de un nodo o de un repositorio. |

La topología es una estrella: los dispositivos y las aplicaciones se relacionan con un nodo, y el nodo **PUEDE** enviar sus mensajes a uno o más repositorios. La relación directa entre nodos queda reservada.

### 1.4 Relación con las interfaces de programación

Una interfaz de programación (API) es software que ofrece operaciones. APS define el contenido que esas operaciones intercambian: qué significa cada dato y qué forma tiene cada orden.

| Interfaz | Conecta | Papel de APS |
|---|---|---|
| De bajo nivel | Dispositivos con un nodo, mediante controladores de software | Es el resultado de traducir el protocolo de cada dispositivo, y la forma de las órdenes que recibe |
| De alto nivel | Aplicaciones con un nodo o un repositorio | Es la forma de los datos que se consultan y de las órdenes que se solicitan |

APS no define funciones, rutas de acceso ni la configuración de los controladores. Una API es conforme con APS cuando los datos y las órdenes que intercambia cumplen esta especificación.

---

## 2. Modelo de información

### 2.1 Identidad [E]

Una entidad tiene una identidad física y, cuando se conoce, una posición en la instalación.

**Identidad (`entity-id`).** Identifica a la entidad durante toda su vida. Contiene la clase (0), un identificador opaco de 8 a 32 bytes (1) y una etiqueta legible opcional (2) que no identifica.

1. El identificador **DEBE** conservarse cuando la entidad se traslada, se reinstala o cambia de función.
2. **NO DEBE** derivarse de atributos que cambian, como el nombre asignado o la dirección de red.
3. **DEBERÍA** derivarse de un identificador estable del fabricante. Si no existe, **DEBE** generarse una vez y conservarse. Se recomiendan 16 bytes.
4. Dos identidades son iguales cuando coinciden la clase y el identificador. La etiqueta no participa en la comparación.

**Posición (`path`).** Describe dónde está la entidad y qué función cumple en este momento. Alterna tipos e identificadores de segmento:

```
/site/casa/system/kit1/pack/0
```

Los tipos admitidos son `realm`, `site`, `system`, `pack`, `module`, `cell`, `bms`, `converter`, `sensor` y `controller`. En los patrones, `*` sustituye un identificador y `**` sustituye el resto de la ruta.

**Consulta.** Todo almacén conforme **DEBE** permitir la búsqueda por identidad. Si recibe rutas, **DEBE** permitir también la búsqueda por ruta.

**Varios productores [P].** Dos productores pueden observar la misma batería con identidades distintas. El vínculo se declara con `entity-link` en `Announce` (7), indicando si se basa en un identificador fuerte, en la declaración de un operador o en una inferencia. El vínculo **NO DEBE** usarse para mezclar las series de ambos productores en una sola.

### 2.2 Catálogo de señales [E]

Cada magnitud tiene un identificador textual en minúsculas, formado por segmentos separados por puntos, con un máximo de 128 caracteres. El espacio `aibos.` pertenece a esta especificación. Las señales propias de un fabricante **DEBEN** usar el espacio `vendor.<fabricante>.`.

Una entrada declara identificador, clase de dato, unidad canónica, ámbito, estado, versión de incorporación y descripción. Según la señal, declara además conjunto de conformidad, dominio, enumeración, sentido restrictivo (§6.3) y operación de agregación (§2.7).

Reglas de evolución:

1. El significado, la clase, la unidad, el signo y la cardinalidad de una señal estable **NO DEBEN** cambiar.
2. Si uno de esos atributos debe cambiar, se crea otro identificador y la entrada anterior se marca `deprecated`, con su sucesora en `deprecated-by`.
3. Las versiones menores **PUEDEN** agregar señales y códigos de enumeración.
4. Un receptor que encuentre una señal, una clave o un código desconocido **DEBE** conservarlo sin interpretarlo y **DEBE** procesar el resto del mensaje.

La cuarta regla no se aplica a los mensajes de control: un dispositivo **DEBE** rechazar una consigna, un argumento o una acción que no reconozca.

**Señales ajenas al catálogo.** Un emisor que usa señales del espacio `vendor.` **DEBE** entregar su definición en `Announce` (8), con la misma estructura de una entrada del catálogo. Sin ella, el receptor desconoce la unidad y el significado.

#### 2.2.1 Administración

El **Laboratorio ALGES del Advanced Mining Technology Center (AMTC), Universidad de Chile**, administra el estándar y su catálogo. Le corresponde aprobar cambios, publicar versiones y mantener el registro de cambios. Sólo el administrador crea identificadores en el espacio `aibos.`.

**Propuesta.** Cualquier persona u organización puede proponer una señal, un código, una acción o un cambio. Las propuestas se presentan en el repositorio del estándar, donde también se publican las decisiones. La propuesta **DEBE** incluir:

1. identificador sugerido, clase, unidad, ámbito y descripción;
2. la necesidad que resuelve y al menos un equipo o aplicación que use la magnitud;
3. la correspondencia con otros modelos de información, si se conoce;
4. las señales existentes que se consideraron y por qué no bastan.

**Evaluación.** El administrador comprueba que la magnitud no exista con otro nombre, que su definición admita una sola lectura, que no dependa de un fabricante ni de un transporte, y que su clase, unidad y signo sigan esta especificación. La decisión, aceptada o rechazada, se publica en el repositorio con su motivo.

**Paso a estable.** Toda señal nueva ingresa como provisional. Puede declararse estable después de contrastarse con otros modelos de información del sector y de probarse en al menos dos tipos de equipos.

**Versiones.** El catálogo tiene versión propia, con dos números. El segundo aumenta al agregar entradas o al modificar una provisional; el primero, al retirar una entrada estable. Una versión publicada no se modifica. La especificación indica con qué versión del catálogo se publicó.

**Espacio de fabricantes.** El segmento `<fabricante>` identifica a la organización que define la señal. Para evitar coincidencias, la organización **DEBERÍA** registrarlo ante el administrador. El registro no implica conformidad.

Las propuestas y decisiones se pueden consultar en [alges/aibos_protocol](https://github.com/alges/aibos_protocol).

### 2.3 Clases de dato [E]

| N.º | Clase | Valor (0) | Campos propios |
|---|---|---|---|
| 1 | `Measurement` | número | — |
| 2 | `MeasurementVector` | lista de números o `null` | calidad por elemento (3), índices (4) |
| 3 | `Counter` | entero no negativo | época del contador (3) |
| 4 | `State` | código 0 a 255 | — |
| 5 | `Alarm` | verdadero si está activa | severidad (3), causa (4), enclavamiento (5), probabilidad (6), descripción (7) |
| 6 | `Limit` | número | fuente del límite (3) |
| 7 | `Estimate` | número | modelo (3), incertidumbre (4), base (5) |
| 8 | `Forecast` | lista de números | modelo (3), origen (4), eje (5), incertidumbre (6), trayectorias (7) |
| 9 | `Opaque` | bytes | tipo de contenido (3) |
| 10 | `Text` | texto de 1 a 256 bytes | — |

Todas las clases comparten dos campos opcionales: la calidad (1) y el desfase de observación (2). El desfase es el instante en que se observó el valor menos `t_capture`, en microsegundos. Es negativo cuando el valor es anterior a la captura.

**Números.** Todo valor numérico de una medida, un límite, una estimación o un pronóstico **DEBE** codificarse en coma flotante, aunque sea entero. **NO DEBEN** emitirse NaN, infinitos ni cero negativo.

**Clase declarada.** En `Telemetry`, la clase de cada valor la fija el `Descriptor`. En los campos de tipo `typed-value`, el valor se escribe como `[clase, valor]`. Tanto la clase de cada campo del `Descriptor` como la de cada valor tipado **DEBEN** coincidir con la entrada de la señal en el catálogo o en su definición privada. El receptor **DEBE** comprobar esta correspondencia cuando conoce la definición y aplicar §2.2 si la desconoce. Las formas sin etiqueta, como las consignas de §6.2, siguen su regla específica.

#### 2.3.1 Vectores

1. Los elementos de un vector **DEBEN** compartir magnitud y ubicación. Las temperaturas de celdas, de transistores y del ambiente son señales distintas.
2. El `Descriptor` de un vector **DEBE** declarar qué significa el índice: posición física, orden en que informa el dispositivo o identificador lógico.
3. El orden de informe **NO DEBE** declararse como posición física sin haberlo comprobado.
4. La señal `aibos.pack.temperature.sensors` recoge sensores cuya ubicación se desconoce. **NO DEBE** usarse si la ubicación se conoce.

#### 2.3.2 Contadores

Un contador sólo crece. Si se reinicia o se reemplaza, su época (3) **DEBE** aumentar. Un consumidor **NO DEBE** calcular diferencias entre épocas distintas. El contador de tiempo de un dispositivo se trata en §4.4.

#### 2.3.3 Alarmas

La severidad va de 1 a 5: informativa, menor, aviso, mayor y crítica. Una alarma enclavada permanece activa hasta que se reconoce, aunque haya cesado su causa.

Una alarma puede provenir del dispositivo o del análisis de un modelo. La procedencia del mensaje las distingue: `measured` en el primer caso y `estimated` en el segundo. Si el modelo calcula la probabilidad de la condición, se informa en (6). La descripción (7) es informativa y **NO DEBE** usarse para tomar decisiones automáticas.

#### 2.3.4 Límites

Un límite declara si proviene del dispositivo (1), de la configuración (2) o de un cálculo del nodo (3). Un límite es una condición de operación admisible. Una consigna, que es una petición, usa otra señal (§6.2).

#### 2.3.5 Estimaciones

Una estimación es el resultado de un modelo y **DEBE** identificarlo con su nombre y versión. **DEBERÍA** incluir la huella de sus parámetros.

1. El valor (0) es la media de la distribución estimada. Si el modelo entrega sólo un valor puntual, es ese valor y la incertidumbre se omite.
2. La base (5) distingue lo estimado (1) de lo supuesto (2). Un estado de salud fijado en su valor inicial **DEBE** declararse supuesto.
3. La incertidumbre admite cuatro formas, que **PUEDEN** combinarse: varianza (0), intervalo con su probabilidad (1), cuantiles (2) y muestras de igual peso (3).
4. Las muestras son realizaciones de la distribución estimada. Una muestra con pesos distintos **DEBE** remuestrearse antes de emitirse.
5. Un valor puntual **NO DEBE** representarse como un conjunto de muestras idénticas, porque expresaría una certeza que el modelo no tiene.
6. Un emisor **NO DEBE** informar una incertidumbre que el modelo no calculó.
7. La ausencia de incertidumbre significa que no se conoce. **NO DEBE** interpretarse como incertidumbre nula.

Una estimación **NO DEBE** publicarse con el identificador de una señal medida o informada por el dispositivo. Por ejemplo, `aibos.pack.soc.reported` es lo que informa el BMS y `aibos.estimate.soc` es lo que calcula un modelo.

#### 2.3.6 Pronósticos

Un pronóstico contiene un valor central por instante. El eje se expresa con un paso constante o con una lista de instantes en orden creciente. Con paso constante, el elemento *i*, contado desde cero, corresponde a origen + (*i* + 1) × paso.

La incertidumbre por instante (6) y las trayectorias (7) son opcionales y, si están presentes, **DEBEN** tener un elemento por instante. Las trayectorias se escriben como una matriz de instantes por muestras. Su campo (0) es verdadero sólo si cada columna corresponde a una misma trayectoria en todos los instantes. Un consumidor **NO DEBE** calcular magnitudes que dependan de la evolución temporal, como el tiempo hasta un umbral, con trayectorias no emparejadas.

#### 2.3.7 Contenido opaco

`Opaque` transporta contenido no modelado, con su tipo. **NO DEBE** usarse para una magnitud que ya tenga entrada en el catálogo, ni para órdenes dirigidas a un dispositivo.

#### 2.3.8 Texto

`Text` sirve para atributos que no son números ni estados, como una versión de firmware. **NO DEBE** usarse para una magnitud numérica ni para un estado enumerable. **DEBERÍA** declararse en `Announce` y no repetirse en la telemetría.

### 2.4 Calidad y ausencia [E]

La calidad es un conjunto de bits. Si se omite, el valor es válido y sin observaciones.

| Bit | Nombre | Se activa cuando |
|---|---|---|
| 0 | `invalid` | el valor no puede utilizarse |
| 1 | `questionable` | puede utilizarse con reservas |
| 2 | `operator-declared` | lo declaró una persona y no lo informó el dispositivo |
| 3 | `stale` | es un valor anterior que no se ha refrescado |
| 4 | `out-of-range` | está fuera del dominio declarado |
| 5 | `sensor-fault` | el dispositivo informó una falla del sensor |
| 6 | `schema-uncertain` | la correspondencia entre esquema y dispositivo no está confirmada |

**Antigüedad.** `stale` **DEBE** activarse cuando la antigüedad del valor supera el máximo que declara su campo en el `Descriptor` (11). Si no se declara, el máximo es tres veces la cadencia del campo o, en su defecto, la del flujo. Sin ninguna cadencia declarada, el emisor **DEBE** informar el desfase de todo valor repetido.

**Ausencia.** Un valor desconocido **NO DEBE** reemplazarse por cero ni por un valor plausible. Las ausencias se distinguen así:

| Situación | Representación |
|---|---|
| El flujo no entrega la señal | la señal no figura en el `Descriptor` |
| La señal no se observó en esta lectura | `null` en lugar del valor |
| El equipo no tiene sensores de ese tipo | vector vacío |
| Un sensor del vector no entregó valor | `null` en ese elemento |
| El dispositivo informó un estado que no reconoce | código 255 |

**Defectos parciales.** Un receptor **DEBE** entregar las partes válidas de un mensaje aunque otras no lo sean. Esta regla no se aplica a los mensajes de control, que se aceptan o se rechazan completos, ni a los que incumplen el esquema del sobre.

### 2.5 Unidades y signo [E]

El catálogo declara una unidad canónica para cada señal.

| Magnitud | Unidad | Magnitud | Unidad |
|---|---|---|---|
| Tensión | V | Resistencia | Ω (`Ohm`) |
| Corriente | A | Fracción (SoC, SoH) | 1 |
| Temperatura | °C (`Cel`) | Ángulo | ° (`deg`) |
| Carga | Ah | Distancia | m |
| Potencia | W | Velocidad | m/s (`m_s`) |

1. Todo valor de un mensaje APS **DEBE** estar en la unidad canónica. La conversión la realiza el nodo al recibir el dato original.
2. El `Descriptor` conserva la unidad de origen y la transformación aplicada: canónico = original × escala + desplazamiento. Es información de trazabilidad, por lo que el consumidor **NO DEBE** volver a aplicarla.
3. El estado de carga y el de salud se expresan como fracción. El estado de salud **PUEDE** superar 1.
4. Las coordenadas usan WGS84, en grados decimales.

> **La corriente es positiva cuando la batería se carga y negativa cuando se descarga.**

La potencia sigue la misma convención. El productor **DEBE** normalizar el signo y el consumidor **NO DEBE** corregirlo. El signo **DEBE** comprobarse con corriente real en ambos sentidos para cada tipo de dispositivo, porque un signo invertido produce datos verosímiles y modelos erróneos.

### 2.6 Señales

#### 2.6.1 Conjunto L0: obligatorias [P]

| Señal | Clase | Unidad | Significado |
|---|---|---|---|
| `aibos.pack.voltage.terminal` | Measurement | V | Tensión en los terminales de la batería |
| `aibos.pack.current` | Measurement | A | Corriente de la batería, positiva en carga |
| `aibos.pack.temperature.max` | Measurement | °C | Mayor temperatura entre los sensores de la batería |
| `aibos.pack.capacity.nominal` | Measurement | Ah | Capacidad nominal declarada |
| `aibos.pack.voltage.nominal` | Measurement | V | Tensión nominal declarada |
| `aibos.pack.chemistry` | State | 1 | Química de las celdas (`chemistry`) |
| `aibos.pack.topology.series_count` | Counter | 1 | Grupos de celdas en serie |
| `aibos.pack.topology.parallel_count` | Counter | 1 | Celdas en paralelo por grupo |
| `aibos.pack.charge_enabled` | State | 1 | El dispositivo permite la carga en este momento (`enable`) |
| `aibos.pack.discharge_enabled` | State | 1 | El dispositivo permite la descarga en este momento (`enable`) |
| `aibos.pack.protection_state` | State | 1 | Estado de las protecciones del dispositivo (`protection_state`) |

#### 2.6.2 Conjunto L0: obligatorias si el dispositivo las entrega [P]

| Señal | Clase | Unidad | Significado |
|---|---|---|---|
| `aibos.pack.soc.reported` | Measurement | 1 | Estado de carga que informa el dispositivo |
| `aibos.pack.soh.reported` | Measurement | 1 | Estado de salud que informa el dispositivo |
| `aibos.pack.capacity.remaining` | Measurement | Ah | Carga remanente que informa el dispositivo |
| `aibos.cell.voltage` | MeasurementVector | V | Tensión de cada grupo de celdas |
| `aibos.cell.temperature` | MeasurementVector | °C | Temperatura medida sobre las celdas |

`aibos.pack.temperature.max` **PUEDE** calcularla el nodo a partir de los sensores de la batería. En `aibos.pack.topology.series_count` y `aibos.pack.topology.parallel_count`, el conteo se refiere a la batería completa que identifica el sobre.

**Conjunto incompleto.** Muchos dispositivos no informan su química, su topología o sus valores nominales.

1. Un operador **PUEDE** declararlos. El valor **DEBE** llevar entonces el bit `operator-declared`.
2. Las señales obligatorias que siguen sin conocerse **DEBEN** figurar en `Announce` (5).
3. Un valor desconocido **NO DEBE** inferirse de otros datos y presentarse como declarado.
4. Una batería con señales obligatorias desconocidas **NO DEBE** participar en el egreso hacia un convertidor (§6.6).

#### 2.6.3 Conjunto L0-C: interfaz con convertidores [P]

| Señal | Clase | Unidad | Significado | Restrictivo |
|---|---|---|---|---|
| `aibos.pack.limit.charge_voltage.max` | Limit | V | Tensión máxima admisible en carga | `min` |
| `aibos.pack.limit.discharge_voltage.min` | Limit | V | Tensión mínima admisible en descarga | `max` |
| `aibos.pack.limit.charge_current.max` | Limit | A | Magnitud máxima admisible de la corriente de carga | `min` |
| `aibos.pack.limit.discharge_current.max` | Limit | A | Magnitud máxima admisible de la corriente de descarga | `min` |
| `aibos.pack.request.charge_enable` | State | 1 | La batería admite carga (`enable`) | — |
| `aibos.pack.request.discharge_enable` | State | 1 | La batería admite descarga (`enable`) | — |
| `aibos.pack.request.charge_priority` | State | 1 | Prioridad de carga que solicita la batería (`charge_priority`) | — |
| `aibos.pack.request.full_charge` | State | 1 | La batería solicita una carga completa (`flag`) | — |
| `aibos.converter.link.state` | State | 1 | Estado del enlace con el convertidor (`link_state`) | — |

La regla que gobierna los valores de este conjunto está en §6.6.

#### 2.6.4 Consignas [P]

| Señal | Clase | Unidad | Significado | Restrictivo |
|---|---|---|---|---|
| `aibos.pack.setpoint.charge_current.max` | Measurement | A | Magnitud máxima de la corriente de carga | `min` |
| `aibos.pack.setpoint.discharge_current.max` | Measurement | A | Magnitud máxima de la corriente de descarga | `min` |
| `aibos.pack.setpoint.charge_voltage.max` | Measurement | V | Tensión máxima de carga | `min` |
| `aibos.pack.setpoint.discharge_voltage.min` | Measurement | V | Tensión mínima de descarga | `max` |
| `aibos.pack.setpoint.power` | Measurement | W | Potencia de la batería, positiva en carga | `zero` |
| `aibos.pack.setpoint.charge_enable` | State | 1 | Permitir la carga (`flag`) | `min` |
| `aibos.pack.setpoint.discharge_enable` | State | 1 | Permitir la descarga (`flag`) | `min` |

#### 2.6.5 Estimaciones y pronósticos [P]

| Señal | Clase | Unidad | Significado |
|---|---|---|---|
| `aibos.estimate.soc` | Estimate | 1 | Estado de carga estimado |
| `aibos.estimate.soh` | Estimate | 1 | Estado de salud estimado, como fracción de la capacidad nominal |
| `aibos.estimate.capacity` | Estimate | Ah | Capacidad total estimada |
| `aibos.estimate.internal_resistance` | Estimate | Ω | Resistencia interna estimada |
| `aibos.estimate.cycles.equivalent` | Estimate | 1 | Ciclos completos equivalentes |
| `aibos.forecast.soc` | Forecast | 1 | Evolución futura del estado de carga |

#### 2.6.6 Otras señales de la batería y de contexto [P]

| Señal | Clase | Unidad | Significado |
|---|---|---|---|
| `aibos.pack.cycles.reported` | Counter | 1 | Ciclos que informa el dispositivo |
| `aibos.pack.temperature.sensors` | MeasurementVector | °C | Temperaturas de sensores cuya ubicación no se conoce |
| `aibos.pack.balancing.active` | State | 1 | El BMS está balanceando al menos un grupo de celdas (`flag`) |
| `aibos.cell.balancing` | MeasurementVector | 1 | Balanceo de cada grupo de celdas: 1 activo, 0 inactivo |
| `aibos.pack.manufacture.date` | Text | 1 | Fecha de fabricación de la batería |
| `aibos.pack.bms.firmware_version` | Text | 1 | Versión de firmware del BMS que gobierna la batería |
| `aibos.context.position.latitude` | Measurement | ° | Latitud WGS84 |
| `aibos.context.position.longitude` | Measurement | ° | Longitud WGS84 |
| `aibos.context.position.altitude` | Measurement | m | Altitud elipsoidal WGS84 |
| `aibos.context.position.accuracy` | Measurement | m | Radio de precisión horizontal informado por el receptor |
| `aibos.context.position.hdop` | Measurement | 1 | Dilución horizontal de la precisión |
| `aibos.context.position.satellites` | Counter | 1 | Satélites usados en la solución |
| `aibos.context.speed` | Measurement | m/s | Velocidad sobre el terreno |
| `aibos.context.heading` | Measurement | ° | Rumbo respecto del norte geográfico, en sentido horario |
| `aibos.context.distance.cumulative` | Counter | m | Distancia acumulada |
| `aibos.context.temperature.ambient` | Measurement | °C | Temperatura ambiente |
| `aibos.context.device.uptime` | Counter | µs | Tiempo del dispositivo desde su arranque |

**Datos de fabricación.** La fecha se escribe como `AAAA-MM-DD`, `AAAA-MM` o `AAAA`, según la precisión conocida. Una fecha nula o imposible informada por el equipo, como `0000-00-00`, **DEBE** tratarse como desconocida. La versión de firmware se conserva como la informa el BMS, sin convertirla en número. Un campo que el controlador de software rellena sin haberlo leído se trata como desconocido. Un cambio de firmware **DEBE** emitirse como evento `config-changed`, porque puede alterar la decodificación.

**Balanceo.** La señal de la batería indica si hay balanceo en algún grupo. El vector indica en cuáles, con el mismo índice que `aibos.cell.voltage`.

La posición de una entidad fija **DEBERÍA** declararse una vez en `Announce`. La posición puede revelar dónde está una persona. Todo servicio que la entregue **DEBERÍA** exigir autenticación, y **NO DEBERÍA** incluirla en una respuesta que no la haya solicitado de forma expresa.

#### 2.6.7 Módulos, sistemas y sitios [P]

| Señal | Clase | Unidad | Significado | Agregación |
|---|---|---|---|---|
| `aibos.module.voltage` | Measurement | V | Tensión del módulo | suma |
| `aibos.module.temperature.max` | Measurement | °C | Mayor temperatura entre los sensores del módulo | máximo |
| `aibos.system.topology.connection` | State | 1 | Conexión eléctrica entre las baterías del sistema (`system_connection`) | — |
| `aibos.system.voltage.terminal` | Measurement | V | Tensión en los terminales del sistema | según conexión |
| `aibos.system.current` | Measurement | A | Corriente del sistema, positiva en carga | según conexión |
| `aibos.system.power` | Measurement | W | Potencia del sistema, positiva en carga | suma |
| `aibos.system.temperature.max` | Measurement | °C | Mayor temperatura entre las baterías del sistema | máximo |
| `aibos.system.capacity.nominal` | Measurement | Ah | Capacidad nominal del sistema | según conexión |
| `aibos.system.energy.nominal` | Measurement | Wh | Energía nominal del sistema | suma |
| `aibos.system.soc.reported` | Measurement | 1 | Estado de carga del sistema, ponderado por energía nominal | media ponderada |
| `aibos.system.soc.reported.min` | Measurement | 1 | Menor estado de carga entre las baterías del sistema | mínimo |
| `aibos.system.batteries.total` | Measurement | 1 | Baterías que forman parte del sistema | conteo |
| `aibos.system.batteries.reporting` | Measurement | 1 | Baterías del sistema con datos vigentes | conteo |
| `aibos.site.power` | Measurement | W | Potencia de las baterías del sitio, positiva en carga | suma |
| `aibos.site.temperature.max` | Measurement | °C | Mayor temperatura entre las baterías del sitio | máximo |
| `aibos.site.energy.nominal` | Measurement | Wh | Energía nominal del sitio | suma |
| `aibos.site.soc.reported` | Measurement | 1 | Estado de carga del sitio, ponderado por energía nominal | media ponderada |
| `aibos.site.soc.reported.min` | Measurement | 1 | Menor estado de carga entre las baterías del sitio | mínimo |
| `aibos.site.batteries.total` | Measurement | 1 | Baterías que forman parte del sitio | conteo |
| `aibos.site.batteries.reporting` | Measurement | 1 | Baterías del sitio con datos vigentes | conteo |

La capacidad, la energía y el estado de carga siguen las definiciones de las señales de batería. Los conteos son medidas y no contadores, porque pueden disminuir. Las reglas de cálculo están en §2.7.

#### 2.6.8 Enumeraciones

| Enumeración | Estado | Códigos |
|---|---|---|
| `chemistry` | [P] | 1 LFP; 2 NMC; 3 NCA; 4 LTO; 5 LCO; 6 LMO; 7 plomo-ácido; 8 níquel; 9 sodio; 10 otra; 255 desconocida |
| `enable` | [P] | 0 no permitido; 1 permitido; 2 permitido con restricción; 255 desconocido |
| `protection_state` | [P] | 0 normal; 1 aviso; 2 sobretensión; 3 subtensión; 4 sobrecorriente en carga; 5 sobrecorriente en descarga; 6 sobretemperatura; 7 subtemperatura; 8 cortocircuito; 9 desbalance; 10 fallo interno; 11 varias protecciones activas; 255 desconocido |
| `charge_priority` | [P] | 0 normal; 1 recomendada; 2 forzada; 255 desconocida |
| `link_state` | [P] | 0 desconectado; 1 conectado; 2 degradado; 3 en fallo; 255 desconocido |
| `flag` | [P] | 0 no; 1 sí; 255 desconocido |
| `system_connection` | [P] | 1 paralelo; 2 serie; 3 mixta; 255 desconocida |

El código 255 significa «desconocido» en toda enumeración de señales. Los códigos 240 a 254 quedan disponibles para uso privado y **NO DEBEN** emitirse hacia terceros. Los demás códigos sin asignar están reservados.

### 2.7 Agregación entre niveles [P]

Un **sistema** es un conjunto de baterías conectadas eléctricamente entre sí. Un **sitio** es un conjunto de baterías que se gestionan en un mismo lugar, estén o no conectadas entre sí. Por ello un sitio tiene potencia y energía, pero no una tensión ni una corriente propias.

**Medir o calcular.** Si un equipo mide la magnitud en el sistema, el valor se emite como `measured`. Si un nodo la obtiene de las baterías, se emite como `aggregated`. Ambos valores se emiten en mensajes distintos y **NO DEBEN** combinarse.

**Cálculo.** Con *n* baterías, donde *V*, *I*, *C* y *SoC* son la tensión, la corriente, la capacidad nominal y el estado de carga informado de cada una, y *E* es el producto de su capacidad y su tensión nominales:

| Magnitud | Paralelo | Serie |
|---|---|---|
| Tensión | media de *V* | suma de *V* |
| Corriente | suma de *I* | media de *I* |
| Capacidad nominal | suma de *C* | mínimo de *C* |
| Potencia | suma de *V* × *I* | suma de *V* × *I* |
| Energía nominal | suma de *E* | suma de *E* |
| Estado de carga | suma de *SoC* × *E*, dividida por la suma de *E* | igual |
| Temperatura máxima | máximo | máximo |

La tensión de un módulo es la suma de las tensiones de sus grupos de celdas en serie.

Reglas:

1. **Conexión.** La tensión, la corriente y la capacidad de un sistema sólo se calculan si su conexión es paralelo o serie. La conexión la declara el operador y se informa en `Announce` (3). Si es mixta o desconocida, **DEBEN** medirse u omitirse.
2. **Baterías.** La procedencia **DEBE** enumerar las baterías incluidas en el cálculo, también cuando el resultado es de un sitio con varios sistemas. Cada batería se cuenta una vez, aunque la observen varios productores.
3. **Vigencia.** Un valor `invalid` o `stale`, o de una batería sin datos, **NO DEBE** entrar en el cálculo. La potencia de cada batería se calcula con la tensión y la corriente de una misma lectura.
4. **Cálculo incompleto.** Si falta el valor de alguna batería, el resultado **DEBE** llevar el bit `questionable`. Una suma incompleta subestima la magnitud y un máximo incompleto puede ocultar el valor más alto. Si falta el de todas, el resultado es `null`.
5. **Conteos.** El total proviene de la configuración del sistema o del sitio. El número de baterías con datos vigentes **DEBERÍA** emitirse junto con los demás valores agregados.
6. **Dominio.** **NO DEBEN** agregarse baterías reales con simuladas.
7. **Dispersión.** El estado de carga ponderado puede ocultar una batería descargada. **DEBERÍA** emitirse junto con el menor estado de carga.
8. **Límites.** v1.0 no define la agregación de límites, consignas ni estimaciones. Un nodo **NO DEBE** obtener los límites de un sistema sumando los de sus baterías, porque la corriente puede repartirse de forma desigual.

---

## 3. Modelo de mensajes

### 3.1 Sobre [E]

Todo mensaje viaja en un sobre.

| Clave | Campo | Oblig. | Significado |
|---|---|---|---|
| 0 | versión | sí | versión mayor del protocolo: 1 |
| 1 | `entity` | sí | entidad a la que se refiere el mensaje; en una orden o consulta, su destinataria |
| 2 | `path` | no | posición de la entidad |
| 3 | `source` | sí | participante que emite y numera el mensaje |
| 4 | `origin` | no | productor original, cuando `source` tradujo desde otro formato |
| 5 | `t_capture` | sí | instante de la observación; en los demás mensajes, el de emisión |
| 7 | reloj | sí | calidad del reloj de `t_capture` (§4.2) |
| 8 | `seq` | sí | número de secuencia |
| 9 | `correlation` | condicional | identificador de 16 bytes que vincula una solicitud con sus respuestas |
| 10 | procedencia | sí | origen del dato (§5.1) |
| 11 | dominio | sí | real, simulación o sombra (§5.2) |
| 12 | cuerpo | sí | mensaje |
| 13 | sesión | no | sesión de adquisición |
| 14 | `epoch` | no | época de la numeración; ausente equivale a 0 |
| 15 | testigo | no | testigo de capacidad (§7.2) [P] |
| 16 | `uid` | no | clave del registro en el sistema de origen |

La clave 6 está reservada. El instante de recepción no forma parte del sobre: se anota en el registro (§9.2), de modo que el mensaje conserve sus bytes originales.

**Correlación.** La clave 9 es obligatoria en `Command`, `SetControl`, `Configure`, `Result`, `Query` y `Bulk`. Es opcional en los demás mensajes. El emisor **DEBE** asignar una correlación distinta a cada solicitud nueva dirigida a la misma entidad. Cada respuesta, incluidas todas las partes de un `Bulk`, **DEBE** copiar los 16 bytes de la solicitud cuando ésta lleve correlación. Una retransmisión conserva el mensaje completo. Si falta una correlación obligatoria o su longitud es incorrecta, el receptor **DEBE** descartar el mensaje sin ejecutarlo ni inventar una correlación para responder.

**Numeración.**

1. `seq` **DEBE** aumentar en uno con cada mensaje que un `source` emite sobre una misma entidad.
2. Si la numeración se reinicia, `epoch` **DEBE** aumentar.
3. El par (`epoch`, `seq`) **NO DEBE** repetirse para una misma combinación de `source` y entidad, salvo al retransmitir el mismo mensaje con los mismos bytes.
4. Un salto de `seq` indica mensajes no recibidos.

**Reenvío.** Un participante que retransmite un mensaje APS **DEBE** conservarlo sin modificarlo ni volver a numerarlo. Un participante que traduce datos desde otro formato emite un mensaje propio: figura como `source`, usa su propia numeración y declara en `origin` al productor original, si lo conoce.

**Uniformidad.** Todos los valores de un mensaje **DEBEN** compartir la procedencia y el dominio que declara el sobre. Una lectura que combina valores medidos y estimados se emite en dos mensajes.

### 3.2 Mensajes

| N.º | Mensaje | Función | Estado |
|---|---|---|---|
| 0 | `Announce` | presenta una entidad y sus capacidades | [E] |
| 1 | `Descriptor` | declara el esquema de un flujo | [E] |
| 2 | `Telemetry` | lectura posicional | [E] |
| 3 | `Event` | cambio discreto | [E] |
| 4 | `Command` | acción inmediata | [P] |
| 5 | `SetControl` | consigna con vigencia | [P] |
| 6 | `Configure` | parámetro persistente | [P] |
| 7 | `Result` | respuesta a los mensajes 4, 5 y 6 | [P] |
| 8 | `Query` | solicitud de mensajes registrados | [E] |
| 9 | `Bulk` | entrega de mensajes registrados | [E] |
| 10 | `Describe` | solicitud de esquema y capacidades | [E] |
| 11 | `Sync` | comparación de relojes | [E] |
| 12 | `Opaque` | contenido no modelado | [E] |
| 13 | `TelemetrySelf` | lectura autodescriptiva | [E] |

#### 3.2.1 `Announce`

Declara los niveles de conformidad alcanzados (0), las versiones de la especificación admitidas (1) y la versión del catálogo (2). Puede incluir atributos estáticos (3), los `Descriptor` vigentes (4), las señales obligatorias no disponibles (5), la zona horaria del sitio (6), vínculos entre entidades (7) y la definición de señales ajenas al catálogo (8). La zona horaria sólo informa: todos los instantes del protocolo están en UTC.

El emisor **DEBE** enviarlo al iniciar una sesión y cuando cambie su contenido.

#### 3.2.2 `Descriptor`

Contiene la lista ordenada de campos del flujo (3), la versión del catálogo (5) y, de forma opcional, un alias (1) y la cadencia nominal (4). Cada campo declara señal, clase y unidad de origen. Puede declarar escala, desplazamiento, cardinalidad, significado del índice, enumeración, cadencia propia y antigüedad máxima.

**Identidad.** El identificador (0) es el SHA-256 de la codificación determinista (§8.1) del mapa formado sólo por las claves 3 y 5. No dependen de él el alias, la cadencia nominal ni la entidad.

1. Dos `Descriptor` con el mismo identificador son el mismo esquema, cualquiera sea la vía por la que se obtuvieron. Un perfil publicado de un equipo es un `Descriptor` entregado por adelantado.
2. Un receptor **DEBE** comprobar el identificador antes de usar el `Descriptor`.
3. Un `Descriptor` no se modifica. Un cambio en los campos produce otro identificador.
4. El alias vale sólo dentro de la sesión en que se declaró. Al guardar o exportar un mensaje **DEBE** poder resolverse su identificador (§9.3).

**Esquema no confirmado.** Si el esquema se eligió por configuración o por inferencia, sin que el dispositivo lo declare ni se haya comprobado, todos sus valores **DEBEN** llevar el bit `schema-uncertain`.

#### 3.2.3 `Telemetry` y `TelemetrySelf`

`Telemetry` contiene la referencia al `Descriptor` (0) y un valor por cada campo, en el mismo orden (1). El número de valores **DEBE** coincidir con el número de campos. Cada valor presente **DEBE** cumplir la regla CDDL de la clase de su posición. Si falta la observación, se conserva la posición con `null`.

`TelemetrySelf` contiene un mapa de señales a valores con su clase. Se interpreta sin `Descriptor`. Si se incluye una señal que no se observó, su valor **DEBE** ser `null` en lugar del par completo. Esta alternativa se limita a la telemetría. Los atributos de `Announce` requieren un valor tipado y las señales obligatorias desconocidas se enumeran en su campo (5).

Un receptor que no conoce el `Descriptor` de un mensaje **DEBE** conservarlo sin interpretarlo y **DEBERÍA** solicitarlo con `Describe`. **NO DEBE** interpretarlo con otro esquema.

#### 3.2.4 `Event`

Los eventos de señal (tipos 1 a 8) contienen la señal (0), el valor nuevo (1), el anterior si se conoce (2), el tipo de evento (3) y, opcionalmente, el autor del cambio (4). Todo cambio observado en `aibos.pack.protection_state`, `aibos.pack.charge_enabled` o `aibos.pack.discharge_enabled` **DEBE** emitirse como evento, además de aparecer en la telemetría.

**Cambio de esquema.** El evento `schema-changed` se codifica como `[3, {3: 9, 5: anterior, 6: nuevo}]`. Las claves 5 y 6 contienen los identificadores completos de 32 bytes de los dos `Descriptor` del flujo. **DEBEN** ser distintos. Se excluyen los alias y los campos de evento de señal (0, 1, 2 y 4). El evento vincula los esquemas y no cambia la interpretación de las lecturas ya emitidas.

**Alertas de modelos.** Una alerta que emite un modelo o una aplicación se representa como evento `alarm-raised` y, al cesar, `alarm-cleared`. El valor es de clase `Alarm`. La procedencia es `estimated` e identifica el modelo; **DEBERÍA** incluir el mensaje con la estimación evaluada. Las alertas dependen de cada aplicación, por lo que sus identificadores pertenecen al espacio `vendor.`. Una alerta **NO DEBE** emitirse con el identificador de una protección del dispositivo.

**Cambios de umbral.** Un cambio en un umbral de alerta o de operación se emite como `config-changed`, con el valor nuevo, el anterior y el autor. El umbral es de clase `Limit`, con fuente `configured`. El identificador pertenece al espacio `vendor.`, salvo que el catálogo defina el límite. Volver al valor por defecto es también un cambio, y el evento lleva el valor que queda vigente.

**Umbrales de protección.** Un cambio observado en un umbral de protección del BMS **DEBERÍA** emitirse del mismo modo. Informarlo no autoriza a escribirlo (§6.5).

**Otros cambios.** Un cambio en los datos declarados de la batería se comunica con un `Announce` nuevo. Un cambio en los parámetros de un modelo queda registrado en la huella que lleva cada estimación (§2.3.5) y no requiere evento.

El autor (4) **DEBERÍA** ser un identificador de rol o de cuenta, sin datos personales.

#### 3.2.5 `Query` y `Bulk`

`Query` solicita mensajes de una entidad por rango de secuencia (0), por intervalo de tiempo (1) o por señales (2). Las condiciones presentes se aplican en conjunto. Los rangos incluyen ambos extremos.

`Bulk` entrega los mensajes con sus bytes originales (0), indica si faltan más (1) e incluye los `Descriptor` que esos mensajes usan (2). Comparte `correlation` con la solicitud. Una consulta sin resultados recibe un `Bulk` vacío. Un `Bulk` **NO DEBE** contener otro `Bulk`.

#### 3.2.6 `Describe`

La respuesta es un `Announce` y los `Descriptor` solicitados (0) o, si no se indica ninguno, todos los vigentes. Con el campo (1) se solicita telemetría autodescriptiva durante el plazo indicado.

#### 3.2.7 `Sync`

Contiene el instante del emisor (0) y, en la respuesta, el instante recibido (1). Sirve para estimar la diferencia entre relojes. **NO DEBE** usarse para ajustar el reloj de un dispositivo.

### 3.3 Sesión [E]

1. Una sesión comienza con `Announce` y termina cuando el binding la declara caída.
2. El emisor **DEBE** enviar cada `Descriptor` antes del primer `Telemetry` que lo use.
3. El emisor **DEBE** repetir sus `Descriptor` vigentes al menos cada 300 s, salvo que el binding garantice que el receptor los conserva.
4. Cuando un esquema sustituye a otro en un flujo, incluso si sólo cambia el orden de los campos, el emisor **DEBE** enviar primero el `Descriptor` nuevo, después el evento `schema-changed` (§3.2.4) y sólo entonces la primera `Telemetry` que lo use. Si cambia el contenido de `Announce`, también se actualiza según §3.2.1. La presentación inicial de un flujo, la repetición del mismo esquema y los cambios que conservan el identificador **NO DEBEN** generar ese evento.

---

## 4. Tiempo [E]

### 4.1 Representación

Los instantes son microsegundos enteros desde `1970-01-01T00:00:00Z`, sin segundos intercalares. Las duraciones son microsegundos enteros. Un valor de origen con mayor resolución se trunca.

### 4.2 Calidad del reloj

El sobre declara de dónde proviene `t_capture`: desconocido (0), oscilador libre (1), sincronizado por red (2), sincronizado con asistencia de hardware (3), satelital (4) o asignado por el nodo (5). Puede agregar la incertidumbre y la deriva.

Si el dispositivo no entrega el instante y lo pone el nodo al recibir el dato, la fuente **DEBE** ser `host-assigned` (5).

### 4.3 Orden

Los mensajes de un mismo `source` sobre una misma entidad se ordenan por (`epoch`, `seq`). Un consumidor **NO DEBE** ordenarlos por `t_capture`, porque un ajuste de reloj alteraría el orden. Entre fuentes distintas no existe un orden definido y la comparación de instantes **DEBE** considerar la incertidumbre de ambos relojes. Dos mensajes distintos **PUEDEN** tener el mismo `t_capture`.

### 4.4 Contador del dispositivo

Algunos dispositivos no conocen la fecha y sólo cuentan el tiempo desde su arranque. Ese contador vuelve a cero al reiniciarse o al alcanzar su valor máximo.

1. El contador se emite como `aibos.context.device.uptime`, en microsegundos. **NO DEBE** escribirse en `t_capture`.
2. Si el valor disminuye, el nodo **DEBE** aumentar la época de la señal (§2.3.2), sea por reinicio o por desborde.
3. Dentro de una misma época, los intervalos entre lecturas **DEBERÍAN** calcularse con el contador, porque no lo alteran los ajustes del reloj ni la demora del enlace.
4. Un nodo que recibe lecturas acumuladas **PUEDE** reconstruir sus instantes a partir del contador y de un instante propio de referencia. La fuente del reloj es `host-assigned` y la incertidumbre **DEBE** incluir la del enlace y la deriva del dispositivo.
5. **NO DEBE** reconstruirse un instante a través de un cambio de época. Si no hay referencia en esa época, la fuente del reloj es `unknown` y `t_capture` es el instante de recepción.

Un dispositivo que emite APS y pierde la numeración al reiniciarse **DEBE** aumentar `epoch` (§3.1), para lo cual necesita memoria persistente o un reloj confiable. Si no dispone de ninguno, un nodo **DEBE** numerar sus mensajes y el dispositivo no puede declararse L1.

---

## 5. Procedencia y dominio [E]

### 5.1 Procedencia

La procedencia es obligatoria y no tiene valor por defecto.

| N.º | Procedencia | Contenido |
|---|---|---|
| 1 | `measured` | dispositivo que midió o informó y versión del controlador de software |
| 2 | `estimated` | modelo, señales y mensajes de entrada, supuestos y semilla |
| 3 | `simulated` | escenario, semilla y modelo |
| 4 | `replayed` | registro de origen y mensaje original |
| 5 | `aggregated` | baterías incluidas, mensajes de entrada y operación; si ésta se omite, es la que el catálogo define para cada señal |
| 6 | `imputed` | método con que se rellenó el valor |
| 7 | `imported` | sistema o archivo histórico del que proviene |

1. Un valor rellenado **DEBE** emitirse como `imputed`.
2. Un dato histórico cuyas condiciones de medición no se conocen **DEBE** emitirse como `imported`.
3. Una estimación **DEBERÍA** referirse a los mensajes de entrada, y **DEBE** declarar los supuestos que condicionan su resultado.
4. En los mensajes que no contienen datos de la batería, como órdenes y consultas, la procedencia es `measured` y nombra a la entidad que los emite.

### 5.2 Dominio de ejecución

| N.º | Dominio | Significado |
|---|---|---|
| 1 | `real` | datos de equipos físicos o acciones sobre ellos |
| 2 | `sim` | datos generados por simulación y acciones sin efecto físico |
| 3 | `shadow` | mensajes que se habrían emitido, calculados junto a la operación real y sin efecto |

1. Un binding **NO DEBE** entregar a un dispositivo físico un mensaje de control cuyo dominio no sea `real`.
2. Todo dato que proviene de una simulación **DEBE** conservar el dominio `sim`, también cuando se reproduce, se agrega o alimenta un modelo.
3. Si un canal no puede representar el dominio, **NO DEBEN** enviarse por él datos que no sean `real`.

---

## 6. Control [P]

Esta sección define la forma de los mensajes de control y las reglas para ejecutarlos. **No se ha implementado ni validado en equipos.** Una implementación **DEBERÍA** ejecutarla primero en los dominios `sim` y `shadow`.

### 6.1 `Command`: acción inmediata

Contiene la acción (0), argumentos (1), expiración (2) y un indicador opcional de idempotencia (3), falso por defecto.

| Acción | Efecto |
|---|---|
| `aibos.action.alarm.acknowledge` | Reconoce las alarmas enclavadas de la entidad |
| `aibos.action.telemetry.refresh` | Solicita una lectura inmediata del dispositivo |

1. La expiración y los reintentos siguen §7.3 y §7.4.
2. La idempotencia indica que solicitar la misma acción mediante una orden nueva tiene el mismo efecto sobre el estado. **NO DEBE** usarse para ejecutar otra vez una retransmisión ni para omitir las comprobaciones de la orden nueva.
3. La habilitación de la carga o la descarga tiene efecto sostenido. Se solicita con `SetControl` y **NO DEBE** implementarse como acción.

### 6.2 `SetControl`: consigna con vigencia

Un programa contiene un identificador (0), una o más directivas (1) y una expiración (2). Cada directiva contiene:

| Clave | Campo | Oblig. |
|---|---|---|
| 0 | señal de consigna (§2.6.4) | sí |
| 1 | valor solicitado, en la unidad canónica | sí |
| 2 | inicio; ausente equivale a inmediato | no |
| 3 | término | sí |
| 4 | valor de reversión | sí |
| 5 | rampa máxima, en unidades canónicas por segundo | no |

El valor de una consigna de clase `State` es un entero; el de las demás, un número en coma flotante. El código 255 **NO DEBE** usarse como consigna.

### 6.3 Reglas de ejecución

1. **Límites propios.** Los límites y las protecciones del dispositivo prevalecen siempre. Si una consigna los excede, el dispositivo **DEBE** rechazarla o aplicar su límite e informar `partial` con el valor efectivo.
2. **Reloj.** Un dispositivo sin reloj confiable **DEBE** rechazar toda directiva.
3. **Vigencia.** Una directiva termina en su término o en la expiración del programa, lo que ocurra primero. El dispositivo **DEBE** rechazar una vigencia mayor que el máximo que admite.
4. **Término.** Al terminar una directiva se aplica otra directiva vigente para la misma señal. Si no existe, se aplica el valor de reversión de la última que terminó. Si varias terminan a la vez, se aplica la reversión más restrictiva.
5. **Pérdida de comunicación.** El dispositivo **DEBE** cumplir los términos por sí mismo, sin esperar instrucciones.
6. **Solapamiento.** Si varias directivas vigentes afectan a la misma señal, se aplica la más restrictiva.
7. **Ventanas pasadas.** Una directiva cuya ventana quedó completamente en el pasado **NO DEBE** ejecutarse.
8. **Reemplazo.** Un programa nuevo con el mismo identificador reemplaza al anterior en una sola operación. Si el nuevo se rechaza, el anterior continúa.
9. **Instantes.** Todos los instantes son absolutos y en UTC. **NO DEBEN** usarse reglas de calendario ni horas locales.

El catálogo define para cada señal cuál valor es más restrictivo:

| `restrictive` | Valor más restrictivo |
|---|---|
| `min` | el menor |
| `max` | el mayor |
| `zero` | si todos tienen el mismo signo, el de menor magnitud; si tienen signos distintos, cero |

### 6.4 `Result`

Toda orden nueva con sobre válido **DEBE** producir un único resultado final con la misma `correlation`. El dispositivo **PUEDE** enviar antes un resultado `accepted`. La retransmisión de un resultado ya generado conserva sus bytes, incluida su numeración (§3.1). El receptor sólo lo asocia a la solicitud de la misma entidad y correlación.

| N.º | Estado | Final | Significado |
|---|---|---|---|
| 1 | `accepted` | no | la orden es válida y se ejecutará |
| 2 | `rejected` | sí | la orden no se ejecutará |
| 3 | `executed` | sí | la orden se ejecutó; en un programa, quedó instalado |
| 4 | `failed` | sí | la ejecución falló |
| 5 | `expired` | sí | se recibió al alcanzar su expiración o después |
| 6 | `superseded` | sí | otra orden la reemplazó antes de ejecutarse |
| 7 | `partial` | sí | se ejecutó en parte; el campo (3) contiene los valores efectivos |

Un emisor que no recibe el resultado **NO DEBE** suponer que la orden se ejecutó ni que se ignoró.

### 6.5 `Configure`: parámetro persistente

`Configure` contiene los parámetros (0), el instante obligatorio de expiración de la solicitud (1) y la versión de configuración esperada, si se conoce (2). La expiración limita la aceptación de la escritura (§7.3). Los parámetros ya aplicados se conservan después de un reinicio y no revierten al expirar la solicitud.

1. El dispositivo **DEBE** releer los parámetros escritos y devolverlos en `Result` (3). Sin esa relectura, la escritura no se considera aplicada.
2. Si la orden indica la versión de configuración esperada (2) y no coincide con la actual, el dispositivo **DEBE** rechazarla.
3. El nodo **DEBE** registrar el valor anterior, el nuevo, el autor y el instante.
4. **APS v1.0 no permite escribir umbrales de protección.** Un emisor **NO DEBE** solicitarlo y un receptor **DEBE** rechazarlo. Un umbral mal escrito puede impedir que la protección actúe. Una versión posterior podrá admitirlo según el nivel de autorización del usuario (anexo E).

El catálogo v1.0 no incluye señales de configuración. Los parámetros se identifican en el espacio `vendor.`.

### 6.6 Egreso hacia convertidores

Se aplica cuando un nodo entrega a un inversor o a un cargador los datos de una batería.

1. **Derivación.** Los cuatro límites del conjunto L0-C **DEBEN** obtenerse de la configuración y del estado reales de la batería. **NO DEBEN** usarse constantes, valores por defecto ni valores de otra química. Si un límite no puede obtenerse, se marca `invalid` u omite, y el egreso **NO DEBE** iniciarse.
2. **Requisitos.** El conjunto L0 obligatorio **DEBE** estar completo.
3. **Vigilancia.** El nodo **DEBE** comprobar la antigüedad de los datos de la batería con un temporizador propio, independiente de la recepción de mensajes.
4. **Pérdida de datos.** Si los datos exceden la antigüedad admitida, el nodo **NO DEBE** seguir entregando el último límite como si fuera vigente. Para cada señal con respaldo configurado para esa batería, **DEBE** elegir el más restrictivo entre el último límite válido y el respaldo, según `restrictive` (§2.6.3). Para las dos corrientes máximas y la tensión máxima de carga se toma el menor (`min`). Para la tensión mínima de descarga se toma el mayor (`max`). Sin respaldo para una corriente, su límite es cero. Sin respaldo para una tensión, el nodo **NO DEBE** inventar ni repetir esa tensión y **DEBE** declarar la ausencia ante el convertidor de inmediato.
5. **Ausencia.** Si la pérdida continúa, el nodo **DEBE** declararse ausente ante el convertidor, del modo que ese equipo reconozca.
6. **Registro.** Todo mensaje emitido hacia el convertidor **DEBE** conservarse (§9.4).

Se recomiendan tres cadencias de la batería para pasar a los límites de respaldo y 60 s para declarar la ausencia. Ambos valores **DEBEN** ajustarse a los requisitos del convertidor.

---

## 7. Seguridad [P]

### 7.1 Alcance

La especificación define cómo se firma un mensaje y cómo se expresa una autorización. No define cómo se emiten, distribuyen o revocan las claves. Los mensajes `Command`, `SetControl` y `Configure` del dominio `real` **DEBEN** firmarse y llevar un testigo de capacidad.

### 7.2 Testigo de capacidad

El testigo declara el emisor (0), la clave pública del autorizado (1), los permisos (2) y su vigencia (3 y 4). Cada permiso contiene un alcance, expresado como patrón de ruta o identidad, y las operaciones permitidas. Puede limitar las señales y el rango de sus valores.

| N.º | Operación | Permite |
|---|---|---|
| 1 | `read` | leer |
| 2 | `control` | `Command` y `SetControl` |
| 3 | `configure` | `Configure` |
| 5 | `administer` | administrar la entidad; no incluye las demás operaciones |

El número 4 está reservado para la escritura de umbrales de protección, que v1.0 no permite. Un testigo de v1.0 **NO DEBE** concederlo. Lo que un testigo no concede está prohibido.

### 7.3 Firma

1. La firma usa `COSE_Sign1` [RFC 9052] con Ed25519, algoritmo −19 [RFC 9864], y sin datos externos.
2. El contenido firmado es el sobre completo codificado de forma determinista, incluido el testigo.
3. El identificador de clave es el SHA-256 de la clave pública de 32 bytes.
4. El testigo se firma con la misma construcción, con la clave de un emisor en quien el dispositivo confía.
5. La firma **DEBE** verificarse sobre los bytes recibidos, sin volver a codificarlos.

Antes de ejecutar una orden real, el dispositivo **DEBE** comprobar en orden la firma del testigo, su vigencia, la firma del mensaje con la clave que el testigo autoriza y los permisos. Si alguna comprobación falla, **DEBE** rechazar la orden. Luego se resuelven las repeticiones (§7.4) y, para una orden nueva, la expiración. Estas dos últimas reglas también rigen en simulación y sombra.

Sin reloj confiable se rechaza la orden. Si el instante de recepción es mayor o igual que la expiración de `Command` (2), `SetControl` (2) o `Configure` (1), el receptor **DEBE** devolver `expired` sin ejecutar la orden. En un programa aceptado siguen rigiendo los términos de §6.3.

El dispositivo **DEBE** comparar el alcance de los permisos con su propia identidad y con la ruta que tiene configurada. **NO DEBE** usar para ello la ruta que declara el mensaje. **DEBE** rechazar además toda orden cuya `entity` no sea una entidad que él controla.

La firma es adicional a la protección del canal, porque un mensaje puede atravesar varios enlaces.

### 7.4 Repetición

El receptor mantiene el estado de cada clave autorizada y entidad controlada. En simulación y sombra sin firma se usa `source` en lugar de la clave. Los dominios mantienen estados separados. El receptor **DEBE** conservar de forma persistente el mayor par (`epoch`, `seq`) aceptado y registrar la correlación, los bytes de la solicitud o su huella y el resultado de cada orden aceptada. El registro de aceptación **DEBE** preceder al efecto y sobrevivir a un reinicio.

1. Si la correlación coincide y los bytes son idénticos, el receptor **DEBE** devolver el resultado almacenado sin repetir el efecto, aunque haya recibido órdenes posteriores. Si la ejecución sigue pendiente, **PUEDE** repetir el `accepted` previo y **DEBE** conservar una sola ejecución y un solo resultado final.
2. Si la correlación de una orden aceptada se reutiliza con bytes distintos, el receptor **DEBE** rechazar la solicitud sin reemplazar el registro original.
3. Con una correlación nueva, el par **DEBE** ser estrictamente mayor en orden lexicográfico que el último aceptado. En otro caso se rechaza la orden, incluso cuando se desconoce el resultado previo. Un rechazo **NO DEBE** avanzar la numeración aceptada.

---

## 8. Codificación [E]

### 8.1 CBOR determinista

Los mensajes se codifican en CBOR con las reglas deterministas básicas de RFC 8949, §4.2.1: longitudes definidas, enteros y números en su forma más corta que conserve el valor, y claves ordenadas por sus bytes codificados.

1. Un mismo contenido **DEBE** producir siempre los mismos bytes. De ello dependen el identificador del `Descriptor` y la firma.
2. Un número en coma flotante conserva su tipo: 13.0 no se codifica como entero.
3. Un receptor **DEBE** rechazar un mapa con claves repetidas.
4. El tipo de medio es `application/aps+cbor`, aún no registrado.

### 8.2 Claves

| Rango | Uso |
|---|---|
| 0 a 63 | asignadas por esta versión |
| 64 a 127 | reservadas para los campos que agreguen las versiones 1.x |
| 128 a 255 | extensiones privadas |

Un emisor **NO DEBE** usar claves sin asignar de los dos primeros rangos. Una extensión privada **NO DEBE** alterar el significado de los campos normativos.

### 8.3 Otras representaciones

Un sistema **PUEDE** almacenar o transmitir los datos en JSON, en tablas o en otra forma. Esas representaciones son derivadas: si difieren, prevalece el mensaje CBOR. La codificación compacta de `Telemetry` queda para una versión posterior.

---

## 9. Persistencia [E]

### 9.1 Registro

1. El registro es de sólo adición. Un mensaje guardado **NO DEBE** modificarse.
2. **DEBE** permitir la búsqueda por entidad e instante y por `source`, entidad, `epoch` y `seq`.
3. Un mensaje recibido dos veces se guarda una vez.
4. Si dos mensajes distintos comparten `source`, entidad, `epoch` y `seq`, el registro **DEBE** conservar el primero y señalar el conflicto.

### 9.2 Entrada

Cada entrada contiene los bytes exactos del mensaje (0), el instante de recepción o emisión (1) y el nodo que la registra (2). El instante lo asigna quien registra, por lo que cada participante anota el suyo sin alterar el mensaje.

### 9.3 Archivo

> **Un archivo APS se interpreta con su solo contenido.**

Un archivo contiene la marca `"APS"` (0), las versiones de la especificación (1) y del catálogo (2), los `Descriptor` (3), entradas de catálogo (4) y el registro (5).

1. **DEBE** incluir todos los `Descriptor` que usan sus mensajes.
2. **DEBE** incluir la definición de las señales que no pertenecen al catálogo publicado de la versión indicada.
3. Un mensaje que usa un alias **DEBE** acompañarse, en el mismo archivo, del mensaje que lo declaró en esa sesión. Un emisor que prevé exportar sus mensajes **DEBERÍA** usar el identificador completo.

### 9.4 Captura y retención

Un nodo **DEBE** poder conservar durante un tiempo limitado los bytes originales del dispositivo, con su instante de recepción, incluidos los de tramas que no superan la verificación de integridad. Permiten corregir el histórico cuando se descubre un error de decodificación. Un nodo con almacenamiento restringido **PUEDE** reducir los plazos y las cuotas.

| Contenido | Retención recomendada |
|---|---|
| Mensajes APS | permanente, salvo decisión del propietario |
| Bytes originales en operación normal | hasta 72 h o 1 GiB |
| Bytes originales en torno a una anomalía | ±60 s, en una cuota aparte |
| Bytes originales de un equipo o firmware nuevo | 30 días sin anomalías |
| Mensajes de control y de egreso hacia convertidores | permanente |

El propietario **PUEDE** eliminar datos de su instancia. La eliminación **DEBE** abarcar mensajes completos, sin modificar los que permanecen.

---

## 10. Contrato de binding [E]

Un binding define cómo viajan los mensajes por un transporte concreto. Todo binding **DEBE**:

1. delimitar los mensajes y, si el transporte no los admite completos, segmentarlos y detectar segmentos perdidos;
2. documentar cómo obtiene el receptor los `Descriptor`;
3. conservar el orden de cada fuente o permitir que el receptor lo recupere;
4. impedir que un mensaje de control que no sea `real` llegue a un dispositivo físico;
5. informar si la sesión está establecida, degradada o caída;
6. declarar qué partes de APS no puede representar.

Un binding **NO DEBE**:

1. definir magnitudes que no estén en el catálogo o en un espacio de fabricante;
2. rellenar valores ausentes;
3. ofrecer garantías de latencia en nombre del protocolo;
4. exponer tramas, registros o sondeos en el modelo de información.

**Envío diferido.** Un nodo sin conexión **DEBE** conservar sus mensajes y enviarlos cuando la recupere. Un mensaje sólo se considera entregado cuando el receptor confirma que lo guardó. La confirmación de un mensaje posterior **NO DEBE** ocultar la falta de uno anterior.

El anexo B contiene un binding provisional para JSON sobre HTTPS.

---

## 11. Conformidad [E]

### 11.1 Niveles

| Nivel | Nombre | Requisitos | Incluye |
|---|---|---|---|
| **L0** | Observado | Un nodo produce el conjunto L0 de un dispositivo que no conoce APS, con sobre, procedencia, calidad, unidades y signo conformes. | — |
| **L1** | Nativo | El dispositivo emite `Announce`, `Descriptor`, `Telemetry` y `Event`, y responde a `Describe`, también con telemetría autodescriptiva. | L0 |
| **L2** [P] | Controlable | Cumple §6 y §7. | L1 |
| **L3** [P] | Estimador | Emite `Estimate` o `Forecast` conforme a §2.3.5, §2.3.6 y §5.1. | L1 |
| **L4** | Federado | Reservado. | — |

El conjunto de señales L0 es provisional (§0.4), por lo que una declaración de conformidad se refiere siempre a una versión del catálogo.

L2 y L3 son independientes. Un producto puede estimar sin aceptar órdenes. `Announce` declara todos los niveles alcanzados.

### 11.2 Pruebas mínimas

| N.º | Prueba | Nivel |
|---|---|---|
| 1 | Los mensajes emitidos cumplen el esquema y su codificación es determinista. | L0 |
| 2 | Los vectores válidos se aceptan y los inválidos se rechazan. | L0 |
| 3 | El signo de la corriente es correcto con corriente real de carga y de descarga. | L0 |
| 4 | Una magnitud cuya unidad de origen no es la canónica se convierte correctamente. | L0 |
| 5 | Se conserva `null` en ambas formas de telemetría, se comprueba la clase de cada valor y se marca `stale` según §2.4. | L0 |
| 6 | Las señales obligatorias desconocidas figuran en `Announce`. | L0 |
| 7 | Un archivo exportado se interpreta en un sistema ajeno al emisor. | L0 |
| 8 | Se recupera un salto de `seq` con `Query` y `Bulk` correlacionados. Se interpreta la telemetría anterior y posterior a un cambio de orden de campos. | L1 |
| 9 | Una directiva revierte a su término, también sin comunicación. | L2 |
| 10 | Una orden del dominio `sim` no llega al dispositivo. | L2 |
| 11 | Una retransmisión idéntica recupera el resultado sin repetir el efecto. Se rechazan conflictos de secuencia o correlación y órdenes reales sin firma o fuera de sus permisos. Se comprueba la expiración de los tres tipos de orden. | L2 |
| 12 | Una estimación declara modelo, base y supuestos, y no usa una señal medida. | L3 |

Los vectores cubren la prueba 2 y sirven de apoyo a la prueba 1. El anexo C incluye escenarios de reintento y de pérdida de datos. Una implementación que declare egreso hacia convertidores **DEBE** comprobar también §6.6 en simulación, con y sin respaldo y con ambos sentidos restrictivos. No existe todavía una suite que ejecute todas las pruebas sobre equipos. Una declaración de conformidad **DEBE** indicar el nivel, las versiones de la especificación y del catálogo, y las pruebas realizadas.

---

## 12. Limitaciones conocidas

1. **Implementación.** Al cierre de este borrador ningún producto emite mensajes APS v1.0. Los vectores se generaron con un codificador propio. Se comprobaron por partes con un validador CDDL independiente y se contrastaron con las reglas semánticas indicadas en el anexo C.
2. **Control, egreso y seguridad.** No se han probado en equipos.
3. **Catálogo.** Sus nombres no se han contrastado con otros modelos de información del sector. Por ello todas las señales y enumeraciones son provisionales.
4. **Seguridad.** Falta la gestión de claves, sin la cual §7 no basta para operar control en producción.
5. **Rendimiento.** No se ha medido el tamaño ni la cadencia alcanzable en enlaces de baja capacidad.

---

## Anexo A. Esquema CDDL (normativo)

Los mensajes tienen como regla raíz `aps-message`; los archivos, `aps-file`. Las entradas de catálogo usan la regla `catalog-entry` y claves textuales.

```cddl
; APS v1.0 - normative schema (RFC 8610)
; SPDX-License-Identifier: Apache-2.0
; [E] stable  [P] provisional (see specification section 0.4)

aps-message = envelope / signed-envelope

; ---- 3.1 Envelope [E] ----
envelope = {
  0 => 1,                          ; protocol major version
  1 => entity-id,                  ; entity the message concerns
  ? 2 => path,
  3 => node-id,                    ; source issuing and numbering the message
  ? 4 => node-id,                  ; origin producer if source translated
  5 => timestamp,                  ; t_capture
  7 => clock-quality,
  8 => uint,                       ; seq
  10 => provenance,
  11 => exec-domain,
  ( 9 => correlation, 12 => correlated-body
  // ? 9 => correlation, 12 => other-body ),
  ? 13 => bstr .size 16,           ; acquisition session
  ? 14 => uint,                    ; epoch, defaults to 0
  ? 15 => bstr .cbor signed-capability,  ; [P]
  ? 16 => bstr .size 16,           ; uid of the record in the source system
  ext
}

ext = ( * ext-key => any )         ; future and extension keys
ext-key = 64..255

node-id = bstr .size (8..32)
correlation = bstr .size 16
timestamp = uint                   ; microseconds since 1970-01-01T00:00:00Z
duration = uint                    ; microseconds

; ---- 2.1 Identity [E] ----
entity-id = {
  0 => entity-class,
  1 => bstr .size (8..32),
  ? 2 => tstr
}
entity-class = &(
  pack: 1, module: 2, cell: 3, bms: 4, converter: 5,
  sensor: 6, controller: 7, site: 8, system: 9, node: 10
)
path = tstr .regexp "(/(realm|site|system|pack|module|cell|bms|converter|sensor|controller)/[a-z0-9_-]{1,64})+"
path-pattern = tstr .regexp "(/(realm|site|system|pack|module|cell|bms|converter|sensor|controller)/([a-z0-9_-]{1,64}|[*]))*(/[*][*])?"
signal-id = tstr .regexp "[a-z][a-z0-9_]{0,31}([.][a-z][a-z0-9_]{0,31})*"

; ---- 2.3 Data classes [E] ----
cdc-name = &(
  Measurement: 1, MeasurementVector: 2, Counter: 3, State: 4, Alarm: 5,
  Limit: 6, Estimate: 7, Forecast: 8, Opaque: 9, Text: 10
)

; value with class declared by the Descriptor
cdc-value = measurement / measurement-vector / counter / state / alarm /
            limit / estimate / forecast / opaque / text-value

; value declaring its own class
typed-value = [1, measurement] / [2, measurement-vector] / [3, counter] /
              [4, state] / [5, alarm] / [6, limit] / [7, estimate] /
              [8, forecast] / [9, opaque] / [10, text-value]

common = (
  ? 1 => quality,
  ? 2 => int                       ; observation time minus t_capture in microseconds
)

measurement = { 0 => float, common, ext }
measurement-vector = {
  0 => [* float / null], common,
  ? 3 => [* quality],              ; per-element quality
  ? 4 => [* uint],                 ; indices if different from 0..n-1
  ext
}
counter = { 0 => uint, common, ? 3 => uint, ext }      ; 3 is the counter epoch
state = { 0 => 0..255, common, ext }
alarm = {
  0 => bool, common,
  3 => severity,
  ? 4 => uint,                     ; cause code
  ? 5 => bool,                     ; latched
  ? 6 => 0.0..1.0,                 ; probability of the condition
  ? 7 => tstr,                     ; human-readable description
  ext
}
severity = 1..5
limit = { 0 => float, common, 3 => limit-source, ext }
limit-source = &( device: 1, configured: 2, derived: 3 )

estimate = {
  0 => float, common,
  3 => model-ref,
  ? 4 => uncertainty,
  ? 5 => estimate-basis,           ; defaults to estimated
  ext
}
estimate-basis = &( estimated: 1, assumed: 2 )

model-ref = {
  0 => tstr,                       ; model identifier
  1 => tstr,                       ; version
  ? 2 => bstr                      ; parameter fingerprint
}

uncertainty = {
  ? 0 => float,                    ; variance
  ? 1 => [lo: float, hi: float, p: float],
  ? 2 => [+ [q: float, v: float]], ; quantiles
  ? 3 => [+ float],                ; equally weighted samples
  ext
}

forecast = {
  0 => [+ float], common,          ; central value per time point
  3 => model-ref,
  4 => timestamp,                  ; origin time
  5 => forecast-axis,
  ? 6 => [+ uncertainty],          ; uncertainty per time point
  ? 7 => ensemble,
  ext
}
forecast-axis = { 0 => duration } / { 1 => [+ timestamp] }
ensemble = {
  0 => bool,                       ; true if column i follows the same trajectory
  1 => [+ [+ float]]               ; [time point][sample]
}

opaque = { 0 => bstr, common, 3 => tstr, ext }
text-value = { 0 => tstr .size (1..256), common, ext }

; ---- 2.4 Quality [E] ----
quality = uint .bits quality-bit
quality-bit = &(
  invalid: 0, questionable: 1, operator-declared: 2, stale: 3,
  out-of-range: 4, sensor-fault: 5, schema-uncertain: 6
)

unit-code = "V" / "mV" / "A" / "mA" / "Cel" / "K" / "Ah" / "mAh" / "C" /
            "Wh" / "kWh" / "W" / "kW" / "Ohm" / "mOhm" / "s" / "ms" / "us" /
            "1" / "%" / "deg" / "m" / "km" / "m_s" / "Hz"

; ---- 3.2 Messages ----
correlated-body = command / set-control / configure / result / query / bulk
other-body = announce / descriptor / telemetry / event / describe / sync /
             opaque-msg / telemetry-self

announce = [0, {                   ; [E]
  0 => [* conformance-level],
  1 => [+ tstr],                   ; specification versions, e.g. "1.0"
  2 => tstr,                       ; catalog version
  ? 3 => {+ signal-id => typed-value},   ; static attributes
  ? 4 => [* descriptor-id],
  ? 5 => [* signal-id],            ; unavailable L0 signals
  ? 6 => tstr,                     ; site IANA time zone, informational
  ? 7 => [* entity-link],          ; [P]
  ? 8 => [+ catalog-entry],        ; signals outside the published catalog
  ext
}]
conformance-level = 0..4

entity-link = {                    ; [P]
  0 => link-kind,
  1 => entity-id,
  ? 2 => link-basis
}
link-kind = &( same-physical-entity: 1 )
link-basis = &( strong-identifier: 1, operator: 2, inferred: 3 )

descriptor = [1, {                 ; [E]
  0 => descriptor-id,
  ? 1 => uint,                     ; session alias
  3 => [+ field-def],
  ? 4 => duration,                 ; nominal stream interval
  5 => tstr,                       ; catalog version
  ext
}]
descriptor-id = bstr .size 32
descriptor-ref = descriptor-id / uint

field-def = {
  0 => signal-id,
  1 => cdc-name,
  2 => unit-code,                  ; source unit
  ? 4 => float,                    ; scale, defaults to 1.0
  ? 5 => float,                    ; offset, defaults to 0.0
  ? 6 => uint,                     ; vector cardinality
  ? 7 => index-semantics,
  ? 8 => tstr,                     ; enumeration
  ? 9 => duration,                 ; field-specific reporting interval
  ? 11 => duration                 ; maximum age before marking stale
}
index-semantics = &( physical-position: 1, report-order: 2, logical-id: 3 )

telemetry = [2, {                  ; [E]
  0 => descriptor-ref,
  1 => [+ cdc-value / null],       ; one value per field-def, in order
  ext
}]
optional-value = typed-value / null
telemetry-self = [13, {            ; [E]
  0 => {+ signal-id => optional-value},
  ext
}]

event = [3, signal-event / schema-changed]   ; [E]
signal-event = {
  0 => signal-id,
  1 => typed-value,
  ? 2 => typed-value,              ; previous value
  3 => event-kind,
  ? 4 => tstr,                     ; author of change
  ext
}
event-kind = &(
  transition: 1, alarm-raised: 2, alarm-cleared: 3, cycle-start: 4,
  cycle-end: 5, connected: 6, disconnected: 7, config-changed: 8
)
schema-changed = {
  3 => 9,
  5 => descriptor-id,              ; previous
  6 => descriptor-id,              ; new
  ext
}

command = [4, {                    ; [P]
  0 => signal-id,                  ; registered action
  ? 1 => {+ signal-id => typed-value},
  2 => timestamp,                  ; expiration
  ? 3 => bool                      ; idempotent across distinct orders, defaults to false
}]

set-control = [5, {                ; [P]
  0 => bstr .size 16,              ; program identifier
  1 => [+ directive],
  2 => timestamp                   ; program expiration
}]
directive = {
  0 => signal-id,                  ; setpoint signal
  1 => setpoint-value,
  ? 2 => timestamp,                ; start, immediate if absent
  3 => timestamp,                  ; end
  4 => setpoint-value,             ; fallback value
  ? 5 => float                     ; maximum ramp rate in canonical units per second
}
setpoint-value = float / uint      ; uint only for State setpoints

configure = [6, {                  ; [P]
  0 => {+ signal-id => typed-value},
  1 => timestamp,                  ; write request expiration
  ? 2 => tstr                      ; expected configuration version
}]

result = [7, {                     ; [P]
  0 => result-status,
  ? 1 => uint,
  ? 2 => tstr,
  ? 3 => {+ signal-id => typed-value}    ; readback
}]
result-status = &(
  accepted: 1, rejected: 2, executed: 3, failed: 4, expired: 5,
  superseded: 6, partial: 7
)

query = [8, {                      ; [E]
  ? 0 => {                         ; sequence range
    0 => node-id, 1 => uint, 2 => uint, 3 => uint   ; source, epoch, from, to
  },
  ? 1 => [from: timestamp, to: timestamp],
  ? 2 => [+ signal-id],
  ? 3 => uint                      ; maximum message count
}]
bulk = [9, {                       ; [E]
  0 => [* bstr .cbor aps-message],
  1 => bool,                       ; true if more messages follow
  2 => [* descriptor]
}]
describe = [10, {                  ; [E]
  ? 0 => [+ descriptor-id],
  ? 1 => duration                  ; request self-describing telemetry for this duration
}]
sync = [11, {                      ; [E]
  0 => timestamp,
  ? 1 => timestamp,
  ? 2 => clock-quality
}]
opaque-msg = [12, opaque]          ; [E]

; ---- 4 Time [E] ----
clock-quality = {
  0 => clock-source,
  ? 1 => duration,                 ; estimated uncertainty
  ? 2 => uint                      ; drift in parts per million
}
clock-source = &(
  unknown: 0, free-running: 1, network: 2, precision: 3, satellite: 4,
  host-assigned: 5
)

; ---- 5 Provenance and domain [E] ----
provenance = measured / estimated / simulated / replayed / aggregated /
             imputed / imported
measured = [1, { 0 => entity-id, ? 1 => tstr }]
estimated = [2, {
  0 => model-ref,
  ? 1 => [+ signal-id],            ; input signals
  ? 2 => [+ message-ref],          ; input messages
  ? 3 => [+ tstr],                 ; assumptions
  ? 4 => uint                      ; seed
}]
simulated = [3, { 0 => tstr, 1 => uint, ? 2 => model-ref }]
replayed = [4, { 0 => tstr, 1 => message-ref }]
aggregated = [5, {
  ? 0 => aggregation,              ; defaults to the catalog rule for each signal
  1 => [+ entity-id],              ; batteries used in the calculation
  ? 2 => [+ message-ref]           ; input messages
}]
imputed = [6, { 0 => tstr }]
imported = [7, { 0 => tstr }]
aggregation = &( sum: 1, mean: 2, min: 3, max: 4, weighted-mean: 5, count: 6 )
message-ref = {
  0 => node-id, 1 => entity-id, 2 => uint, 3 => uint    ; source, entity, epoch, seq
}
exec-domain = &( real: 1, sim: 2, shadow: 3 )

; ---- 7 Security [P] ----
signed-envelope = #6.18([
  bstr .cbor protected-header, {}, bstr .cbor envelope, bstr .size 64
])
signed-capability = #6.18([
  bstr .cbor protected-header, {}, bstr .cbor capability, bstr .size 64
])
protected-header = { 1 => -19, 4 => bstr .size 32 }     ; alg Ed25519, kid

capability = {
  0 => tstr,                       ; issuer
  1 => bstr .size 32,              ; subject's Ed25519 public key
  2 => [+ grant],
  3 => timestamp,                  ; not before
  4 => timestamp                   ; not after
}
grant = {
  0 => path-pattern / entity-id,
  1 => [+ operation],
  ? 2 => [+ signal-id],
  ? 3 => {+ signal-id => [min: float, max: float]}
}
operation = &( read: 1, control: 2, configure: 3, administer: 5 )

; ---- 9 Persistence [E] ----
aps-file = {
  0 => "APS",
  1 => tstr,                       ; specification version
  2 => tstr,                       ; catalog version
  3 => [* descriptor],
  4 => [* catalog-entry],
  5 => [* log-record]
}
log-record = {
  0 => bstr .cbor aps-message,     ; exact bytes received or emitted
  1 => timestamp,                  ; t_ingest
  ? 2 => node-id                   ; logging node
}

; ---- 2.2 Catalog [E] ----
catalog-entry = {
  id: signal-id,
  cdc: "Measurement" / "MeasurementVector" / "Counter" / "State" / "Alarm" /
       "Limit" / "Estimate" / "Forecast" / "Opaque" / "Text",
  unit: unit-code,
  scope: "pack" / "module" / "cell" / "bms" / "converter" / "sensor" /
         "controller" / "site" / "system" / "node" / "any",
  status: "stable" / "provisional" / "deprecated",
  since: tstr,
  description: tstr,
  ? conformance: "L0" / "L0-if-exposed" / "L0-C",
  ? domain: [min: number, max: number],
  ? enum: tstr,
  ? restrictive: "min" / "max" / "zero",
  ? aggregation: "sum" / "mean" / "min" / "max" / "weighted-mean" / "count" /
                 "by-connection",
  ? "deprecated-by": signal-id,
  ? "maps-to": {* tstr => any}
}
```

---

## Anexo B. Binding `aibos.sync.v1` sobre JSON y HTTPS [P]

### B.1 Propósito

`aibos.sync.v1` es un formato JSON que envía lotes de registros desde un nodo hasta un repositorio. Es anterior a APS v1.0 y no transporta mensajes APS. Este anexo define cómo se traducen sus registros a APS.

Un lote declara el esquema, la corriente de datos (`readings`, `events`, `model-outputs` o `predictions`), el identificador del lote, la instancia y hasta 500 registros. El receptor responde con un resultado por registro: guardado, duplicado o rechazado. El emisor sólo avanza hasta el último registro anterior al primer rechazo que admite reintento.

### B.2 Sobre

Quien traduce emite mensajes propios, con su propia numeración.

| APS | Origen en JSON |
|---|---|
| `entity` | `device_id`, con clase `pack` |
| `source` | identidad de quien traduce |
| `origin` | `instance_id` |
| `t_capture` | `ts` en lecturas y estimaciones, `generated_at` en pronósticos; truncado a microsegundos |
| `uid` | `record_uid`, `output_uid` o `prediction_id` |
| sesión | `session_uid` |
| `seq` y `epoch` | los asigna quien traduce |
| reloj | `host-assigned` |
| dominio | `real` |

Un identificador UUID se convierte en sus 16 bytes. Un `instance_id` que no sea UUID se convierte en los primeros 16 bytes del SHA-256 de su texto UTF-8. Un `device_id` que no sea UUID puede repetirse entre instancias, por lo que se aplica la misma operación al texto formado por `instance_id`, un byte nulo y `device_id`. Un `prediction_id` que no sea UUID se trata como `instance_id`.

El `seq_no` de las lecturas se reinicia en cada sesión y las estimaciones no lo tienen. Por eso no se usa como `seq`.

### B.3 Lecturas

| JSON | Señal APS | Conversión |
|---|---|---|
| `voltage` | `aibos.pack.voltage.terminal` | ninguna |
| `current` | `aibos.pack.current` | signo normalizado según §2.5 |
| `remaining_capacity` | `aibos.pack.capacity.remaining` | ninguna, en Ah |
| `capacity_pct` | `aibos.pack.soc.reported` | dividir por 100 |
| `temperatures` | `aibos.pack.temperature.sensors` | índice en orden de informe |
| `temperatures` | `aibos.pack.temperature.max` | máximo de los elementos con valor |
| `cell_voltages` | `aibos.cell.voltage` | índice en orden de informe |
| `location` | `aibos.context.position.*`, `aibos.context.speed` | en un mensaje aparte |

1. **Signo.** El formato JSON conserva la convención de cada controlador de software. Quien traduce **DEBE** conocerla y normalizarla. Si no la conoce, **DEBE** marcar la corriente `invalid`.
2. **Estado de cada campo.** `valid` no agrega marcas. `stale` activa el bit 3. `unknown` se traduce a `null`. Si existe `observed_at`, el desfase es `observed_at` menos `ts`.
3. **Históricos.** Los registros con estado `historical` o de una sesión `legacy_import` usan la procedencia `imported`.
4. **Ausencias.** Una lista nula se traduce a `null`. Una lista vacía y los elementos nulos se conservan. Si ninguna temperatura tiene valor, el máximo es `null`.
5. **Posición.** La mide el teléfono y no el BMS. Se emite en un mensaje aparte sobre la misma entidad, cuya procedencia nombra al nodo. Su precisión corresponde a `aibos.context.position.accuracy`.
6. **Señales obligatorias.** El formato no transporta la química, la topología, los valores nominales, la habilitación de carga y descarga ni el estado de protección. Deben obtenerse por otra vía o figurar en `Announce` como no disponibles.

### B.4 Estimaciones y pronósticos

| JSON | APS |
|---|---|
| `soc_samples` | muestras de `aibos.estimate.soc`; su media es el valor central |
| `soh_samples` | muestras de `aibos.estimate.soh`; si es nulo, la señal se emite como `null` |
| `model_version` | nombre y versión del modelo, separados por el último espacio |
| `provenance` | huella de parámetros y supuestos de la procedencia `estimated` |
| `source_record_uid` | mensaje de entrada, si quien traduce conoce su numeración |
| `quality.confidence` | `low` activa `questionable`; `unusable` activa `invalid` |
| `based_on_ts` | origen de `aibos.forecast.soc` |
| `horizon[].t` | eje de instantes |
| `horizon[].soc_samples` | trayectorias; su media por instante es el valor central |

Las trayectorias se declaran no emparejadas, salvo que el productor garantice que cada posición corresponde a la misma trayectoria. Si el número de muestras cambia entre instantes, se escriben como muestras de la incertidumbre por instante. Si `model_version` no contiene espacios, el texto completo es el nombre y la versión es `"desconocida"`.

### B.5 Eventos

| JSON | APS |
|---|---|
| `alert.raised`, `alert.cleared` | evento `alarm-raised` o `alarm-cleared` en `vendor.<organización>.alert.<alert_id>` |
| `level` | severidad: `info` 1, `warning` 3, `critical` 5 |
| `probability`, `message` | probabilidad (6) y descripción (7) |
| `estimate_uid` | mensaje de entrada, si el traductor conoce su numeración |
| `thresholds.changed` | un evento `config-changed` por cada umbral que cambió, comparando con el estado anterior |
| `nameplate.changed` | `Announce` nuevo; los valores de origen `operator` llevan el bit `operator-declared` |
| `session.started`, `session.closed`, `session.interrupted` | delimitan el campo de sesión del sobre |

`t_capture` es `occurred_at` y `uid` es `event_uid`. El formato no indica el modelo que emitió una alerta. Si el traductor no puede obtenerlo de la estimación evaluada, **DEBE** usar el nombre `"desconocido"` en la procedencia. El contenido de `thresholds.changed` incluye sólo los valores fijados por el operador, por lo que un umbral que desaparece volvió a un valor por defecto que el traductor debe conocer; si no lo conoce, el valor se marca `invalid`.

### B.6 Limitaciones

1. El formato no transporta procedencia en las lecturas, calidad distinta de la antigüedad, firma, control ni `Descriptor`.
2. El formato no declara el dominio de ejecución. Los datos `sim` y `shadow` **NO DEBEN** enviarse por este binding.
3. El campo `state` de las estimaciones es una clasificación de la aplicación y no se traduce.
4. Los eventos de inventario, de conexiones y de parámetros de modelos no se traducen como eventos. Permanecen en el sistema de origen.
5. El formato no informa el estado de la sesión de transporte.

### B.7 Verificación contra el contrato de binding

Comparación con §10. «Traductor» es quien convierte los registros a APS.

| Exigencia de §10 | Resultado | Cómo se cumple |
|---|---|---|
| Delimitar y segmentar | Cumple | Cada registro es un objeto del lote. Un lote rechazado por tamaño se divide a la mitad. |
| Entregar los `Descriptor` | Por el traductor | El formato no los transporta. El traductor publica los suyos o usa telemetría autodescriptiva. |
| Conservar el orden | Cumple | Los registros se envían en orden local ascendente, por corriente y destino. |
| Impedir control que no sea `real` | Cumple | No transporta mensajes de control. |
| Informar el estado de la sesión | Por el emisor | Se deduce de las respuestas: con confirmaciones, establecida; con reintentos, degradada; sin respuesta o con credencial rechazada, caída. |
| Declarar lo que no representa | Cumple | §B.6. |
| No definir magnitudes propias | Por el traductor | Los campos se convierten a señales del catálogo. `state` no se traduce. |
| No rellenar valores ausentes | Cumple | Un valor desconocido se envía como nulo. |
| No ofrecer garantías de latencia | Cumple | No declara plazos. |
| No exponer detalles del enlace | Cumple | No envía tramas, registros ni direcciones. |
| Envío diferido y confirmación | Cumple | El servidor responde después de guardar. El emisor avanza sólo hasta el primer registro pendiente. |

Un registro rechazado de forma definitiva no detiene la corriente. El emisor **DEBE** conservarlo aparte e informarlo, para que la confirmación de los siguientes no oculte su falta.

La verificación compara este anexo con el contrato y con la documentación del formato. No reemplaza una prueba de interoperabilidad.

---

## Anexo C. Ejemplos

Lectura de una batería LFP de cuatro celdas en descarga, en notación de diagnóstico CBOR. Los datos son ficticios.

```
{
  0: 1,                                            / versión /
  1: {0: 1, 1: h'101112131415161718191a1b1c1d1e1f'}, / batería /
  3: h'000102030405060708090a0b0c0d0e0f',          / source /
  5: 1798632000000000,                             / 2026-12-30T12:00:00Z /
  7: {0: 5, 1: 50000},                             / instante asignado por el nodo, ±50 ms /
  8: 3,                                            / seq /
  10: [1, {0: {0: 4, 1: h'101112131415161718191a1b1c1d1e1f'}, 1: "jbd/1"}], / medido /
  11: 1,                                           / real /
  12: [13, {0: {
        "aibos.pack.voltage.terminal": [1, {0: 13.2}],
        "aibos.pack.current":          [1, {0: -5.5}],          / descarga /
        "aibos.pack.soc.reported":     [1, {0: 0.52, 1: 8, 2: -12000000}], / de hace 12 s /
        "aibos.cell.voltage":          [2, {0: [3.301, 3.299, null, 3.3]}] / un sensor sin valor /
  }}]
}
```

Estimación con muestras de igual peso y estado de salud supuesto. Se muestra sólo el cuerpo:

```
[13, {0: {
  "aibos.estimate.soc": [7, {
      0: 0.52,
      3: {0: "battery.n2", 1: "1.0.0", 2: h'1f773924bbc6'},
      4: {3: [0.505, 0.515, 0.52, 0.525, 0.535]}}],
  "aibos.estimate.soh": [7, {
      0: 1.0,
      3: {0: "battery.n2", 1: "1.0.0", 2: h'1f773924bbc6'},
      5: 2}]                                       / supuesto /
}}]
```

Consigna provisional: limitar la carga a 20 A durante diez minutos y volver a 0 A.

```
[5, {
  0: h'07070707070707070707070707070707',
  1: [{0: "aibos.pack.setpoint.charge_current.max",
       1: 20.0, 3: 1798632600000000, 4: 0.0}],
  2: 1798632600000000
}]
```

**Cambio de esquema.** En los vectores 02 y 03, los dos primeros campos son tensión y corriente. El vector 18 invierte el orden. El 19 enlaza ambos identificadores y el 20 transmite primero −5,5 A y después 13,2 V. El receptor recupera los mismos valores por señal en 03 y 20. Si recibe de nuevo 03, sigue usando el descriptor 02.

El archivo `test-vectors-v1.0.json` contiene 24 vectores válidos y 25 inválidos. El vector 12 es un archivo APS. Los demás son mensajes. Los casos n01 a n20 incumplen el esquema. Los casos n21 a n25 pasan el esquema y se rechazan por la regla indicada en `error_semantico`. Cada negativo se evalúa por separado, con los descriptores y definiciones privadas de los ejemplos válidos disponibles.

En el archivo compartido, cada vector incluye una descripción en inglés (`description`) y en español (`descripcion`). El campo `cbor` contiene los bytes en hexadecimal.

Los nueve casos adicionales de `escenarios` tienen estado previo. En los seis de `respaldo`, `efectivo` es el límite esperado al perder datos. Un respaldo nulo indica que no está configurado. Un límite efectivo nulo indica que el nodo debe declararse ausente. En los tres de `reintentos`, la orden 11 ya produjo el resultado 21 y las credenciales siguen vigentes. Cada caso parte de ese mismo estado. Sólo la retransmisión idéntica devuelve 21 y ninguno de los tres casos vuelve a ejecutar la orden.

En el directorio del paquete, `python3 verify.py` requiere `cryptography` y comprueba catálogo, reproducción, semántica de los ejemplos y escenarios. Para comprobar además la estructura con la gema `cddl`, ejecutar lo siguiente.

```sh
python3 verify.py --validador "cddl {esquema} validate {cbor}"
```

| Vector | Resultado | Contenido |
|---|---|---|
| `01-announce` | válido | Presentación de una batería L0. La química la declaró el operador; falta el número de celdas en paralelo. |
| `02-descriptor` | válido | Esquema del flujo de telemetría. |
| `03-telemetry` | válido | Lectura en descarga (corriente negativa). La tercera celda no entregó valor. |
| `04-telemetry-null` | válido | La corriente no se observó (null) y el SoC es una repetición de hace 12 s (stale). |
| `05-telemetry-self` | válido | Lectura autodescriptiva en carga. El equipo no tiene sensores de temperatura en las celdas. |
| `06-event` | válido | Activación de la protección por subtensión. |
| `07-estimate` | válido | SoC estimado con muestras de igual peso y SoH supuesto, no estimado. |
| `08-forecast` | válido | Pronóstico de SoC en tres pasos de 15 minutos con dos trayectorias por paso. |
| `09-sim` | válido | La misma lectura producida por un simulador. |
| `10-query` | válido | Solicitud de los mensajes 3 a 5. |
| `11-set-control` | válido | Consigna firmada: limitar la carga a 20 A durante diez minutos y volver a 0 A. |
| `12-file` | válido | Archivo autocontenido con dos mensajes y su Descriptor. |
| `13-system` | válido | Valores de un sistema de dos baterías en paralelo, calculados por el nodo. |
| `14-announce-attributes` | válido | Atributos de texto y definición de dos señales privadas. |
| `15-alert` | válido | Alerta de un modelo, con probabilidad 0.93. |
| `16-threshold` | válido | Un operador cambia el umbral de la alerta de 0.15 a 0.2. |
| `17-telemetry-self-null` | válido | La corriente no observada se representa con null. |
| `18-descriptor` | válido | El flujo pasa a informar la corriente antes de la tensión. |
| `19-schema-changed` | válido | El descriptor 18 sustituye al 02. Se usan los dos identificadores completos. |
| `20-telemetry` | válido | Las mismas magnitudes del vector 03, en el orden del descriptor 18. |
| `21-result` | válido | Resultado final de la orden 11, con su misma correlación. |
| `22-bulk` | válido | Respuesta final a la consulta 10 con las tres lecturas y su descriptor. |
| `23-command` | válido | Orden idempotente en simulación, con expiración y correlación. |
| `24-configure` | válido | La solicitud de escritura en simulación expira. El parámetro aplicado persiste. |
| `n01-sin-procedencia` | inválido | Falta la procedencia. |
| `n02-entero` | inválido | Tensión codificada como entero. |
| `n03-modelo` | inválido | Estimación sin modelo. |
| `n04-reversion` | inválido | Consigna sin valor de reversión. |
| `n05-senal` | inválido | Identificador de señal con mayúsculas. |
| `n06-clase` | inválido | La clase declarada no corresponde al valor. |
| `n07-calidad` | inválido | Bit de calidad no asignado. |
| `n08-ruta` | inválido | Tipo de segmento inexistente. |
| `n09-texto` | inválido | Número en una señal de texto. |
| `n10-announce-null` | inválido | Un atributo de Announce no admite null. |
| `n11-query` | inválido | Query sin correlación. |
| `n12-bulk` | inválido | Bulk sin correlación. |
| `n13-command` | inválido | Command sin correlación. |
| `n14-set-control` | inválido | SetControl sin correlación. |
| `n15-configure` | inválido | Configure sin correlación. |
| `n16-result` | inválido | Result sin correlación. |
| `n17-expiracion` | inválido | Configure sin expiración de la solicitud. |
| `n18-schema-incompleto` | inválido | Falta el identificador del descriptor anterior. |
| `n19-schema-alias` | inválido | El alias no sustituye al identificador completo. |
| `n20-schema-senal` | inválido | Un cambio de esquema no es un cambio de señal. |
| `n21-sin-cambio` | inválido | Ambos identificadores de descriptor son iguales. |
| `n22-catalogo` | inválido | El estado es válido como State, pero la corriente exige Measurement. |
| `n23-posicion` | inválido | El primer campo del descriptor 02 exige una medida y recibe un entero. |
| `n24-cardinalidad` | inválido | Falta la última posición del descriptor 02. |
| `n25-descriptor` | inválido | El descriptor asigna la clase State a la corriente. |

---

## Anexo D. Cambios respecto de v0

| Tema | v0 | v1.0 |
|---|---|---|
| Estabilidad | sin distinción | partes estables y provisionales |
| Tiempo | milisegundos | microsegundos |
| Instante de recepción | en el sobre | en la entrada del registro |
| Numeración | sólo `seq` | `seq` y `epoch`; el reenvío conserva el mensaje |
| `origin` | reservado para nodos en malla | productor original de un dato traducido |
| Identificador del `Descriptor` | exclusiones ambiguas; incluía la entidad | SHA-256 de los campos y de la versión del catálogo |
| Valores ausentes | máscara de presencia | `null` en su posición |
| Clase de los valores | implícita en eventos y mapas | declarada en el valor |
| Telemetría autodescriptiva | mencionada, sin estructura | mensaje 13 |
| Incertidumbre | varianza, intervalo y cuantiles | agrega muestras y trayectorias |
| Estimación supuesta | sin distinción | campo de base |
| Límites | varios valores posibles | un solo valor |
| Calidad, bit 2 | `substituted` | `operator-declared` |
| Procedencia | seis tipos | agrega `imported` |
| Conformidad | L3 exigía L2 | L2 y L3 independientes |
| L0 incompleto | sin tratamiento | faltantes declarados en `Announce` |
| Consignas y acciones | sin señales ni registro | definidas en el catálogo |
| Valor más restrictivo | sin definición | atributo por señal |
| Umbrales de protección | permitidos con autorización especial | excluidos |
| Firma y testigo | sin estructura | `COSE_Sign1` con Ed25519 |
| Química «otra» | código 254 | código 10 |
| Codificación compacta | esbozada | diferida |
| Niveles de sistema y sitio | identidades sin señales | señales propias y reglas de agregación |
| Administración del catálogo | sin definir | administrador, propuesta, evaluación y versiones |
| Texto | sin clase | clase `Text` |
| Alertas y umbrales | sin tratamiento | eventos con probabilidad y autor |
| Contador del dispositivo | mencionado | señal propia y reglas de reinicio |
| Señales retiradas | — | tiempo restante pronosticado y ascenso acumulado |

---

## Anexo E. Diferido a versiones 1.x

| N.º | Tema | Motivo del diferimiento |
|---|---|---|
| 1 | Contraste del catálogo con SunSpec e IEC 61850-7-420, y correspondencias en `maps-to` | Requiere las fuentes primarias. Es condición para declarar estables las señales. |
| 2 | Perfiles de equipos concretos, publicados como `Descriptor` | Requiere comprobar cada equipo, incluido el signo de la corriente. |
| 3 | Suite de conformidad ejecutable | Requiere una primera implementación. |
| 4 | Binding que transporte mensajes APS nativos | Requiere medir tamaños y cadencias en enlaces reales. |
| 5 | Codificación compacta y diferencial | Depende de las mediciones del punto 4. |
| 6 | Gestión de claves y revocación de testigos | Depende del modelo de organizaciones y usuarios de cada despliegue. |
| 7 | Agregación de límites, consignas y estimaciones de un sistema | Requiere conocer cómo se reparte la corriente y cómo se correlacionan las incertidumbres. |
| 8 | Covarianza entre estimaciones y pronóstico del tiempo hasta un umbral | Los modelos del prototipo no entregan estos datos. |
| 9 | Políticas de control condicionales | Requiere validar antes el control con ventanas fijas. |
| 10 | Comunicación entre nodos y nivel L4 | Falta decidir el transporte entre nodos. |
| 11 | Escritura de umbrales de protección según el nivel de autorización del usuario | Requiere definir esos niveles, el punto 6 y la validación del control en equipos. |

---

## Anexo F. Referencias normativas

- **RFC 8949**, *Concise Binary Object Representation (CBOR)*.
- **RFC 8610**, *Concise Data Definition Language (CDDL)*.
- **RFC 9052**, *CBOR Object Signing and Encryption (COSE): Structures and Process*.
- **RFC 9864**, *Fully-Specified Algorithms for JOSE and COSE*.
- **RFC 8032**, *Edwards-Curve Digital Signature Algorithm (EdDSA)*.
- **FIPS 180-4**, *Secure Hash Standard*.
- **WGS 84**, *World Geodetic System 1984*.
