"""Replay PODEM's tests against the gate-level Verilog one-bit full adder."""

from pathlib import Path
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory

from netlist import read
from podem import generate

ROOT = Path(__file__).resolve().parent


def make_testbench():
    circuit = read(ROOT / "circuits/full_adder.bench")
    lines = ["""module tb;
    reg [2:0] abc;
    reg [2:0] bad_abc;
    reg [1:0] expected;
    wire s, co, fs, fco;
    full_adder good(abc[2], abc[1], abc[0], s, co);
    full_adder bad(bad_abc[2], bad_abc[1], bad_abc[0], fs, fco);
    initial begin"""]
    total = 0
    for site in circuit.sites:
        for stuck in (0, 1):
            vector = generate(circuit, site, stuck)
            if vector is None:
                raise AssertionError(f"Missing full-adder test for {site} stuck-at-{stuck}")
            pattern = "".join(map(str, vector))
            lines += [f"        abc = 3'b{pattern}; bad_abc = abc;"]
            if site in circuit.inputs:
                index = 2 - circuit.inputs.index(site)
                lines += [f"        bad_abc[{index}] = 1'b{stuck};"]
            else:
                lines += [f"        force bad.{site} = 1'b{stuck};"]
            lines += ["        expected = {1'b0,abc[2]} + {1'b0,abc[1]} + {1'b0,abc[0]};",
                      "        #1;",
                      "        if ({co,s} !== expected) $fatal(1, \"Nominal adder mismatch\");",
                      "        if ((^{fco,fs}) === 1'bx || {fco,fs} === expected)",
                      f"            $fatal(1, \"Missed {site} stuck-at-{stuck} for {pattern}\");"]
            if site not in circuit.inputs:
                lines += [f"        release bad.{site};", "        #1;"]
            total += 1
    lines += [f'        $display("PASS: replayed {total} full-adder faults in Verilog.");',
              "        $finish;", "    end", "endmodule"]
    return "\n".join(lines) + "\n"


def main():
    if not which("iverilog") or not which("vvp"):
        raise SystemExit("Install Icarus Verilog to run this optional replay.")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        testbench, executable = folder / "tb.v", folder / "sim"
        testbench.write_text(make_testbench(), encoding="utf-8")
        run(["iverilog", "-g2012", "-s", "tb", "-o", executable,
             ROOT / "rtl/full_adder.v", testbench], check=True)
        run(["vvp", executable], check=True)


if __name__ == "__main__":
    main()
