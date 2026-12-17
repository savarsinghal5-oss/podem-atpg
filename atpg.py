"""Generate and independently verify test patterns for combinational BENCH netlists."""

import argparse
import csv
from pathlib import Path

from netlist import read
from podem import generate
from verify import check, reference_table, simulate

FIELDS = ("circuit", "site", "stuck_at", "status", "input_order", "vector",
          "observed_outputs", "detecting_vectors", "vectors_examined")


def as_bits(values):
    return "".join(map(str, values))


def scan(path):
    circuit = read(path)
    healthy = reference_table(circuit)
    rows = []
    for site in circuit.sites:
        for stuck in (0, 1):
            vector = generate(circuit, site, stuck)
            count = check(circuit, site, stuck, vector, healthy)
            observed = []
            if vector is not None:
                faulty = simulate(circuit, vector, site, stuck)
                observed = [out for out, h, f in zip(circuit.outputs, healthy[vector], faulty) if h != f]
            rows.append(dict(circuit=path.name, site=site, stuck_at=stuck,
                             status="detected" if vector is not None else "untestable",
                             input_order=" ".join(circuit.inputs),
                             vector=as_bits(vector) if vector is not None else "",
                             observed_outputs=" ".join(observed),
                             detecting_vectors=count, vectors_examined=len(healthy)))
    return rows


def print_summary(label, rows):
    detected = sum(row["status"] == "detected" for row in rows)
    total = len(rows)
    print(f"{label:<24} {detected:>5}/{total:<5}   {total-detected:>5}     {100*detected/total:>6.2f}%")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("fault", help="target a single fault")
    one.add_argument("netlist", type=Path)
    one.add_argument("site")
    one.add_argument("stuck", type=int, choices=(0, 1))
    one.add_argument("--trace", action="store_true")
    batch = commands.add_parser("report", help="target all fault sites and check against exhaustive simulation")
    batch.add_argument("netlists", type=Path, nargs="+")
    batch.add_argument("--csv", type=Path, help="write one row per fault")
    args = parser.parse_args()
    try:
        if args.command == "fault":
            circuit = read(args.netlist)
            vector = generate(circuit, args.site, args.stuck, args.trace)
            if vector is None:
                print("UNTESTABLE")
                return
            print("Inputs:", " ".join(f"{i}={v}" for i, v in zip(circuit.inputs, vector)))
            healthy = simulate(circuit, vector)
            faulty = simulate(circuit, vector, args.site, args.stuck)
            for out, good, bad in zip(circuit.outputs, healthy, faulty):
                print(f"{out}: healthy={good} faulty={bad}")
            return
        if len({p.name for p in args.netlists}) != len(args.netlists):
            raise ValueError("Use distinct netlist filenames for the report")
        if args.csv and args.csv.resolve() in {p.resolve() for p in args.netlists}:
            raise ValueError("Choose a CSV path distinct from the input netlists")
        combined = []
        print("Circuit                   Detected/Total   Untestable   Coverage")
        for path in args.netlists:
            rows = scan(path)
            print_summary(path.name, rows)
            combined.extend(rows)
        print_summary("Total", combined)
        if args.csv:
            with args.csv.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(combined)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
