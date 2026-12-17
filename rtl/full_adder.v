// One-bit full adder with the same named internal nets as full_adder.bench.
module full_adder(input a, input b, input cin, output sum, output cout);
    wire g, p, q, x, t, u, v;
    nand (g, a, b);
    nand (p, a, g);
    nand (q, b, g);
    nand (x, p, q);
    nand (t, x, cin);
    nand (u, x, t);
    nand (v, cin, t);
    nand (sum, u, v);
    nand (cout, g, t);
endmodule
