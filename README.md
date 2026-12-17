# PODEM test pattern generator

Generate primary-input patterns that expose stuck-at faults in combinational logic. The Python tool reads a BENCH gate netlist, targets a selected wire, and returns an input vector that makes at least one primary output differ between the healthy and faulty circuits. Batch mode independently checks each answer and produces a fault-by-fault CSV.

## Reproduce the results

Use Python 3.9 or newer. The Python commands use the standard library. From the repository root, run

```sh
python3 atpg.py fault circuits/two_gate.bench n1 0 --trace
python3 atpg.py report circuits/*.bench --csv results/faults.csv
python3 -m unittest -v
```

The four included circuits give the following results. Coverage equals detected faults divided by all modeled faults. Every primary input and every gate output contributes one stuck-at-0 and one stuck-at-1 fault.

| Circuit | Inputs | Patterns checked per fault | Detected / modeled | Untestable | Coverage |
|---|---:|---:|---:|---:|---:|
| Two-gate example | 3 | 8 | 10 / 10 | 0 | 100% |
| NAND full adder | 3 | 8 | 24 / 24 | 0 | 100% |
| 4-bit ripple-carry adder | 9 | 512 | 90 / 90 | 0 | 100% |
| Redundant logic | 2 | 4 | 5 / 8 | 3 | 62.5% |
| **Total** | | | **129 / 132** | **3** | **97.73%** |

The reference checker exhaustively simulates every input combination for each fault. It verifies that each returned vector produces an observable difference and that each untestable fault has zero detecting vectors. Functional tests also compare both healthy adder circuits with integer addition for every input. The full results include the input bit order, a generated vector, the affected outputs, and the number of valid detecting vectors. [Fault report](results/faults.csv)

## Walk through one test

In the two-gate circuit, `n1 = a AND b` and `y = n1 OR c`. Target `n1` stuck at 0. Inputs `a=1` and `b=1` make healthy `n1` equal 1, activating the fault. Setting `c=0` passes the difference through the OR gate. The input vector `110` produces healthy `y=1` and faulty `y=0`. Changing only `c` to 1 masks the fault.

The redundant circuit implements `y = a OR (a AND b)`, which simplifies to `a`. An internal AND output stuck at 0 removes a redundant term. The output still follows `a` for every input. Both stuck values on input `b` are also unobservable. Trace a failed search with

```sh
python3 atpg.py fault circuits/redundant.bench both 0 --trace
```

## How PODEM searches

1. Simulate the current assignments using five values. A D is 1 in the healthy circuit and 0 in the faulty one. A D-bar is the reverse. X means unknown.
2. Choose an objective. First activate the fault by setting its site opposite the stuck value. Then seek a gate whose input carries a fault effect and whose output is still unknown. These gates form the D-frontier.
3. Trace the objective back to a primary input. Assign the preferred bit, simulate, and backtrack if the choice fails.
4. Return a concrete test when a primary output shows D or D-bar. Remaining input bits are filled with zero. Exhausting the search marks the fault untestable under this model.

The implementation chooses the first eligible gate or input in circuit order. Recursive search and full resimulation keep each decision easy to trace. The independent checker uses binary Boolean logic. [PODEM objective and backtrace, UAH CPE 628, slides 33–34](https://ece.uah.edu/~gaede/cpe628/08f_cpe628_chap4.pdf#page=17)

## Try another circuit

Write one declaration per line in a new `.bench` file. Use `INPUT(name)`, `OUTPUT(name)`, and assignments such as `n1 = NAND(a, b)`. Supported gates are AND, NAND, OR, NOR, NOT, and BUF. Comments start with `#`. Gates may be listed out of dependency order. Input declaration order determines the vector bit order.

The model covers one stuck-at fault at a time on a whole wire, including every branch it drives. Individual fanout branches, sequential logic, and timing faults are outside the model. Exhaustive batch verification supports up to 12 primary inputs. The single-fault command uses PODEM without that cutoff, and its runtime can grow exponentially.

## Verilog replay

With Icarus Verilog installed, run the following command.

```sh
python3 replay_verilog.py
```

The script generates a testbench for the 24 faults in the one-bit full adder. It drives a healthy Verilog instance and a faulty copy with each PODEM vector. Primary-input faults override a testbench driver. Internal and output faults use Verilog force/release. The testbench checks healthy outputs against arithmetic addition and requires each faulty result to differ. The included GitHub Actions workflow runs the Python suite and Verilog replay on a push or pull request.

## Files

| File | Purpose |
|---|---|
| `atpg.py` | Command-line interface and verified CSV report |
| `netlist.py` | BENCH parsing, validation, and gate ordering |
| `podem.py` | Five-valued simulation, objective selection, backtrace, and search |
| `verify.py` | Independent exhaustive fault simulator |
| `circuits/` | Four example netlists |
| `rtl/full_adder.v`, `replay_verilog.py` | Gate-level Verilog and generated-pattern replay |
| `test_atpg.py` | Functional, parser, and coverage regression tests |
