"""Five-valued combinational PODEM for single stuck-at faults."""

# A value stores (healthy circuit bit, faulty circuit bit).
X = (None, None)
D = (1, 0)
D_BAR = (0, 1)


def gate_bit(kind, bits):
    """Evaluate one healthy or faulty copy of a gate with unknown inputs."""
    if kind in {"NOT", "BUF"}:
        value = bits[0]
    else:
        controlling = 0 if kind in {"AND", "NAND"} else 1
        if controlling in bits:
            value = controlling
        elif None in bits:
            value = None
        else:
            value = 1 - controlling
    if value is not None and kind in {"NOT", "NAND", "NOR"}:
        return 1 - value
    return value


def imply(inputs, gates, decisions, site, stuck):
    """Recompute all wire values after a primary input decision."""
    def wire_value(name, good, bad):
        if name == site:
            bad = stuck
        # Collapse partial pairs to X in the five-value logic model.
        return X if good is None or bad is None else (good, bad)

    values = {}
    for name in inputs:
        bit = decisions.get(name)
        values[name] = wire_value(name, bit, bit)
    for name, kind, pins in gates:
        pairs = [values[pin] for pin in pins]
        good = gate_bit(kind, [pair[0] for pair in pairs])
        bad = gate_bit(kind, [pair[1] for pair in pairs])
        values[name] = wire_value(name, good, bad)
    return values


def objective(values, gates, site, stuck):
    if values[site] == X:
        return site, 1 - stuck          # Activate the fault.
    if values[site] not in (D, D_BAR):
        return None                    # The fault is masked at its own site.
    for name, kind, pins in gates:
        if values[name] != X or not any(values[p] in (D, D_BAR) for p in pins):
            continue
        # This gate is on the D-frontier. Open a path through its other input.
        for pin in pins:
            if values[pin] == X:
                return pin, int(kind in {"AND", "NAND"})
    return None


def generate(circuit, site, stuck, trace=False):
    """Return a detecting vector in input declaration order, or None if untestable."""
    inputs, gates, outputs = circuit.inputs, circuit.gates, circuit.outputs
    drivers = {name: (kind, pins) for name, kind, pins in gates}
    if site not in inputs and site not in drivers:
        raise ValueError("Unknown fault site: " + site)
    if stuck not in (0, 1):
        raise ValueError("The stuck value must be 0 or 1")

    def search(decisions):
        values = imply(inputs, gates, decisions, site, stuck)
        if any(values[out] in (D, D_BAR) for out in outputs):
            # Detection is already guaranteed, so unused inputs can be zero.
            return tuple(decisions.get(pin, 0) for pin in inputs)
        goal = objective(values, gates, site, stuck)
        if goal is None:
            return None
        wire, bit = goal
        # Backtrace from the gate objective to an undecided primary input.
        while wire in drivers:
            kind, pins = drivers[wire]
            if kind in {"NOT", "NAND", "NOR"}:
                bit = 1 - bit
            wire = next(pin for pin in pins if values[pin] == X)
        for trial in (bit, 1 - bit):
            if trace:
                print("  " * len(decisions) + "Goal {}={} -> try {}={}".format(
                    goal[0], goal[1], wire, trial))
            result = search({**decisions, wire: trial})
            if result is not None:
                return result
            if trace:
                print("  " * len(decisions) + "Backtrack from {}={}".format(wire, trial))
        return None

    return search({})
