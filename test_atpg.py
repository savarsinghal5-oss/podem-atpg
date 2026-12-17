import csv
import unittest
from pathlib import Path

from atpg import scan
from netlist import parse, read
from podem import generate
from verify import check, reference_table

ROOT = Path(__file__).resolve().parent
CIRCUITS = ROOT / "circuits"


class AtpgTests(unittest.TestCase):
    def test_activation_and_propagation(self):
        circuit = read(CIRCUITS / "two_gate.bench")
        self.assertEqual(generate(circuit, "n1", 0), (1, 1, 0))

    def test_redundant_faults(self):
        rows = scan(CIRCUITS / "redundant.bench")
        absent = {(r["site"], r["stuck_at"]) for r in rows if r["status"] == "untestable"}
        self.assertEqual(absent, {("both", 0), ("b", 0), ("b", 1)})

    def test_functional_adders(self):
        for name, width in [("full_adder", 1), ("adder4", 4)]:
            circuit = read(CIRCUITS / f"{name}.bench")
            for vector, output in reference_table(circuit).items():
                a = sum(bit << i for i, bit in enumerate(vector[:width]))
                b = sum(bit << i for i, bit in enumerate(vector[width:2*width]))
                result = sum(bit << i for i, bit in enumerate(output))
                self.assertEqual(result, a + b + vector[-1], (name, vector))

    def test_primitive_gates_and_forward_references(self):
        circuit = parse("""INPUT(a)
        INPUT(b)
        OUTPUT(y)
        y = BUF(inv)
        inv = NOT(n)
        n = NOR(a,b)""")
        healthy = reference_table(circuit)
        self.assertEqual([v[0] for v in healthy.values()], [0,1,1,1])
        for site in circuit.sites:
            for stuck in (0,1):
                check(circuit, site, stuck, generate(circuit, site, stuck), healthy)

    def test_malformed_netlists(self):
        for declaration in ("y = AND(a,missing)", "y = NOT(a,b)",
                            "y = NOT(y)", "y = INV(a)", "a = BUF(b)\ny = BUF(a)",
                            "y = BUF(a)\ny = BUF(b)"):
            with self.subTest(declaration=declaration), self.assertRaises(ValueError):
                parse("INPUT(a)\nINPUT(b)\nOUTPUT(y)\n" + declaration)

    def test_saved_results_reproduce(self):
        with (ROOT / "results/faults.csv").open(newline="") as stream:
            recorded = list(csv.DictReader(stream))
        actual = [row for path in sorted(CIRCUITS.glob("*.bench")) for row in scan(path)]
        self.assertEqual(recorded, [{k: str(v) for k, v in row.items()} for row in actual])


if __name__ == "__main__":
    unittest.main()
