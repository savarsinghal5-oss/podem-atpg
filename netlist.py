"""Read a small combinational subset of BENCH. Sort gates by data dependency."""

import re
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


@dataclass
class Circuit:
    inputs: tuple
    outputs: tuple
    gates: tuple

    @property
    def sites(self):
        return self.inputs + tuple(name for name, _, _ in self.gates)


NAME = r"(?:[A-Za-z_][A-Za-z0-9_]*|[0-9]+)"
PORT = re.compile(rf"(INPUT|OUTPUT)\s*\(\s*({NAME})\s*\)", re.I)
GATE = re.compile(rf"({NAME})\s*=\s*([A-Za-z]+)\s*\(([^()]*)\)")
TYPES = {"AND", "OR", "NAND", "NOR", "NOT", "BUF"}


def parse(source):
    inputs, outputs, gates = [], [], {}
    for number, raw in enumerate(source.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        port = PORT.fullmatch(line)
        if port:
            kind, name = port.groups()
            ports = inputs if kind.upper() == "INPUT" else outputs
            if name in ports:
                raise ValueError(f"Line {number}: repeated port {name}")
            ports.append(name)
            continue
        assignment = GATE.fullmatch(line)
        if not assignment:
            raise ValueError(f"Line {number}: invalid declaration {line!r}")
        name, kind, argument_text = assignment.groups()
        kind = kind.upper()
        pins = tuple(pin.strip() for pin in argument_text.split(","))
        if kind not in TYPES or not all(re.fullmatch(NAME, p) for p in pins):
            raise ValueError(f"Line {number}: invalid gate or pin list")
        if kind in {"NOT", "BUF"} and len(pins) != 1:
            raise ValueError(f"Line {number}: {kind} needs one input")
        if kind not in {"NOT", "BUF"} and len(pins) < 2:
            raise ValueError(f"Line {number}: {kind} needs at least two inputs")
        if name in gates:
            raise ValueError(f"Line {number}: repeated driver for {name}")
        gates[name] = kind, pins

    if not inputs or not outputs:
        raise ValueError("Declare at least one INPUT and OUTPUT")
    if set(inputs).intersection(gates):
        raise ValueError("A primary input cannot also have a gate driver")
    known = set(inputs).union(gates)
    used = set(outputs).union(*(pins for _, pins in gates.values()))
    if used - known:
        raise ValueError("Undriven signal(s): " + ", ".join(sorted(used - known)))
    try:
        ordered = TopologicalSorter({n: pins for n, (_, pins) in gates.items()}).static_order()
        sorted_gates = tuple((n, *gates[n]) for n in ordered if n in gates)
    except CycleError as error:
        raise ValueError("Netlist contains a combinational cycle") from error
    return Circuit(tuple(inputs), tuple(outputs), sorted_gates)


def read(path):
    try:
        return parse(Path(path).read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
