# APS — AIBOS Protocol Semantic
## Specification v1.0

**English** · [Español](../es/APS_v1.0.md) · [Repository guide](../README.md)

**Status** — Public draft for review at [alges/aibos_protocol](https://github.com/alges/aibos_protocol). The final standard has not been released.

**Date** — 30 December 2026

**Standards administrator** — Laboratorio ALGES, Advanced Mining Technology Center (AMTC), Universidad de Chile

**Origin** — AIBOS project

**Supersedes** — APS v0, a non-normative working draft

This English edition translates the Spanish draft. The text is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with attribution to Laboratorio ALGES. The CDDL schema, including its reproduction in Annex A, the catalog, the test vectors and the verifier are licensed under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).

| File | Contents |
|---|---|
| [APS_v1.0.md](APS_v1.0.md) | This specification |
| [aps-v1.0.cddl](../aps-v1.0.cddl) | Normative schema, reproduced in Annex A |
| [catalog-v1.0.json](../catalog-v1.0.json) | Machine-readable signals, enumerations and actions |
| [test-vectors-v1.0.json](../test-vectors-v1.0.json) | Valid and invalid vectors and scenarios with prior state |
| [verify.py](../verify.py) | Vector generator and verifier |
| [LICENSE.md](../LICENSE.md) | Component licenses, attribution and links to the full terms |

---

## 0. Preamble

### 0.1 Scope

APS is a common language for producing and consuming battery system data across manufacturers, physical media and link protocols. It is intended for manufacturers of batteries and battery management systems (BMSs), integrators and developers of monitoring, estimation and control applications.

This specification defines the following.

- An **information model** covering quantities, names, units and sign conventions.
- A **message model** covering the common envelope and message types.
- **Quality**, **time** and **provenance** rules for each data item.
- Message **encoding** and file format.
- The **contract** each transport binding must meet.
- **Conformance levels**.

### 0.2 Out of scope

1. Battery protection. All protection functions remain in the device (§1.2).
2. Writing protection thresholds (§6.5).
3. Device-specific profiles and mappings to other information models. These are planned for 1.x releases (Annex E).
4. Mesh communication between nodes.
5. Key issuance, distribution and revocation.
6. Entities other than batteries and associated equipment, such as loads, generators, charging stations and missions. These depend on the application and have not been compared across use cases.
7. Recommendations and derived states such as “end of discharge” or “end of life”. Applications define their own criteria and thresholds and **MAY** convey these results in the `vendor.` namespace.

### 0.3 Conventions

**MUST** and **MUST NOT** express absolute requirements for conformance. **SHOULD** and **SHOULD NOT** allow justified exceptions. **MAY** denotes an option.

The CDDL schema [RFC 8610] in Annex A is normative. The schema determines message structure and the text determines meaning. Numbers in parentheses following field names are schema keys.

### 0.4 Stability

Each section and catalog entry has a stability designation.

| Mark | Meaning |
|---|---|
| **[E] Stable** | No incompatible changes in any 1.x release. |
| **[P] Provisional** | Defined for use and testing. May change in a 1.x release with an entry in the change log. |

The three planes, envelope, data classes, quality, time, provenance, encoding and persistence are stable. The entire signal and enumeration catalog, control, converter output, security and Annex B are provisional.

Control, converter output and security have yet to be implemented and tested on equipment. The signals, including the L0 set, have yet to be compared with industry information models such as SunSpec and IEC 61850-7-420. The catalog structure, units and sign rules are stable. Signal names and definitions may change until that comparison is complete.

An implementation that relies on a provisional part **MUST** identify the exact specification version it implements.

### 0.5 Deployment assumptions

Each owner controls their APS instance. Independent instances exchange data without a central service. Participants may share no infrastructure, and each file must be interpretable on its own (§9.3).

---

## 1. Architecture [E]

### 1.1 The three planes

| Plane | Contents | Sections |
|---|---|---|
| **Information model** | Identity, signals, data classes, quality, units | §2 |
| **Message model** | Envelope, messages, time, provenance, control, security | §§3–7 |
| **Bindings** | Encoding, persistence and transport | §§8–10 |

A plane **MUST NOT** depend on properties of the plane that carries it. In particular, the information model **MUST NOT** include elements dictated by transport constraints such as frame size or polling requirements.

### 1.2 Supervision invariant

> Battery system protection functions **MUST NOT** depend on timely delivery of an APS message.

APS guarantees neither latency nor delivery. Three rules follow.

1. Protection always resides in the device.
2. Each setpoint carries an end time and a fallback value (§6.2).
3. The device's own limits take precedence over every message.

### 1.3 Roles

| Role | Definition |
|---|---|
| **Device** | Data source or destination, such as a BMS, converter, sensor or controller. |
| **Node** | Aggregates devices, translates their protocols to APS and maintains the log. |
| **Repository** | Receives and stores messages from one or more nodes. |
| **Application** | Produces or consumes messages through a node or repository. |

Devices and applications connect to a node in a star topology. A node **MAY** forward its messages to one or more repositories. Direct communication between nodes is reserved for future use.

### 1.4 Relationship to programming interfaces

An application programming interface (API) is software that provides operations. APS defines the content exchanged by those operations, including the meaning of each data item and the structure of each order.

| Interface | Connects | Role of APS |
|---|---|---|
| Low-level | Devices to a node through software drivers | Representation of translated device data and incoming orders |
| High-level | Applications to a node or repository | Representation of queried data and requested orders |

Functions, endpoints and driver configuration lie outside APS. An API conforms to APS when the data and orders it exchanges meet this specification.

---

## 2. Information model

### 2.1 Identity [E]

An entity has a physical identity and, when known, a position in the installation.

**Identity (`entity-id`).** The identity follows the entity throughout its lifetime. It comprises a class (0), an opaque identifier of 8 to 32 bytes (1) and an optional human-readable label (2).

1. The identifier **MUST** survive relocation, reinstallation and changes of function.
2. It **MUST NOT** be derived from mutable attributes such as an assigned name or network address.
3. It **SHOULD** be derived from a stable manufacturer identifier. If none exists, the identifier **MUST** be generated once and retained. The recommended length is 16 bytes.
4. Two identities are equal if their class and identifier match. The label does not participate in comparison.

**Position (`path`).** A path describes the current location and function of an entity. Segment types alternate with identifiers.

```
/site/casa/system/kit1/pack/0
```

Allowed types are `realm`, `site`, `system`, `pack`, `module`, `cell`, `bms`, `converter`, `sensor` and `controller`. In patterns, `*` replaces one identifier and `**` replaces the rest of the path.

**Lookup.** A conforming store **MUST** support lookup by identity. If it receives paths, it **MUST** also support lookup by path.

**Multiple producers [P].** Two producers may observe the same battery under different identities. Declare the association using `entity-link` in `Announce` (7), indicating whether it relies on a strong identifier, an operator declaration or inference. The association **MUST NOT** be used to merge the producers' time series.

### 2.2 Signal catalog [E]

Each quantity has a lowercase text identifier made of dot-separated segments, up to 128 characters in total. This specification owns the `aibos.` namespace. Manufacturer-specific signals **MUST** use `vendor.<manufacturer>.`.

Each entry declares an identifier, data class, canonical unit, scope, status, version introduced and description. Where applicable, it also declares a conformance set, domain, enumeration, restrictive direction (§6.3) and aggregation operation (§2.7).

The following rules govern catalog evolution.

1. The meaning, class, unit, sign and cardinality of a stable signal **MUST NOT** change.
2. If any such attribute needs to change, create a new identifier and mark the old entry `deprecated`, naming its successor in `deprecated-by`.
3. Minor releases **MAY** add signals and enumeration codes.
4. A receiver encountering an unknown signal, key or code **MUST** retain it without interpretation and **MUST** process the rest of the message.

Rule 4 excludes control messages. A device **MUST** reject an unrecognized setpoint, argument or action.

**Signals outside the catalog.** A sender using `vendor.` signals **MUST** supply their definitions in `Announce` (8), using the same structure as a catalog entry. The definition provides the unit and meaning.

#### 2.2.1 Administration

**Laboratorio ALGES, Advanced Mining Technology Center (AMTC), Universidad de Chile** administers the standard and catalog. It approves changes, publishes releases and maintains the change log. Only the administrator creates `aibos.` identifiers.

**Proposals.** Any person or organization may propose a signal, code, action or change in the [standard's repository](https://github.com/alges/aibos_protocol), where decisions are also published. Each proposal **MUST** include the following.

1. Suggested identifier, class, unit, scope and description.
2. The need addressed and at least one device or application that uses the quantity.
3. Correspondence with other information models, if known.
4. Existing signals considered and why they are insufficient.

**Evaluation.** The administrator checks for existing names for the same quantity, unambiguous definitions, independence from manufacturers and transports, and compliance with class, unit and sign rules. The administrator publishes each decision and its rationale in the repository.

**Promotion to stable.** New signals start as provisional. A signal may become stable after comparison with other industry information models and testing on at least two types of equipment.

**Versions.** The catalog has its own two-part version. The second number increases when adding entries or modifying a provisional entry. The first increases when removing a stable entry. Published versions are immutable. Each specification identifies the catalog version published with it.

**Manufacturer namespace.** The `<manufacturer>` segment identifies the organization defining a signal. The organization **SHOULD** register the segment with the administrator to avoid collisions. Registration does not imply conformance.

### 2.3 Data classes [E]

| No. | Class | Value (0) | Class-specific fields |
|---|---|---|---|
| 1 | `Measurement` | Number | — |
| 2 | `MeasurementVector` | Array of numbers or `null` elements | Per-element quality (3), indices (4) |
| 3 | `Counter` | Nonnegative integer | Counter epoch (3) |
| 4 | `State` | Code from 0 to 255 | — |
| 5 | `Alarm` | True when active | Severity (3), cause (4), latching (5), probability (6), description (7) |
| 6 | `Limit` | Number | Source of limit (3) |
| 7 | `Estimate` | Number | Model (3), uncertainty (4), basis (5) |
| 8 | `Forecast` | Array of numbers | Model (3), origin (4), time axis (5), uncertainty (6), trajectories (7) |
| 9 | `Opaque` | Bytes | Content type (3) |
| 10 | `Text` | Text of 1 to 256 bytes | — |

All classes share two optional fields, quality (1) and observation offset (2). The offset is the observation time minus `t_capture` in microseconds. It is negative for observations made before capture.

**Numbers.** Each numeric measurement, limit, estimate or forecast value **MUST** use floating-point encoding, even for an integral value. Senders **MUST NOT** emit NaN, infinities or negative zero.

**Declared class.** In `Telemetry`, the `Descriptor` fixes each value's class. A `typed-value` field uses `[class, value]`. The class of each `Descriptor` field and each typed value **MUST** match the signal's catalog entry or private definition. The receiver **MUST** check this when the definition is known and apply §2.2 when it is unknown. Untagged forms, such as setpoints in §6.2, follow their own rules.

#### 2.3.1 Vectors

1. Vector elements **MUST** share a quantity and location. Cell, transistor and ambient temperatures are separate signals.
2. A vector's `Descriptor` **MUST** specify whether the index denotes physical position, device reporting order or logical identifier.
3. Reporting order **MUST NOT** be declared as physical position without verification.
4. `aibos.pack.temperature.sensors` covers sensors of unknown location. It **MUST NOT** be used when the location is known.

#### 2.3.2 Counters

A counter is monotonic within an epoch. Its epoch (3) **MUST** increase on reset or replacement. Consumers **MUST NOT** compute differences across epochs. See §4.4 for the device time counter.

#### 2.3.3 Alarms

Severity ranges from 1 to 5, corresponding to informational, minor, warning, major and critical. A latched alarm remains active until acknowledged, even after its cause clears.

Provenance distinguishes a device alarm (`measured`) from one generated by model analysis (`estimated`). If the model computes the probability of the condition, field (6) carries it. The description (7) is informational and **MUST NOT** drive automated decisions.

#### 2.3.4 Limits

A limit specifies an admissible operating condition and identifies its source as the device (1), configuration (2) or a node calculation (3). A setpoint expresses a request using a separate signal (§6.2).

#### 2.3.5 Estimates

An estimate is a model output and **MUST** identify the model by name and version. It **SHOULD** include a fingerprint of the model parameters.

1. The value (0) is the mean of the estimated distribution. For a point estimate alone, use that point and omit uncertainty.
2. The basis (5) distinguishes estimated (1) from assumed (2). State of health held at its initial value **MUST** be declared assumed.
3. Uncertainty has four forms that **MAY** be combined, namely variance (0), an interval with its probability (1), quantiles (2) and equally weighted samples (3).
4. Samples are realizations of the estimated distribution. Unequally weighted samples **MUST** be resampled before transmission.
5. An emitter **MUST NOT** represent a point value as identical samples. This would imply unwarranted certainty.
6. An emitter **MUST NOT** report uncertainty that the model did not compute.
7. Omitted uncertainty is unknown. It **MUST NOT** be interpreted as zero uncertainty.

An estimate **MUST NOT** use the identifier of a measured or device-reported signal. For example, `aibos.pack.soc.reported` carries the BMS reading and `aibos.estimate.soc` carries the model output.

#### 2.3.6 Forecasts

A forecast contains one central value per time point. The axis is either a constant step or an increasing list of timestamps. For a constant step, zero-based element *i* corresponds to origin + (*i* + 1) × step.

Per-time uncertainty (6) and trajectories (7) are optional. When present, they **MUST** have one entry per time point. The trajectory matrix is indexed by time point and then sample. Field (0) of the ensemble is true only when each column tracks one trajectory across all time points. Consumers **MUST NOT** compute path-dependent quantities such as time to a threshold from unpaired trajectories.

#### 2.3.7 Opaque content

`Opaque` carries unmodeled content and its type. It **MUST NOT** carry a quantity already in the catalog or an order addressed to a device.

#### 2.3.8 Text

`Text` represents nonnumeric attributes such as firmware versions. It **MUST NOT** represent a numeric quantity or an enumerated state. Senders **SHOULD** declare it in `Announce` and avoid repeating it in telemetry.

### 2.4 Quality and absence [E]

Quality is a bit set. Omission denotes a valid value with no flags.

| Bit | Name | Set when |
|---|---|---|
| 0 | `invalid` | The value cannot be used |
| 1 | `questionable` | The value can be used with reservations |
| 2 | `operator-declared` | A person supplied the value instead of the device |
| 3 | `stale` | A previous value has not been refreshed |
| 4 | `out-of-range` | The value lies outside the declared domain |
| 5 | `sensor-fault` | The device reported a sensor fault |
| 6 | `schema-uncertain` | The match between schema and device is unconfirmed |

**Age.** A sender **MUST** set `stale` when a value is older than the maximum declared in its `Descriptor` field (11). The default maximum is three times the field's reporting interval or, if absent, three times the stream interval. Without either interval, the sender **MUST** report the offset of every repeated value.

**Absence.** An unknown value **MUST NOT** be replaced with zero or a plausible value.

| Situation | Representation |
|---|---|
| The stream does not provide the signal | Signal omitted from the `Descriptor` |
| Signal unobserved in this reading | `null` in place of the value |
| Device has no sensors of that type | Empty vector |
| One sensor in a vector provided no value | `null` at its position |
| Device reported an unrecognized state | Code 255 |

**Partial defects.** A receiver **MUST** deliver the valid parts of a message even if other parts are invalid. Exceptions are control messages, which are accepted or rejected as a whole, and messages that violate the envelope schema.

### 2.5 Units and sign [E]

The catalog declares a canonical unit for each signal.

| Quantity | Unit | Quantity | Unit |
|---|---|---|---|
| Voltage | V | Resistance | Ω (`Ohm`) |
| Current | A | Fraction (SoC, SoH) | 1 |
| Temperature | °C (`Cel`) | Angle | ° (`deg`) |
| Charge | Ah | Distance | m |
| Power | W | Speed | m/s (`m_s`) |

1. Every value in an APS message **MUST** use the canonical unit. The node performs the conversion when it receives the source data.
2. The `Descriptor` preserves the source unit and the applied transformation, canonical = original × scale + offset. This information supports traceability. Consumers **MUST NOT** apply it again.
3. State of charge and state of health are fractions. State of health **MAY** exceed 1.
4. Coordinates use WGS84 in decimal degrees.

> **Current is positive when the battery charges and negative when it discharges.**

Power follows the same convention. The producer **MUST** normalize the sign and the consumer **MUST NOT** correct it. The sign **MUST** be verified with real current in both directions for each device type. Reversed signs produce plausible data and incorrect models.

### 2.6 Signals

#### 2.6.1 L0 set — required [P]

| Signal | Class | Unit | Meaning |
| --- | --- | --- | --- |
| `aibos.pack.voltage.terminal` | Measurement | V | Voltage at the battery terminals |
| `aibos.pack.current` | Measurement | A | Battery current, positive while charging |
| `aibos.pack.temperature.max` | Measurement | °C | Highest temperature among battery sensors |
| `aibos.pack.capacity.nominal` | Measurement | Ah | Declared nominal capacity |
| `aibos.pack.voltage.nominal` | Measurement | V | Declared nominal voltage |
| `aibos.pack.chemistry` | State | 1 | Cell chemistry (`chemistry`) |
| `aibos.pack.topology.series_count` | Counter | 1 | Cell groups in series |
| `aibos.pack.topology.parallel_count` | Counter | 1 | Parallel cells per group |
| `aibos.pack.charge_enabled` | State | 1 | Device currently permits charging (`enable`) |
| `aibos.pack.discharge_enabled` | State | 1 | Device currently permits discharging (`enable`) |
| `aibos.pack.protection_state` | State | 1 | Device protection status (`protection_state`) |

#### 2.6.2 L0 set — required if provided by the device [P]

| Signal | Class | Unit | Meaning |
| --- | --- | --- | --- |
| `aibos.pack.soc.reported` | Measurement | 1 | Device-reported state of charge |
| `aibos.pack.soh.reported` | Measurement | 1 | Device-reported state of health |
| `aibos.pack.capacity.remaining` | Measurement | Ah | Device-reported remaining charge |
| `aibos.cell.voltage` | MeasurementVector | V | Voltage of each cell group |
| `aibos.cell.temperature` | MeasurementVector | °C | Temperature measured on the cells |

`aibos.pack.temperature.max` **MAY** be computed by the node from battery sensor readings. The counts in `aibos.pack.topology.series_count` and `aibos.pack.topology.parallel_count` refer to the entire battery identified by the envelope.

**Incomplete sets.** Many devices omit chemistry, topology or nominal ratings.

1. An operator **MAY** declare them. Each such value **MUST** carry the `operator-declared` flag.
2. Required signals that remain unknown **MUST** be listed in `Announce` (5).
3. A sender **MUST NOT** infer an unknown value from other data and present it as declared.
4. A battery with unknown required signals **MUST NOT** participate in converter output (§6.6).

#### 2.6.3 L0-C set — converter interface [P]

| Signal | Class | Unit | Meaning | Most restrictive |
| --- | --- | --- | --- | --- |
| `aibos.pack.limit.charge_voltage.max` | Limit | V | Maximum permissible charging voltage | `min` |
| `aibos.pack.limit.discharge_voltage.min` | Limit | V | Minimum permissible discharge voltage | `max` |
| `aibos.pack.limit.charge_current.max` | Limit | A | Maximum permissible charging current magnitude | `min` |
| `aibos.pack.limit.discharge_current.max` | Limit | A | Maximum permissible discharge current magnitude | `min` |
| `aibos.pack.request.charge_enable` | State | 1 | Battery accepts charging (`enable`) | — |
| `aibos.pack.request.discharge_enable` | State | 1 | Battery allows discharging (`enable`) | — |
| `aibos.pack.request.charge_priority` | State | 1 | Charging priority requested by the battery (`charge_priority`) | — |
| `aibos.pack.request.full_charge` | State | 1 | Battery requests a full charge (`flag`) | — |
| `aibos.converter.link.state` | State | 1 | Converter link state (`link_state`) | — |

Section 6.6 governs the values in this set.

#### 2.6.4 Setpoints [P]

| Signal | Class | Unit | Meaning | Most restrictive |
| --- | --- | --- | --- | --- |
| `aibos.pack.setpoint.charge_current.max` | Measurement | A | Maximum charging current magnitude | `min` |
| `aibos.pack.setpoint.discharge_current.max` | Measurement | A | Maximum discharge current magnitude | `min` |
| `aibos.pack.setpoint.charge_voltage.max` | Measurement | V | Maximum charging voltage | `min` |
| `aibos.pack.setpoint.discharge_voltage.min` | Measurement | V | Minimum discharge voltage | `max` |
| `aibos.pack.setpoint.power` | Measurement | W | Battery power, positive while charging | `zero` |
| `aibos.pack.setpoint.charge_enable` | State | 1 | Allow charging (`flag`) | `min` |
| `aibos.pack.setpoint.discharge_enable` | State | 1 | Allow discharging (`flag`) | `min` |

#### 2.6.5 Estimates and forecasts [P]

| Signal | Class | Unit | Meaning |
| --- | --- | --- | --- |
| `aibos.estimate.soc` | Estimate | 1 | Estimated state of charge |
| `aibos.estimate.soh` | Estimate | 1 | Estimated state of health as a fraction of nominal capacity |
| `aibos.estimate.capacity` | Estimate | Ah | Estimated total capacity |
| `aibos.estimate.internal_resistance` | Estimate | Ω | Estimated internal resistance |
| `aibos.estimate.cycles.equivalent` | Estimate | 1 | Equivalent full cycles |
| `aibos.forecast.soc` | Forecast | 1 | Future state of charge |

#### 2.6.6 Other battery and context signals [P]

| Signal | Class | Unit | Meaning |
| --- | --- | --- | --- |
| `aibos.pack.cycles.reported` | Counter | 1 | Device-reported cycle count |
| `aibos.pack.temperature.sensors` | MeasurementVector | °C | Temperatures from sensors of unknown location |
| `aibos.pack.balancing.active` | State | 1 | BMS is balancing at least one cell group (`flag`) |
| `aibos.cell.balancing` | MeasurementVector | 1 | Balancing by cell group (1 active, 0 inactive) |
| `aibos.pack.manufacture.date` | Text | 1 | Battery manufacture date |
| `aibos.pack.bms.firmware_version` | Text | 1 | Firmware version of the BMS controlling the battery |
| `aibos.context.position.latitude` | Measurement | ° | WGS84 latitude |
| `aibos.context.position.longitude` | Measurement | ° | WGS84 longitude |
| `aibos.context.position.altitude` | Measurement | m | WGS84 ellipsoidal altitude |
| `aibos.context.position.accuracy` | Measurement | m | Horizontal accuracy radius reported by the receiver |
| `aibos.context.position.hdop` | Measurement | 1 | Horizontal dilution of precision |
| `aibos.context.position.satellites` | Counter | 1 | Satellites used in the position fix |
| `aibos.context.speed` | Measurement | m/s | Ground speed |
| `aibos.context.heading` | Measurement | ° | Heading clockwise from true north |
| `aibos.context.distance.cumulative` | Counter | m | Cumulative distance |
| `aibos.context.temperature.ambient` | Measurement | °C | Ambient temperature |
| `aibos.context.device.uptime` | Counter | µs | Time since device startup |

**Manufacturing data.** Use `YYYY-MM-DD`, `YYYY-MM` or `YYYY` according to the available precision. A null or impossible date such as `0000-00-00` **MUST** be treated as unknown. Preserve the firmware version as reported, without converting it to a number. A driver-populated field that the driver never read is unknown. A firmware change **MUST** generate a `config-changed` event because it can affect decoding.

**Balancing.** The battery signal indicates whether any group is balancing. The vector identifies the groups using the same indices as `aibos.cell.voltage`.

The position of a fixed entity **SHOULD** be declared once in `Announce`. Position can reveal a person's whereabouts. A service providing position **SHOULD** require authentication and **SHOULD NOT** include it in a response unless explicitly requested.

#### 2.6.7 Modules, systems and sites [P]

| Signal | Class | Unit | Meaning | Aggregation |
| --- | --- | --- | --- | --- |
| `aibos.module.voltage` | Measurement | V | Module voltage | sum |
| `aibos.module.temperature.max` | Measurement | °C | Highest temperature among module sensors | max |
| `aibos.system.topology.connection` | State | 1 | Electrical connection between system batteries (`system_connection`) | — |
| `aibos.system.voltage.terminal` | Measurement | V | Voltage at the system terminals | by-connection |
| `aibos.system.current` | Measurement | A | System current, positive while charging | by-connection |
| `aibos.system.power` | Measurement | W | System power, positive while charging | sum |
| `aibos.system.temperature.max` | Measurement | °C | Highest battery temperature in the system | max |
| `aibos.system.capacity.nominal` | Measurement | Ah | Nominal system capacity | by-connection |
| `aibos.system.energy.nominal` | Measurement | Wh | Nominal system energy | sum |
| `aibos.system.soc.reported` | Measurement | 1 | System state of charge weighted by nominal energy | weighted-mean |
| `aibos.system.soc.reported.min` | Measurement | 1 | Lowest battery state of charge in the system | min |
| `aibos.system.batteries.total` | Measurement | 1 | Total batteries in the system | count |
| `aibos.system.batteries.reporting` | Measurement | 1 | System batteries with current data | count |
| `aibos.site.power` | Measurement | W | Power of site batteries, positive while charging | sum |
| `aibos.site.temperature.max` | Measurement | °C | Highest battery temperature at the site | max |
| `aibos.site.energy.nominal` | Measurement | Wh | Nominal energy of site batteries | sum |
| `aibos.site.soc.reported` | Measurement | 1 | Site state of charge weighted by nominal energy | weighted-mean |
| `aibos.site.soc.reported.min` | Measurement | 1 | Lowest battery state of charge at the site | min |
| `aibos.site.batteries.total` | Measurement | 1 | Total batteries at the site | count |
| `aibos.site.batteries.reporting` | Measurement | 1 | Site batteries with current data | count |

Capacity, energy and state of charge follow the battery signal definitions. The counts are measurements because they can decrease. Section 2.7 defines the calculations.

#### 2.6.8 Enumerations

| Enumeration | Status | Codes |
| --- | --- | --- |
| `chemistry` | [P] | 1 LFP, 2 NMC, 3 NCA, 4 LTO, 5 LCO, 6 LMO, 7 lead-acid, 8 nickel, 9 sodium, 10 other, 255 unknown |
| `enable` | [P] | 0 disallowed, 1 allowed, 2 allowed with restrictions, 255 unknown |
| `protection_state` | [P] | 0 normal, 1 warning, 2 overvoltage, 3 undervoltage, 4 charging overcurrent, 5 discharge overcurrent, 6 overtemperature, 7 undertemperature, 8 short circuit, 9 imbalance, 10 internal fault, 11 multiple active protections, 255 unknown |
| `charge_priority` | [P] | 0 normal, 1 recommended, 2 forced, 255 unknown |
| `link_state` | [P] | 0 disconnected, 1 connected, 2 degraded, 3 fault, 255 unknown |
| `flag` | [P] | 0 no, 1 yes, 255 unknown |
| `system_connection` | [P] | 1 parallel, 2 series, 3 mixed, 255 unknown |

Code 255 means “unknown” in every signal enumeration. Codes 240 through 254 are available for private use and **MUST NOT** be sent to third parties. All other unassigned codes are reserved.

### 2.7 Aggregation across levels [P]

A **system** is a set of electrically interconnected batteries. A **site** comprises batteries managed at one location, whether electrically connected or not. A site therefore has power and energy but no voltage or current of its own.

**Measurement and calculation.** A system quantity measured by equipment has `measured` provenance. A node deriving that quantity from batteries uses `aggregated`. The two values are emitted in separate messages and **MUST NOT** be combined.

**Calculation.** For each of *n* batteries, let *V*, *I*, *C* and *SoC* denote voltage, current, nominal capacity and reported state of charge. Let *E* be nominal capacity times nominal voltage for that battery.

| Quantity | Parallel | Series |
|---|---|---|
| Voltage | Mean of *V* | Sum of *V* |
| Current | Sum of *I* | Mean of *I* |
| Nominal capacity | Sum of *C* | Minimum of *C* |
| Power | Sum of products *V* × *I* | Sum of products *V* × *I* |
| Nominal energy | Sum of *E* | Sum of *E* |
| State of charge | Sum of products *SoC* × *E*, divided by sum of *E* | Same |
| Maximum temperature | Maximum | Maximum |

Module voltage is the sum of the voltages of its series-connected cell groups.

1. **Connection.** Compute system voltage, current and capacity only for parallel or series connections. The operator declares the connection in `Announce` (3). If mixed or unknown, these quantities **MUST** be measured or omitted.
2. **Batteries.** Provenance **MUST** list the batteries included in the calculation, including for sites with multiple systems. Count each battery once even when several producers observe it.
3. **Freshness.** Values flagged `invalid` or `stale` and batteries with no data **MUST NOT** enter the calculation. Compute battery power using voltage and current from the same reading.
4. **Incomplete calculation.** If any battery lacks a value, the result **MUST** carry `questionable`. Missing values can understate a total or hide the highest value. If all values are missing, the result is `null`.
5. **Counts.** The total comes from system or site configuration. The number of batteries with current data **SHOULD** accompany the other aggregates.
6. **Domain.** Real and simulated batteries **MUST NOT** be aggregated together.
7. **Spread.** Weighted state of charge can hide a depleted battery. It **SHOULD** be reported alongside the lowest state of charge.
8. **Limits.** Version 1.0 leaves aggregation of limits, setpoints and estimates undefined. A node **MUST NOT** derive system limits by summing battery limits because current may split unevenly.

---

## 3. Message model

### 3.1 Envelope [E]

Every message travels in an envelope.

| Key | Field | Required | Meaning |
|---|---|---|---|
| 0 | Version | Yes | Major protocol version, 1 |
| 1 | `entity` | Yes | Entity the message concerns, or the target of an order or query |
| 2 | `path` | No | Entity position |
| 3 | `source` | Yes | Participant issuing and numbering the message |
| 4 | `origin` | No | Original producer when `source` translated from another format |
| 5 | `t_capture` | Yes | Observation time, otherwise time of emission |
| 7 | Clock | Yes | Clock quality for `t_capture` (§4.2) |
| 8 | `seq` | Yes | Sequence number |
| 9 | `correlation` | Conditional | 16-byte identifier linking a request to its responses |
| 10 | Provenance | Yes | Origin of the data (§5.1) |
| 11 | Domain | Yes | Real, simulation or shadow (§5.2) |
| 12 | Body | Yes | Message |
| 13 | Session | No | Acquisition session |
| 14 | `epoch` | No | Numbering epoch, defaults to 0 |
| 15 | Token | No | Capability token (§7.2) [P] |
| 16 | `uid` | No | Record key in the source system |

Key 6 is reserved. Receipt time belongs in the log (§9.2) so the original message bytes remain intact.

**Correlation.** Key 9 is required in `Command`, `SetControl`, `Configure`, `Result`, `Query` and `Bulk` and optional elsewhere. The sender **MUST** assign a distinct correlation identifier to each new request for the same entity. When a request carries a correlation identifier, every response, including each part of a `Bulk` response, **MUST** copy all 16 bytes. A retransmission preserves the entire message. If a required identifier is missing or its length is incorrect, the receiver **MUST** discard the message without executing it or inventing an identifier to reply.

**Numbering.**

1. `seq` **MUST** increase by one for each message a `source` emits about the same entity.
2. If numbering restarts, `epoch` **MUST** increase.
3. The pair (`epoch`, `seq`) **MUST NOT** repeat for a given `source` and entity except when retransmitting the same bytes.
4. A gap in `seq` indicates missing messages.

**Forwarding.** A participant retransmitting an APS message **MUST** preserve it without modification or renumbering. A participant translating from another format emits its own message, becomes `source`, uses its own numbering and identifies the original producer in `origin` if known.

**Uniformity.** All values in a message **MUST** share the envelope's provenance and domain. Split readings that combine measurements and estimates into two messages.

### 3.2 Messages

| No. | Message | Purpose | Status |
|---|---|---|---|
| 0 | `Announce` | Introduce an entity and its capabilities | [E] |
| 1 | `Descriptor` | Declare a stream schema | [E] |
| 2 | `Telemetry` | Positional reading | [E] |
| 3 | `Event` | Discrete change | [E] |
| 4 | `Command` | Immediate action | [P] |
| 5 | `SetControl` | Time-bound setpoint | [P] |
| 6 | `Configure` | Persistent parameter | [P] |
| 7 | `Result` | Response to messages 4, 5 and 6 | [P] |
| 8 | `Query` | Request logged messages | [E] |
| 9 | `Bulk` | Deliver logged messages | [E] |
| 10 | `Describe` | Request schema and capabilities | [E] |
| 11 | `Sync` | Compare clocks | [E] |
| 12 | `Opaque` | Unmodeled content | [E] |
| 13 | `TelemetrySelf` | Self-describing reading | [E] |

#### 3.2.1 `Announce`

Declares achieved conformance levels (0), supported specification versions (1) and catalog version (2). It may include static attributes (3), current `Descriptor` identifiers (4), unavailable required signals (5), site IANA time zone (6), entity links (7) and definitions for signals outside the catalog (8). The time zone is informational. All protocol timestamps use UTC.

The sender **MUST** emit this message at session start and whenever its contents change.

#### 3.2.2 `Descriptor`

Contains the stream's ordered field list (3) and catalog version (5), with an optional alias (1) and nominal reporting interval (4). Each field declares a signal, class and source unit. It may declare scale, offset, cardinality, index semantics, enumeration, its own reporting interval and maximum age.

**Identity.** The identifier (0) is the SHA-256 digest of the deterministic encoding (§8.1) of the map containing only keys 3 and 5. The alias, nominal stream interval and entity do not affect the identifier.

1. Two descriptors with the same identifier represent the same schema regardless of how they were obtained. A published device profile is a `Descriptor` supplied in advance.
2. A receiver **MUST** check the identifier before using a `Descriptor`.
3. A `Descriptor` is immutable. Changing the fields produces a new identifier.
4. An alias is valid only in the session where it was declared. When a message is stored or exported, its descriptor identifier **MUST** remain resolvable (§9.3).

**Unconfirmed schema.** If a schema was selected by configuration or inference without device declaration or verification, every value using it **MUST** carry `schema-uncertain`.

#### 3.2.3 `Telemetry` and `TelemetrySelf`

`Telemetry` carries the `Descriptor` reference (0) and one value per field in field order (1). The number of values **MUST** match the number of fields. Each present value **MUST** satisfy the CDDL rule for the class at its position. Keep the position of a missing observation with `null`.

`TelemetrySelf` maps signals to values with their classes and needs no `Descriptor`. An included but unobserved signal **MUST** use `null` in place of the entire pair. This option applies only to telemetry. `Announce` attributes require typed values. List unknown required signals in its field (5).

A receiver that lacks the referenced `Descriptor` **MUST** keep the message uninterpreted and **SHOULD** request the descriptor with `Describe`. It **MUST NOT** use a different schema to interpret the message.

#### 3.2.4 `Event`

Signal events (types 1 to 8) carry the signal (0), new value (1), previous value if known (2), event type (3) and optionally the author of the change (4). Every observed change in `aibos.pack.protection_state`, `aibos.pack.charge_enabled` or `aibos.pack.discharge_enabled` **MUST** be emitted as an event in addition to appearing in telemetry.

**Schema change.** Encode `schema-changed` as `[3, {3: 9, 5: previous, 6: new}]`. Keys 5 and 6 carry the full 32-byte identifiers of the stream's two descriptors. They **MUST** differ. Aliases and signal event fields (0, 1, 2 and 4) are excluded. The event links schemas without changing the interpretation of prior readings.

**Model alerts.** Represent an alert from a model or application as `alarm-raised` and its clearing as `alarm-cleared`. The value has class `Alarm`. Provenance is `estimated`, identifies the model and **SHOULD** reference the message containing the estimate evaluated. Application-specific alerts use `vendor.` identifiers. An alert **MUST NOT** use a device protection identifier.

**Threshold changes.** Emit an alert or operating threshold change as `config-changed` with the new value, previous value and author. The threshold has class `Limit` and source `configured`. Use the `vendor.` namespace unless the catalog defines the limit. Restoring a default is also a change and the event carries the value now in effect.

**Protection thresholds.** Observed changes to BMS protection thresholds **SHOULD** be reported in the same manner. Reporting a threshold confers no permission to write it (§6.5).

**Other changes.** A new `Announce` communicates changes to declared battery data. Each estimate carries the fingerprint identifying model parameter changes (§2.3.5). These changes require no event.

The author (4) **SHOULD** be a role or account identifier free of personal data.

#### 3.2.5 `Query` and `Bulk`

`Query` requests messages about an entity by sequence range (0), time interval (1) or signals (2). Apply all supplied conditions together. Both endpoints are inclusive.

`Bulk` delivers the original message bytes (0), indicates whether more messages follow (1) and includes their descriptors (2). It shares the request's `correlation`. An empty result produces an empty `Bulk`. A `Bulk` **MUST NOT** contain another `Bulk`.

#### 3.2.6 `Describe`

The response comprises an `Announce` and the requested descriptors (0), or all current descriptors if none are specified. Field (1) requests self-describing telemetry for the indicated duration.

#### 3.2.7 `Sync`

Contains the sender's timestamp (0) and, in a response, the received timestamp (1). It estimates the difference between clocks and **MUST NOT** be used to adjust a device clock.

### 3.3 Session [E]

1. A session begins with `Announce` and ends when the binding declares it down.
2. The sender **MUST** send each `Descriptor` before the first `Telemetry` that uses it.
3. The sender **MUST** repeat current descriptors at least once every 300 s unless the binding guarantees receiver retention.
4. When one schema replaces another in a stream, even for a change in field order alone, the sender **MUST** send the new `Descriptor`, then `schema-changed` (§3.2.4), and only then the first `Telemetry` using it. Update `Announce` if its contents change (§3.2.1). Initial stream introduction, repetition of the same schema and changes preserving the identifier **MUST NOT** generate this event.

---

## 4. Time [E]

### 4.1 Representation

Timestamps are integer microseconds since `1970-01-01T00:00:00Z`, excluding leap seconds. Durations are integer microseconds. Truncate higher-resolution source values.

### 4.2 Clock quality

The envelope identifies the source of `t_capture` as unknown (0), free-running oscillator (1), network synchronized (2), hardware-assisted synchronization (3), satellite (4) or host-assigned (5). It may include uncertainty and drift.

When a node assigns receipt time because a device supplies no timestamp, the clock source **MUST** be `host-assigned` (5).

### 4.3 Ordering

Order messages from a given `source` about the same entity by (`epoch`, `seq`). Consumers **MUST NOT** sort them by `t_capture` because clock adjustments would alter their order. There is no defined ordering across sources. Timestamp comparisons **MUST** account for the uncertainty of both clocks. Different messages **MAY** share a `t_capture`.

### 4.4 Device counter

Some devices track only time since startup. Their counter returns to zero on restart or overflow.

1. Report the counter in microseconds as `aibos.context.device.uptime`. It **MUST NOT** be written to `t_capture`.
2. If the value decreases, the node **MUST** increase the signal epoch (§2.3.2) for both restarts and wraparound.
3. Within an epoch, reading intervals **SHOULD** be computed from the counter because it is unaffected by clock adjustments or link delay.
4. A node receiving buffered readings **MAY** reconstruct their timestamps from the counter and a local reference time. The clock source is `host-assigned`. Uncertainty **MUST** include link uncertainty and device drift.
5. A node **MUST NOT** reconstruct a timestamp across an epoch change. If an epoch lacks a reference, the clock source is `unknown` and `t_capture` is the receipt time.

An APS device that loses its numbering on restart **MUST** increase `epoch` (§3.1). This requires persistent memory or a reliable clock. If neither is available, a node **MUST** number the messages and the device cannot claim L1.

---

## 5. Provenance and domain [E]

### 5.1 Provenance

Provenance is mandatory and has no default.

| No. | Provenance | Contents |
|---|---|---|
| 1 | `measured` | Measuring or reporting device and driver version |
| 2 | `estimated` | Model, input signals and messages, assumptions and seed |
| 3 | `simulated` | Scenario, seed and model |
| 4 | `replayed` | Source log and original message |
| 5 | `aggregated` | Included batteries, input messages and operation, defaulting to the catalog operation for each signal |
| 6 | `imputed` | Method used to fill in the value |
| 7 | `imported` | Source system or historical file |

1. A filled-in value **MUST** be emitted as `imputed`.
2. Historical data with unknown measurement conditions **MUST** be emitted as `imported`.
3. An estimate **SHOULD** reference input messages and **MUST** declare the assumptions that condition its result.
4. For messages without battery data, such as orders and queries, use `measured` and identify the issuing entity.

### 5.2 Execution domain

| No. | Domain | Meaning |
|---|---|---|
| 1 | `real` | Data from physical equipment or actions on it |
| 2 | `sim` | Simulated data and actions without physical effect |
| 3 | `shadow` | Messages that would have been sent, computed alongside live operation with no effect |

1. A binding **MUST NOT** deliver a control message to a physical device unless the domain is `real`.
2. All data originating in simulation **MUST** retain the `sim` domain, including when replayed, aggregated or used as model input.
3. If a channel cannot represent the domain, senders **MUST NOT** use it for data outside the `real` domain.

---

## 6. Control [P]

This section defines control message formats and execution rules. **These rules have not been implemented or validated on equipment.** An implementation **SHOULD** exercise them first in the `sim` and `shadow` domains.

### 6.1 `Command` — immediate action

Contains the action (0), arguments (1), expiration (2) and an optional idempotence flag (3) that defaults to false.

| Action | Effect |
|---|---|
| `aibos.action.alarm.acknowledge` | Acknowledge the entity's latched alarms |
| `aibos.action.telemetry.refresh` | Request an immediate device reading |

1. Expiration and retries follow §§7.3–7.4.
2. Idempotence means that requesting the same action in a new order has the same effect on state. It **MUST NOT** be used to execute a retransmission again or skip checks on a new order.
3. Enabling charging or discharging has a sustained effect. Use `SetControl`. This operation **MUST NOT** be implemented as an immediate action.

### 6.2 `SetControl` — time-bound setpoint

A program contains an identifier (0), one or more directives (1) and an expiration time (2). Each directive has the following fields.

| Key | Field | Required |
|---|---|---|
| 0 | Setpoint signal (§2.6.4) | Yes |
| 1 | Requested value in canonical units | Yes |
| 2 | Start time, immediate if omitted | No |
| 3 | End time | Yes |
| 4 | Fallback value | Yes |
| 5 | Maximum ramp rate in canonical units per second | No |

A `State` setpoint takes an integer. Other setpoints take floating-point values. Code 255 **MUST NOT** be used as a setpoint.

### 6.3 Execution rules

1. **Local limits.** Device limits and protections always take precedence. If a setpoint exceeds them, the device **MUST** reject it or apply its own limit and report `partial` with the effective value.
2. **Clock.** A device without a reliable clock **MUST** reject every directive.
3. **Validity.** A directive ends at its end time or program expiration, whichever comes first. The device **MUST** reject a validity period exceeding its supported maximum.
4. **End of a directive.** When a directive ends, apply another active directive for the same signal. If none exists, apply the fallback value of the last directive to end. If several end simultaneously, apply the most restrictive fallback.
5. **Loss of communication.** The device **MUST** enforce end times autonomously without waiting for instructions.
6. **Overlap.** When several active directives affect the same signal, apply the most restrictive one.
7. **Past windows.** A directive whose entire window has passed **MUST NOT** be executed.
8. **Replacement.** A new program with the same identifier replaces the previous one atomically. Rejection of the new program leaves the previous one in force.
9. **Time.** All times are absolute and in UTC. Calendar rules and local times **MUST NOT** be used.

The catalog specifies how to select the most restrictive value for each signal.

| `restrictive` | Most restrictive value |
|---|---|
| `min` | Lowest value |
| `max` | Highest value |
| `zero` | Smallest magnitude when all signs agree, otherwise zero |

### 6.4 `Result`

Every new order with a valid envelope **MUST** produce exactly one final result with the same `correlation`. The device **MAY** first send an `accepted` result. A retransmitted result preserves the original bytes, including numbering (§3.1). The receiver associates it only with the request for the same entity and correlation identifier.

| No. | Status | Final | Meaning |
|---|---|---|---|
| 1 | `accepted` | No | The order is valid and will be executed |
| 2 | `rejected` | Yes | The order will not be executed |
| 3 | `executed` | Yes | The order was executed or the program installed |
| 4 | `failed` | Yes | Execution failed |
| 5 | `expired` | Yes | The order arrived at or after expiration |
| 6 | `superseded` | Yes | Another order replaced it before execution |
| 7 | `partial` | Yes | Partial execution, with effective values in field (3) |

A sender that receives no result **MUST NOT** assume either execution or nonexecution.

### 6.5 `Configure` — persistent parameter

`Configure` contains the parameters (0), mandatory request expiration time (1) and expected configuration version if known (2). Expiration limits acceptance of the write (§7.3). Applied parameters survive restarts and remain in force after the request expires.

1. The device **MUST** read back written parameters and return them in `Result` (3). A write counts as applied only after readback.
2. If the order specifies an expected configuration version (2) that differs from the current one, the device **MUST** reject the order.
3. The node **MUST** log the old value, new value, author and time.
4. **APS v1.0 prohibits writing protection thresholds.** A sender **MUST NOT** request such a write and a receiver **MUST** reject it. An incorrect threshold could prevent protection from operating. A future version may allow writes according to user authorization level (Annex E).

The v1.0 catalog has no configuration signals. Parameters use the `vendor.` namespace.

### 6.6 Output to converters

These rules apply when a node supplies battery data to an inverter or charger.

1. **Derivation.** The four L0-C limits **MUST** come from the actual battery configuration and state. Constants, default values and values for another chemistry **MUST NOT** be used. If a limit cannot be obtained, mark it `invalid` or omit it. Output **MUST NOT** start in that case.
2. **Prerequisites.** The required L0 set **MUST** be complete.
3. **Monitoring.** The node **MUST** check battery data age using its own timer, independent of message reception.
4. **Loss of data.** Once the permitted age is exceeded, the node **MUST NOT** continue to present the last limit as current. For each signal with a fallback configured for that battery, the node **MUST** select the more restrictive of the last valid limit and the fallback according to `restrictive` (§2.6.3). For both current maxima and maximum charging voltage, take the lower value (`min`). For minimum discharge voltage, take the higher value (`max`). Without a fallback for a current, its limit is zero. Without a fallback for a voltage, the node **MUST NOT** invent or repeat that voltage and **MUST** immediately signal its absence to the converter.
5. **Absence.** If data loss continues, the node **MUST** signal its absence to the converter in a form the equipment recognizes.
6. **Logging.** Every message sent to the converter **MUST** be retained (§9.4).

The recommended delays are three battery reporting intervals before switching to fallback limits and 60 s before declaring absence. Both values **MUST** be adjusted to the converter's requirements.

---

## 7. Security [P]

### 7.1 Scope

This specification defines message signing and authorization representation. Key issuance, distribution and revocation are outside its scope. In the `real` domain, `Command`, `SetControl` and `Configure` messages **MUST** be signed and carry a capability token.

### 7.2 Capability token

The token declares the issuer (0), authorized subject's public key (1), grants (2) and validity interval (3 and 4). Each grant identifies a scope by path pattern or identity and lists permitted operations. It may restrict signals and value ranges.

| No. | Operation | Permission |
|---|---|---|
| 1 | `read` | Read |
| 2 | `control` | `Command` and `SetControl` |
| 3 | `configure` | `Configure` |
| 5 | `administer` | Administer the entity, without implicitly granting any other operation |

Number 4 is reserved for writing protection thresholds, which v1.0 prohibits. A v1.0 token **MUST NOT** grant it. Anything the token does not grant is prohibited.

### 7.3 Signature

1. Sign using `COSE_Sign1` [RFC 9052] with Ed25519, algorithm −19 [RFC 9864], and no external data.
2. The signed content is the entire deterministically encoded envelope, including the token.
3. The key identifier is the SHA-256 digest of the 32-byte public key.
4. The token uses the same signature construction with the key of an issuer trusted by the device.
5. The signature **MUST** be verified against the bytes received, without re-encoding.

Before executing a real order, the device **MUST** check, in order, the token signature, token validity, message signature using the key authorized by the token, and permissions. If any check fails, it **MUST** reject the order. Next, resolve repeats (§7.4) and check expiration for a new order. These last two rules also apply in simulation and shadow domains.

Reject the order if the clock is unreliable. If receipt time is at or after the expiration of `Command` (2), `SetControl` (2) or `Configure` (1), the receiver **MUST** return `expired` without executing the order. The end times in §6.3 still apply to accepted programs.

The device **MUST** compare grant scope against its own identity and configured path. It **MUST NOT** rely on the path in the message. It **MUST** also reject any order whose `entity` is outside its control.

Signing supplements channel protection because a message may traverse multiple links.

### 7.4 Replay and retransmission

The receiver keeps state for each authorized key and controlled entity. Unsigned simulation and shadow messages use `source` in place of the key. Each domain has separate state. The receiver **MUST** persist the greatest accepted (`epoch`, `seq`) pair and record the correlation identifier, request bytes or their fingerprint, and result of each accepted order. The acceptance record **MUST** precede the effect and survive restarts.

1. If the correlation identifier matches and the bytes are identical, the receiver **MUST** return the stored result without repeating the effect, even if later orders have arrived. If execution is pending, it **MAY** repeat the earlier `accepted` response and **MUST** preserve a single execution and a single final result.
2. If the correlation identifier of an accepted order is reused with different bytes, the receiver **MUST** reject the request without replacing the original record.
3. For a new correlation identifier, the pair **MUST** be strictly greater in lexicographic order than the last accepted pair. Otherwise reject the order even when the earlier result is unknown. Rejection **MUST NOT** advance accepted numbering.

---

## 8. Encoding [E]

### 8.1 Deterministic CBOR

Encode messages in CBOR under the core deterministic encoding requirements of RFC 8949 §4.2.1. Use definite lengths, the shortest encodings preserving numeric values and keys sorted by their encoded bytes.

1. The same content **MUST** always yield the same bytes. Descriptor identifiers and signatures depend on this.
2. Floating-point values retain their type. Encode 13.0 as a float even though its value is integral.
3. A receiver **MUST** reject maps with duplicate keys.
4. The media type is `application/aps+cbor`, pending registration.

### 8.2 Keys

| Range | Use |
|---|---|
| 0–63 | Assigned in this version |
| 64–127 | Reserved for fields added by 1.x versions |
| 128–255 | Private extensions |

A sender **MUST NOT** use unassigned keys in the first two ranges. A private extension **MUST NOT** alter the meaning of normative fields.

### 8.3 Other representations

A system **MAY** store or transmit data in JSON, tables or other forms. These representations are derived. If they differ, the CBOR message takes precedence. Compact `Telemetry` encoding is deferred to a later version.

---

## 9. Persistence [E]

### 9.1 Log

1. The log is append-only. A stored message **MUST NOT** be modified.
2. The log **MUST** support lookup by entity and time and by `source`, entity, `epoch` and `seq`.
3. A message received twice is stored once.
4. If different messages share `source`, entity, `epoch` and `seq`, the log **MUST** keep the first and flag the conflict.

### 9.2 Entry

An entry records the exact message bytes (0), receipt or emission time (1) and logging node (2). Each participant assigns its own log timestamp without changing the message.

### 9.3 File

> An APS file is interpretable from its contents alone.

A file contains the marker `"APS"` (0), specification version (1), catalog version (2), descriptors (3), catalog entries (4) and log (5).

1. It **MUST** include every `Descriptor` used by its messages.
2. It **MUST** include definitions for signals outside the published catalog version specified in the file.
3. A message using an alias **MUST** be accompanied in the same file by the message declaring that alias in the same session. Senders anticipating export **SHOULD** use the full identifier.

### 9.4 Capture and retention

A node **MUST** be able to retain original device bytes and their receipt times for a limited period, including frames that fail integrity checks. This allows historical correction after a decoding error is discovered. A storage-constrained node **MAY** reduce retention periods and quotas.

| Content | Recommended retention |
|---|---|
| APS messages | Permanent unless the owner decides otherwise |
| Original bytes during normal operation | Up to 72 h or 1 GiB |
| Original bytes around an anomaly | ±60 s under a separate quota |
| Original bytes from new hardware or firmware | 30 anomaly-free days |
| Control and converter output messages | Permanent |

Owners **MAY** delete data from their instance. Deletion **MUST** cover whole messages and leave retained messages unchanged.

---

## 10. Binding contract [E]

A binding specifies how messages travel over a particular transport. Every binding **MUST** meet the following requirements.

1. Delimit messages and, when the transport cannot carry whole messages, segment them and detect missing segments.
2. Document how receivers obtain descriptors.
3. Preserve ordering per source or allow receivers to recover it.
4. Prevent control messages outside `real` from reaching physical devices.
5. Report session status as established, degraded or down.
6. Declare the parts of APS it cannot represent.

A binding **MUST NOT** perform any of the following actions.

1. Define quantities outside the catalog and manufacturer namespaces.
2. Fill in missing values.
3. Offer latency guarantees on behalf of the protocol.
4. Expose frames, registers or polling in the information model.

**Deferred delivery.** An offline node **MUST** retain messages and send them when connectivity returns. Delivery occurs only when the receiver confirms storage. Acknowledging a later message **MUST NOT** hide a missing earlier one.

Annex B defines a provisional JSON over HTTPS binding.

---

## 11. Conformance [E]

### 11.1 Levels

| Level | Name | Requirements | Includes |
|---|---|---|---|
| **L0** | Observed | A node produces the L0 set for a device unaware of APS, with conforming envelope, provenance, quality, units and sign. | — |
| **L1** | Native | The device emits `Announce`, `Descriptor`, `Telemetry` and `Event` and responds to `Describe`, including with self-describing telemetry. | L0 |
| **L2** [P] | Controllable | Meets §§6 and 7. | L1 |
| **L3** [P] | Estimator | Emits `Estimate` or `Forecast` in accordance with §§2.3.5, 2.3.6 and 5.1. | L1 |
| **L4** | Federated | Reserved. | — |

The L0 signal set is provisional (§0.4). A conformance claim therefore always refers to a catalog version.

L2 and L3 are independent. A product can estimate without accepting orders. `Announce` declares all levels achieved.

### 11.2 Minimum tests

| No. | Test | Level |
|---|---|---|
| 1 | Emitted messages conform to the schema and use deterministic encoding. | L0 |
| 2 | Valid vectors are accepted and invalid vectors rejected. | L0 |
| 3 | The sign of current is correct with real charging and discharging current. | L0 |
| 4 | A quantity whose source unit differs from the canonical unit is converted correctly. | L0 |
| 5 | Both telemetry forms preserve `null`, check each value's class and mark `stale` according to §2.4. | L0 |
| 6 | Unknown required signals appear in `Announce`. | L0 |
| 7 | A system independent of the sender can interpret an exported file. | L0 |
| 8 | Correlated `Query` and `Bulk` recover a `seq` gap. Telemetry is interpreted correctly before and after field reordering. | L1 |
| 9 | A directive reverts at its end time even without communication. | L2 |
| 10 | A `sim` order never reaches the device. | L2 |
| 11 | An identical retransmission retrieves the result without repeating the effect. Sequence or correlation conflicts, unsigned real orders and real orders outside their grants are rejected. All three order types undergo expiration checks. | L2 |
| 12 | An estimate declares its model, basis and assumptions and uses no measured signal identifier. | L3 |

The vectors cover test 2 and support test 1. Annex C includes retry and data loss scenarios. An implementation claiming converter output **MUST** also test §6.6 in simulation with and without configured fallback values and in both restrictive directions. A complete test suite for hardware is pending. A conformance claim **MUST** identify the level, specification and catalog versions, and tests performed.

---

## 12. Known limitations

1. **Implementation.** At the time of this draft, no product emits APS v1.0 messages. The vectors were generated with a custom encoder, checked in parts with an independent CDDL validator and checked against the semantic rules described in Annex C.
2. **Control, converter output and security.** Hardware validation is pending.
3. **Catalog.** Names have yet to be compared with other industry information models. All signals and enumerations remain provisional.
4. **Security.** Production control requires key management in addition to §7.
5. **Performance.** Message sizes and achievable reporting rates on low-capacity links have yet to be measured.

---

## Annex A. CDDL schema (normative)

Messages use the root rule `aps-message` and files use `aps-file`. Catalog entries use `catalog-entry` with text keys.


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

## Annex B. The `aibos.sync.v1` binding over JSON and HTTPS [P]

### B.1 Purpose

`aibos.sync.v1` is a JSON format for sending batches of records from a node to a repository. It predates APS v1.0 and does not transport APS messages. This annex defines the translation of its records into APS.

A batch declares the schema, stream (`readings`, `events`, `model-outputs` or `predictions`), batch identifier, instance and up to 500 records. The receiver reports a result per record, either stored, duplicate or rejected. The sender advances only through the last record before the first retryable rejection.

### B.2 Envelope

The translator issues its own messages using its own numbering.

| APS | JSON source |
|---|---|
| `entity` | `device_id` with class `pack` |
| `source` | Translator identity |
| `origin` | `instance_id` |
| `t_capture` | `ts` for readings and estimates, `generated_at` for forecasts, truncated to microseconds |
| `uid` | `record_uid`, `output_uid` or `prediction_id` |
| Session | `session_uid` |
| `seq` and `epoch` | Assigned by the translator |
| Clock | `host-assigned` |
| Domain | `real` |

Convert a UUID to its 16 bytes. For a non-UUID `instance_id`, use the first 16 bytes of the SHA-256 digest of its UTF-8 text. Non-UUID `device_id` values can recur across instances. Apply the same operation to the concatenation of `instance_id`, a zero byte and `device_id`. Treat a non-UUID `prediction_id` like `instance_id`.

The `seq_no` of readings resets each session and estimates lack this field. It therefore cannot serve as `seq`.

### B.3 Readings

| JSON | APS signal | Conversion |
|---|---|---|
| `voltage` | `aibos.pack.voltage.terminal` | None |
| `current` | `aibos.pack.current` | Normalize sign per §2.5 |
| `remaining_capacity` | `aibos.pack.capacity.remaining` | None, in Ah |
| `capacity_pct` | `aibos.pack.soc.reported` | Divide by 100 |
| `temperatures` | `aibos.pack.temperature.sensors` | Index in reporting order |
| `temperatures` | `aibos.pack.temperature.max` | Maximum of present values |
| `cell_voltages` | `aibos.cell.voltage` | Index in reporting order |
| `location` | `aibos.context.position.*`, `aibos.context.speed` | Separate message |

1. **Sign.** JSON retains each driver's convention. The translator **MUST** know and normalize it. If unknown, the translator **MUST** mark current `invalid`.
2. **Field status.** `valid` adds no flags. `stale` sets bit 3. `unknown` maps to `null`. Where `observed_at` exists, use `observed_at` minus `ts` as the offset.
3. **History.** Records marked `historical` or from a `legacy_import` session use `imported` provenance.
4. **Absence.** A null list maps to `null`. Preserve empty lists and null elements. If all temperature values are absent, the maximum is `null`.
5. **Position.** The phone measures position independently of the BMS. Emit it separately for the same entity with provenance naming the node. Map accuracy to `aibos.context.position.accuracy`.
6. **Required signals.** The format omits chemistry, topology, nominal ratings, charge and discharge enablement and protection status. Obtain these elsewhere or list them as unavailable in `Announce`.

### B.4 Estimates and forecasts

| JSON | APS |
|---|---|
| `soc_samples` | Samples of `aibos.estimate.soc` with their mean as central value |
| `soh_samples` | Samples of `aibos.estimate.soh`. Emit the signal as `null` if the field is null |
| `model_version` | Model name and version, split at the last space |
| `provenance` | Parameter fingerprint and assumptions for `estimated` provenance |
| `source_record_uid` | Input message if its numbering is known to the translator |
| `quality.confidence` | `low` sets `questionable` and `unusable` sets `invalid` |
| `based_on_ts` | Origin of `aibos.forecast.soc` |
| `horizon[].t` | Time axis |
| `horizon[].soc_samples` | Trajectories with the mean at each time point as central value |

Declare trajectories unpaired unless the producer guarantees that each position follows the same trajectory. If sample counts vary across times, encode them as samples of the per-time uncertainty. If `model_version` contains no spaces, use the entire string as the name and the literal `"desconocida"` as the version.

### B.5 Events

| JSON | APS |
|---|---|
| `alert.raised`, `alert.cleared` | `alarm-raised` or `alarm-cleared` on `vendor.<organization>.alert.<alert_id>` |
| `level` | Severity `info` 1, `warning` 3, `critical` 5 |
| `probability`, `message` | Probability (6) and description (7) |
| `estimate_uid` | Input message if its numbering is known to the translator |
| `thresholds.changed` | One `config-changed` event per changed threshold, comparing with the previous state |
| `nameplate.changed` | New `Announce`. Values from `operator` carry `operator-declared` |
| `session.started`, `session.closed`, `session.interrupted` | Delimit the envelope session field |

Use `occurred_at` for `t_capture` and `event_uid` for `uid`. The format omits the model that issued an alert. If the translator cannot obtain it from the evaluated estimate, it **MUST** use the literal name `"desconocido"` in provenance. The `thresholds.changed` payload includes only operator-set values. A disappearing threshold has reverted to a default the translator needs to know. If unknown, mark the value `invalid`.

### B.6 Limitations

1. The format omits provenance in readings, quality beyond age, signatures, control and descriptors.
2. The format has no execution domain. Senders **MUST NOT** transmit `sim` or `shadow` data through this binding.
3. The estimate field `state` is an application classification and is not translated.
4. Inventory, connection and model parameter events remain in the source system without translation as events.
5. The format does not report transport session status.

### B.7 Verification against the binding contract

The following table compares the binding with §10. The translator converts records into APS.

| Requirement in §10 | Result | Mechanism |
|---|---|---|
| Delimitation and segmentation | Met | Each record is a batch object. Halve a batch rejected for size. |
| Supply descriptors | Translator | The translator supplies its own descriptors or uses self-describing telemetry. |
| Preserve order | Met | Send in ascending local order per stream and destination. |
| Prevent control outside `real` | Met | The format carries no control messages. |
| Report session status | Sender | Acknowledgments indicate established, retries indicate degraded, and no response or rejected credentials indicate down. |
| Declare omissions | Met | See §B.6. |
| Avoid introducing quantities | Translator | Map fields to catalog signals and leave `state` untranslated. |
| Leave missing values unfilled | Met | Send unknown values as null. |
| Avoid latency guarantees | Met | No deadlines are declared. |
| Hide link details | Met | No frames, registers or addresses are transmitted. |
| Deferred delivery and acknowledgment | Met | The server replies after storage. The sender stops advancing at the first pending record. |

A permanently rejected record does not block the stream. The sender **MUST** retain it separately and report it so subsequent acknowledgments cannot hide its absence.

This comparison covers the binding contract and format documentation. Interoperability testing remains pending.

---

## Annex C. Examples

The following fictional reading in CBOR diagnostic notation describes a four-cell LFP battery discharging.


```
{
  0: 1,                                            / version /
  1: {0: 1, 1: h'101112131415161718191a1b1c1d1e1f'}, / battery /
  3: h'000102030405060708090a0b0c0d0e0f',          / source /
  5: 1798632000000000,                             / 2026-12-30T12:00:00Z /
  7: {0: 5, 1: 50000},                             / host-assigned time, ±50 ms /
  8: 3,                                            / seq /
  10: [1, {0: {0: 4, 1: h'101112131415161718191a1b1c1d1e1f'}, 1: "jbd/1"}], / measured /
  11: 1,                                           / real /
  12: [13, {0: {
        "aibos.pack.voltage.terminal": [1, {0: 13.2}],
        "aibos.pack.current":          [1, {0: -5.5}],          / discharging /
        "aibos.pack.soc.reported":     [1, {0: 0.52, 1: 8, 2: -12000000}], / 12 s old /
        "aibos.cell.voltage":          [2, {0: [3.301, 3.299, null, 3.3]}] / one missing sensor reading /
  }}]
}
```

Estimate with equally weighted samples and assumed state of health. Only the body is shown.

```
[13, {0: {
  "aibos.estimate.soc": [7, {
      0: 0.52,
      3: {0: "battery.n2", 1: "1.0.0", 2: h'1f773924bbc6'},
      4: {3: [0.505, 0.515, 0.52, 0.525, 0.535]}}],
  "aibos.estimate.soh": [7, {
      0: 1.0,
      3: {0: "battery.n2", 1: "1.0.0", 2: h'1f773924bbc6'},
      5: 2}]                                       / assumed /
}}]
```

Provisional setpoint limiting charging to 20 A for ten minutes before returning to 0 A.

```
[5, {
  0: h'07070707070707070707070707070707',
  1: [{0: "aibos.pack.setpoint.charge_current.max",
       1: 20.0, 3: 1798632600000000, 4: 0.0}],
  2: 1798632600000000
}]
```

**Schema change.** In vectors 02 and 03 the first fields are voltage and current, in that order. Vector 18 reverses their order. Vector 19 links the two identifiers. Vector 20 sends −5.5 A followed by 13.2 V. The receiver recovers identical per-signal values from 03 and 20. If it receives 03 again, it still uses descriptor 02.

`test-vectors-v1.0.json` contains 24 valid and 25 invalid vectors. Vector 12 is an APS file. The others are messages. Cases n01 through n20 violate the schema. Cases n21 through n25 pass the schema but fail the rule in `error_semantico`. Evaluate each negative independently with the descriptors and private definitions from the positive examples available.

The shared JSON retains the original keys `validos` (valid), `invalidos` (invalid), `nombre` (identifier) and `descripcion` (Spanish description). The `description` field supplies the English description. The `cbor` field contains hexadecimal bytes.

Nine additional cases in `escenarios` start with prior state. In the six `respaldo` cases, `senal` identifies the signal, `anterior` is the last valid limit, `respaldo` is its configured fallback and `efectivo` is the expected limit on loss of data. A null fallback means none is configured. A null effective limit means the node must signal its absence. In all three `reintentos` cases, order 11 has already produced result 21 and the credentials remain valid. Each case starts from that same state. Only an identical retransmission returns 21. None executes the order again.

From the repository root, run `python3 verify.py` with `cryptography` installed to check the catalog, reproducibility, example semantics and scenarios. To check structure as well, use the `cddl` Ruby gem.

```sh
python3 verify.py --validator "cddl {schema} validate {cbor}"
```

| Vector | Result | Contents |
|---|---|---|
| `01-announce` | valid | L0 battery announcement. The operator declared the chemistry. The parallel cell count is unknown. |
| `02-descriptor` | valid | Telemetry stream schema. |
| `03-telemetry` | valid | Discharge reading with negative current. Cell three provided no reading. |
| `04-telemetry-null` | valid | Current was unobserved (null). SoC repeats a reading from 12 seconds ago (stale). |
| `05-telemetry-self` | valid | Self-describing charging reading. The device has no cell temperature sensors. |
| `06-event` | valid | Undervoltage protection activated. |
| `07-estimate` | valid | Estimated SoC with equally weighted samples and assumed SoH. |
| `08-forecast` | valid | SoC forecast with three 15-minute steps and two trajectories per step. |
| `09-sim` | valid | The same reading produced by a simulator. |
| `10-query` | valid | Request messages 3 through 5. |
| `11-set-control` | valid | Signed setpoint limiting charging to 20 A for ten minutes before returning to 0 A. |
| `12-file` | valid | Self-contained file with two messages and their descriptor. |
| `13-system` | valid | Node-computed values for two batteries connected in parallel. |
| `14-announce-attributes` | valid | Text attributes and definitions of two private signals. |
| `15-alert` | valid | Model alert with probability 0.93. |
| `16-threshold` | valid | An operator changes the alert threshold from 0.15 to 0.2. |
| `17-telemetry-self-null` | valid | Unobserved current is represented by null. |
| `18-descriptor` | valid | The stream now reports current before voltage. |
| `19-schema-changed` | valid | Descriptor 18 replaces 02. Both full identifiers are present. |
| `20-telemetry` | valid | Same quantities as in vector 03, in the order of descriptor 18. |
| `21-result` | valid | Final result of order 11 with its correlation identifier. |
| `22-bulk` | valid | Final response to query 10 with three readings and their descriptor. |
| `23-command` | valid | Idempotent simulated command with expiration and correlation. |
| `24-configure` | valid | The simulated write request expires. The applied parameter persists. |
| `n01-sin-procedencia` | invalid | Missing provenance. |
| `n02-entero` | invalid | Voltage encoded as an integer. |
| `n03-modelo` | invalid | Estimate without a model. |
| `n04-reversion` | invalid | Setpoint without a fallback value. |
| `n05-senal` | invalid | Signal identifier containing uppercase letters. |
| `n06-clase` | invalid | The declared class does not match the value. |
| `n07-calidad` | invalid | Unassigned quality bit. |
| `n08-ruta` | invalid | Unknown path segment type. |
| `n09-texto` | invalid | Number in a text signal. |
| `n10-announce-null` | invalid | An Announce attribute cannot be null. |
| `n11-query` | invalid | Query without correlation. |
| `n12-bulk` | invalid | Bulk without correlation. |
| `n13-command` | invalid | Command without correlation. |
| `n14-set-control` | invalid | SetControl without correlation. |
| `n15-configure` | invalid | Configure without correlation. |
| `n16-result` | invalid | Result without correlation. |
| `n17-expiracion` | invalid | Configure without request expiration. |
| `n18-schema-incompleto` | invalid | Missing previous descriptor identifier. |
| `n19-schema-alias` | invalid | An alias cannot replace a full identifier. |
| `n20-schema-senal` | invalid | A schema change uses the wrong signal-event format. |
| `n21-sin-cambio` | invalid | The two descriptor identifiers are identical. |
| `n22-catalogo` | invalid | A valid State value is supplied for current, which requires Measurement. |
| `n23-posicion` | invalid | The first field of descriptor 02 requires a measurement but receives an integer. |
| `n24-cardinalidad` | invalid | The final position of descriptor 02 is missing. |
| `n25-descriptor` | invalid | The descriptor assigns class State to current. |

---

## Annex D. Changes from v0

| Topic | v0 | v1.0 |
|---|---|---|
| Stability | No distinction | Stable and provisional parts |
| Time | Milliseconds | Microseconds |
| Receipt time | In the envelope | In the log entry |
| Numbering | `seq` only | `seq` and `epoch`, forwarding preserves the message |
| `origin` | Reserved for mesh nodes | Original producer of translated data |
| `Descriptor` identifier | Ambiguous exclusions, included entity | SHA-256 of fields and catalog version |
| Missing values | Presence mask | `null` in position |
| Value class | Implicit in events and maps | Declared in the value |
| Self-describing telemetry | Mentioned without structure | Message 13 |
| Uncertainty | Variance, interval and quantiles | Adds samples and trajectories |
| Assumed estimate | No distinction | Basis field |
| Limits | Multiple possible values | Single value |
| Quality bit 2 | `substituted` | `operator-declared` |
| Provenance | Six types | Adds `imported` |
| Conformance | L3 required L2 | L2 and L3 independent |
| Incomplete L0 | Unspecified | Missing signals declared in `Announce` |
| Setpoints and actions | No signals or registry | Defined in catalog |
| Most restrictive value | Undefined | Per-signal attribute |
| Protection thresholds | Permitted with special authorization | Writes excluded |
| Signature and token | No structure | `COSE_Sign1` with Ed25519 |
| “Other” chemistry | Code 254 | Code 10 |
| Compact encoding | Outlined | Deferred |
| System and site levels | Identities without signals | Dedicated signals and aggregation rules |
| Catalog administration | Undefined | Administrator, proposals, evaluation and versions |
| Text | No class | `Text` class |
| Alerts and thresholds | Unspecified | Events with probability and author |
| Device counter | Mentioned | Dedicated signal and reset rules |
| Removed signals | — | Forecast remaining time and cumulative ascent |

---

## Annex E. Deferred to 1.x releases

| No. | Topic | Reason for deferral |
|---|---|---|
| 1 | Comparison with SunSpec and IEC 61850-7-420 and mappings in `maps-to` | Requires primary sources. Comparison is a prerequisite for marking signals stable. |
| 2 | Device profiles published as descriptors | Requires testing each device, including its current sign. |
| 3 | Executable conformance suite | Requires a first implementation. |
| 4 | Binding carrying native APS messages | Requires size and reporting rate measurements on real links. |
| 5 | Compact and differential encoding | Depends on the measurements in item 4. |
| 6 | Key management and token revocation | Depends on the organization and user model for each deployment. |
| 7 | Aggregation of system limits, setpoints and estimates | Requires knowledge of current sharing and uncertainty correlations. |
| 8 | Covariance between estimates and forecast time to a threshold | Prototype models do not provide these data. |
| 9 | Conditional control policies | Requires prior validation of fixed-window control. |
| 10 | Node-to-node communication and L4 | Transport between nodes remains undecided. |
| 11 | Writing protection thresholds according to user authorization | Requires defining authorization levels, completing item 6 and validating control on equipment. |

---

## Annex F. Normative references

- **RFC 8949**, *Concise Binary Object Representation (CBOR)*.
- **RFC 8610**, *Concise Data Definition Language (CDDL)*.
- **RFC 9052**, *CBOR Object Signing and Encryption (COSE): Structures and Process*.
- **RFC 9864**, *Fully-Specified Algorithms for JOSE and COSE*.
- **RFC 8032**, *Edwards-Curve Digital Signature Algorithm (EdDSA)*.
- **FIPS 180-4**, *Secure Hash Standard*.
- **WGS 84**, *World Geodetic System 1984*.
