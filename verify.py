"""Independent two-valued simulator. A reference check for small circuits."""

from itertools import product

MAX_INPUTS = 12


def simulate(circuit, vector, site=None, stuck=None):
    wires = dict(zip(circuit.inputs, vector))
    if site in wires:
        wires[site] = stuck
    for name, kind, pins in circuit.gates:
        if name == site:
            wires[name] = stuck
            continue
        bits = [wires[p] for p in pins]
        if kind in ("AND", "NAND"):
            value = all(bits)
        elif kind in ("OR", "NOR"):
            value = any(bits)
        else:
            value = bits[0]
        wires[name] = int(not value) if kind in ("NAND", "NOR", "NOT") else int(value)
    return tuple(wires[out] for out in circuit.outputs)


def reference_table(circuit):
    if len(circuit.inputs) > MAX_INPUTS:
        raise ValueError(f"Exhaustive verification is limited to {MAX_INPUTS} inputs")
    return {p: simulate(circuit, p) for p in product((0, 1), repeat=len(circuit.inputs))}


def check(circuit, site, stuck, vector, healthy):
    """Check both the proposed vector and the existence of any detecting vector."""
    detecting = 0
    proposed_detects = False
    for candidate, expected in healthy.items():
        if simulate(circuit, candidate, site, stuck) != expected:
            detecting += 1
            if candidate == vector:
                proposed_detects = True
    if (vector is None and detecting > 0) or (vector is not None and not proposed_detects):
        raise AssertionError(f"Reference disagrees with PODEM at {site} stuck-at-{stuck}: {vector}")
    return detecting
