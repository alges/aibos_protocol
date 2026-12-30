# APS · AIBOS Protocol

**v1.0 public draft** · **English** · [Español](README.es.md)

[Read the specification](en/APS_v1.0.md) · [Especificación en español](es/APS_v1.0.md) · [Licensing and attribution](LICENSE.md)

APS defines how battery management systems, gateways and applications exchange measurements, events, estimates and control requests. A signal has the same meaning, unit and sign convention across manufacturers and transport protocols.

Laboratorio ALGES, Advanced Mining Technology Center (AMTC), Universidad de Chile, maintains the standard. This repository contains the draft specification and interoperability examples. The draft is open for review.

## Start with a reading

In [test vector 03](test-vectors-v1.0.json), a four-cell battery is discharging. Its first two values are 13.2 V and −5.5 A. The current is negative because energy is leaving the battery. The third cell voltage is `null` because that observation is missing.

To test a decoder, read the hex-encoded `cbor` in vector 02, the [descriptor](en/APS_v1.0.md#322-descriptor), followed by vector 03. Repeat with vectors 18–20. Current now precedes voltage. A decoder that follows the descriptor recovers the same values for each signal.

| Resource | Use |
|---|---|
| [English specification](en/APS_v1.0.md) · [Spanish specification](es/APS_v1.0.md) | Interpret the message model, data quality rules and conformance levels |
| [CDDL schema](aps-v1.0.cddl) | Check the structure of CBOR messages and files |
| [Signal catalog](catalog-v1.0.json) | Look up the classes, units and enumerations of 75 signals |
| [Test vectors](test-vectors-v1.0.json) | Exercise 24 valid cases, 25 invalid cases and 9 scenarios with prior state |
| [Verifier](verify.py) | Reproduce the vectors and check both editions against the same artifacts |

## Verify the draft

From the repository root, create a Python 3 environment and install `cryptography`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install cryptography
python3 verify.py
```

The default check covers the catalog, the two specification editions, byte reproduction, example semantics and scenarios. To check the structure of each message as well, install the Ruby `cddl` gem and supply it as an external validator.

```sh
gem install cddl
python3 verify.py --validator "cddl {schema} validate {cbor}"
```

Expect **49 validations and 0 failures**. Of the 25 negative cases, 20 violate the schema and 5 require a semantic check. All example data and keys are fictional.

## Scope and feedback

The catalog, control, converter output, security and Annex B are provisional. Control and converter output still require hardware validation. Battery protection remains in the device. Review §§0.4, 11 and 12 before claiming conformance.

To suggest a correction, [open an issue](https://github.com/alges/aibos_protocol/issues) with the section number and a concrete example. For catalog proposals, include the information requested in §2.2.1.

## Draft history

[@aehrenfeld](https://github.com/aehrenfeld) contributed the [original Spanish APS v1.0 draft](https://github.com/alges/aibos_protocol/commit/ced56ceb5916a1edf76b759f457efc21c95bcfd7), including the schema, catalog, test vectors and verifier. The five files were imported unchanged from the AIBOS project. [@fnavarrov](https://github.com/fnavarrov) published the [bilingual review draft](https://github.com/alges/aibos_protocol/commit/3bc20017eac1ea95db8c8aef2bf58d1f2cf10634) with updated tests and licensing.

## Licenses

The specification text and guides use [CC BY 4.0](LICENSES/CC-BY-4.0.txt) with attribution to ALGES. The schema, including the CDDL block in Annex A, the catalog, test vectors and verifier use [Apache 2.0](LICENSES/Apache-2.0.txt). See the [licensing guide](LICENSE.md) for attribution and redistribution details.
