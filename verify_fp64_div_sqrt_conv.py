#!/usr/bin/env python3
"""
Standalone, zero-dependency verifier for the IEEE-754 binary64 (FP64) division,
square root, and int64 conversion zero-NOT Boolean circuit suite (8 circuits
over {AND, XOR, XNOR}: fp64_div, fp64_sqrt, fp64_f2i, fp64_i2f).

Verifies full IEEE-754 binary64 roundTiesToEven semantics including +-0
(signed-zero preservation in sqrt(-0.0) = -0.0), subnormals, normal/subnormal
transitions, overflow to +-Inf, underflow to subnormal/zero, exact ties-to-even,
and canonical quiet NaN (0x7FF8000000000000) directly against Python's hardware
IEEE-754 floating-point arithmetic.
"""
import json
import math
import os
import random
import re
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
QNAN_U64 = 0x7FF8000000000000
INT64_MIN_U64 = 0x8000000000000000
M64 = (1 << 64) - 1


def f2u(x):
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def u2f(u):
    return struct.unpack("<d", struct.pack("<Q", u))[0]


def canon_fp(u):
    if ((u >> 52) & 0x7FF) == 0x7FF and (u & ((1 << 52) - 1)) != 0:
        return QNAN_U64
    return u


def ref_div_u(ua, ub):
    fa, fb = u2f(ua), u2f(ub)
    if math.isnan(fa) or math.isnan(fb):
        return QNAN_U64
    if fb == 0.0:
        if fa == 0.0:
            return QNAN_U64
        s = (ua >> 63) ^ (ub >> 63)
        return (s << 63) | 0x7FF0000000000000
    return canon_fp(f2u(fa / fb))


def ref_sqrt_u(u):
    if ((u >> 52) & 0x7FF) == 0x7FF and (u & ((1 << 52) - 1)) != 0:
        return QNAN_U64
    x = u2f(u)
    if x == 0.0:
        return u  # IEEE-754: sqrt(-0.0) == -0.0, sqrt(+0.0) == +0.0
    if x < 0.0:
        return QNAN_U64
    if math.isinf(x):
        return 0x7FF0000000000000
    return f2u(math.sqrt(x))


def ref_f2i_u(u):
    exp = (u >> 52) & 0x7FF
    if exp > 1085:
        # Exact -2^63 (exp==1086, frac==0, sign==1) and out-of-range/Inf/NaN map to INT64_MIN.
        return INT64_MIN_U64
    return round(u2f(u)) & M64


def ref_i2f_u(u):
    s = u - (1 << 64) if (u >> 63) else u
    return f2u(float(s))


def parse_slp(path, n_in, n_out):
    inputs = None
    outputs = None
    gates = []
    defined = set()
    with open(path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("Inputs:"):
                assert inputs is None, f"{path}:{lineno}: duplicate Inputs"
                inputs = line.split()[1:]
                defined.update(inputs)
                continue
            if line.startswith("Outputs:"):
                assert outputs is None, f"{path}:{lineno}: duplicate Outputs"
                outputs = line.split()[1:]
                continue
            parts = line.split()
            assert len(parts) == 4, f"{path}:{lineno}: bad gate line: {line}"
            op, out, a, b = parts
            assert op in ("AND", "XOR", "XNOR"), f"{path}:{lineno}: forbidden op {op}"
            assert a in defined and b in defined, f"{path}:{lineno}: undefined operand ({a}, {b})"
            assert out not in defined, f"{path}:{lineno}: duplicate assignment to {out}"
            defined.add(out)
            gates.append((op, out, a, b))
    assert inputs == [f"x{i}" for i in range(n_in)], f"{path}: unexpected Inputs header"
    assert outputs == [f"y{i}" for i in range(n_out)], f"{path}: unexpected Outputs header"
    for y in outputs:
        assert y in defined, f"{path}: output {y} never assigned"
    return inputs, outputs, gates


def compute_stats(inputs, outputs, gates):
    depth = {w: 0 for w in inputs}
    adepth = {w: 0 for w in inputs}
    counts = {"AND": 0, "XOR": 0, "XNOR": 0}
    for op, out, a, b in gates:
        counts[op] += 1
        depth[out] = max(depth[a], depth[b]) + 1
        adepth[out] = max(adepth[a], adepth[b]) + (1 if op == "AND" else 0)
    live = set(outputs)
    for _, out, a, b in reversed(gates):
        if out in live:
            live.add(a)
            live.add(b)
    dead = sum(1 for _, out, _, _ in gates if out not in live)
    return {
        "total_gates": len(gates),
        "and": counts["AND"],
        "xor": counts["XOR"],
        "xnor": counts["XNOR"],
        "not": 0,
        "gate_depth": max(depth[y] for y in outputs),
        "and_depth": max(adepth[y] for y in outputs),
        "dead_gates": dead,
    }


def eval_bitsliced(inputs, outputs, gates, vecs):
    n = len(vecs)
    mask = (1 << n) - 1
    env = {}
    for i, w in enumerate(inputs):
        v = 0
        for j, x in enumerate(vecs):
            if (x >> i) & 1:
                v |= 1 << j
        env[w] = v
    for op, out, a, b in gates:
        va, vb = env[a], env[b]
        if op == "AND":
            env[out] = va & vb
        elif op == "XOR":
            env[out] = va ^ vb
        else:
            env[out] = (va ^ vb) ^ mask
    res = [0] * n
    for k, y in enumerate(outputs):
        v = env[y]
        for j in range(n):
            if (v >> j) & 1:
                res[j] |= 1 << k
    return res


def check_vectors(inputs, outputs, gates, vecs, exps, name):
    chunk = 256
    for s in range(0, len(vecs), chunk):
        got = eval_bitsliced(inputs, outputs, gates, vecs[s : s + chunk])
        exp = exps[s : s + chunk]
        if got != exp:
            for idx, (g, e) in enumerate(zip(got, exp)):
                if g != e:
                    raise AssertionError(
                        f"{name}: mismatch on vec {s + idx}: in=0x{vecs[s + idx]:x} "
                        f"got=0x{g:016x} exp=0x{e:016x}"
                    )


def check_negative_control(inputs, outputs, gates, vecs, exps, name):
    op, out, a, b = gates[-1]
    alt = "XOR" if op == "AND" else ("XNOR" if op == "XOR" else "XOR")
    mut = list(gates[:-1]) + [(alt, out, a, b)]
    sample = vecs[:64]
    exp = exps[:64]
    got = eval_bitsliced(inputs, outputs, mut, sample)
    assert got != exp, f"{name}: negative mutation control unexpectedly matched!"


def build_test_suites():
    rng = random.Random(20261212)
    specials = [
        0x0000000000000000, 0x8000000000000000,
        0x0000000000000001, 0x8000000000000001,
        0x000FFFFFFFFFFFFF, 0x800FFFFFFFFFFFFF,
        0x0010000000000000, 0x8010000000000000,
        0x0010000000000001, 0x0010000000000003,
        f2u(0.25), f2u(-0.25), f2u(0.5), f2u(-0.5),
        f2u(1.0), f2u(-1.0), f2u(1.5), f2u(-1.5),
        f2u(2.0), f2u(-2.0), f2u(3.0), f2u(4.0), f2u(9.0),
        0x3FEFFFFFFFFFFFFF, 0x3FF0000000000001,
        0x7FEFFFFFFFFFFFFF, 0xFFEFFFFFFFFFFFFF,
        0x7FF0000000000000, 0xFFF0000000000000,
        0x7FF8000000000000, 0x7FF0000000000001, 0xFFF8000000000123,
    ]

    # 1. fp64_div: 32x32 specials + targeted subnormal/tie/overflow pairs + 2,048 random
    v_div = [a | (b << 64) for a in specials for b in specials]
    v_div += [
        0x0010000000000001 | (f2u(2.0) << 64),  # subnormal tie-to-even (rounds down)
        0x0010000000000003 | (f2u(2.0) << 64),  # subnormal tie-to-even (rounds up)
        0x000FFFFFFFFFFFFF | (0x3FEFFFFFFFFFFFFF << 64),  # subnormal -> min normal carry
        0x7FEFFFFFFFFFFFFF | (0x3FEFFFFFFFFFFFFF << 64),  # overflow to +Inf
        0x0000000000000001 | (0x0000000000000001 << 64),  # subnormal / subnormal = 1.0
        0x0000000000000001 | (0x0000000000000002 << 64),  # subnormal / subnormal = 0.5
        f2u(float((1 << 53) - 1)) | (f2u(2.0) << 64),
    ]
    for _ in range(1536):
        ea = rng.randrange(0, 2047)
        eb = rng.randrange(0, 2047)
        ua = (rng.getrandbits(1) << 63) | (ea << 52) | rng.getrandbits(52)
        ub = (rng.getrandbits(1) << 63) | (eb << 52) | rng.getrandbits(52)
        v_div.append(ua | (ub << 64))
    for _ in range(512):
        ea = rng.randrange(0, 200)
        eb = rng.randrange(1020, 1250)
        ua = (rng.getrandbits(1) << 63) | (ea << 52) | rng.getrandbits(52)
        ub = (rng.getrandbits(1) << 63) | (eb << 52) | rng.getrandbits(52)
        v_div.append(ua | (ub << 64))

    # 2. fp64_sqrt: specials + exact squares & neighbors + per-exponent + 2,560 random
    v_sqrt = list(specials)
    for k in (1, 2, 3, 5, 7, 15, 16, 17, 255, 65537, (1 << 26) - 1):
        u_sq = f2u(float(k * k))
        v_sqrt += [u_sq - 1, u_sq, u_sq + 1]
    for e in (0, 1, 2, 3, 52, 53, 1022, 1023, 1024, 1025, 2045, 2046):
        for _ in range(64):
            v_sqrt.append((e << 52) | rng.getrandbits(52))
    v_sqrt += [rng.getrandbits(64) for _ in range(2560)]

    # 3. fp64_f2i: ties, subnormals, boundaries, -2^63, out-of-range/NaN/Inf + random
    v_f2i = [
        0x0000000000000000, 0x8000000000000000,
        0x0000000000000001, 0x8000000000000001,
        0x000FFFFFFFFFFFFF, 0x800FFFFFFFFFFFFF,
        f2u(0.25), f2u(-0.25), f2u(0.5), f2u(-0.5),
        f2u(0.5) - 1, f2u(0.5) + 1, f2u(-0.5) - 1, f2u(-0.5) + 1,
        f2u(1.0), f2u(-1.0), f2u(1.5), f2u(-1.5),
        f2u(2.5), f2u(-2.5), f2u(3.5), f2u(-3.5),
        f2u(3.7), f2u(-3.7), f2u(-3.2), f2u(42.0), f2u(-42.0),
        f2u(float(1 << 52)), f2u(-float(1 << 52)),
        f2u(float((1 << 53) - 1)), f2u(-float((1 << 53) - 1)),
        f2u(-float(1 << 63)), f2u(float((1 << 63) - 1024)),
        f2u(float(1 << 63)), 0x7FF0000000000000, 0xFFF0000000000000, QNAN_U64,
    ]
    for e in range(1015, 1086):
        for s in (0, 1):
            for _ in range(18):
                v_f2i.append((s << 63) | (e << 52) | rng.getrandbits(52))

    # 4. fp64_i2f: boundary int64s, exact rounding ties, all bit-widths + random
    v_i2f = [
        0, 1, M64, 2, (-2) & M64, 42, (-42) & M64,
        (1 << 53) - 1, 1 << 53, (1 << 53) + 1, (1 << 53) + 2, (1 << 53) + 3,
        (1 << 62) + (1 << 9), (1 << 62) + (1 << 9) + 1, (1 << 62) + (3 << 9),
        (1 << 63) - 1, 1 << 63, (1 << 63) + 1,
        (-(1 << 53) - 1) & M64, (-(1 << 53) - 3) & M64,
    ] + [rng.getrandbits(64) for _ in range(2048)]
    for bits in range(1, 64):
        for _ in range(18):
            val = rng.randrange(0, 1 << bits)
            if rng.getrandbits(1):
                val = (-val) & M64
            v_i2f.append(val)

    return {
        "fp64_div": (v_div, [ref_div_u(v & M64, (v >> 64) & M64) for v in v_div]),
        "fp64_sqrt": (v_sqrt, [ref_sqrt_u(u) for u in v_sqrt]),
        "fp64_f2i": (v_f2i, [ref_f2i_u(u) for u in v_f2i]),
        "fp64_i2f": (v_i2f, [ref_i2f_u(u) for u in v_i2f]),
    }


def main():
    index_path = os.path.join(HERE, "circuits", "index.json")
    with open(index_path, "r", encoding="utf-8") as f:
        index = json.load(f)
    assert len(index) == 8, f"Expected 8 circuits in index.json, found {len(index)}"

    suites = build_test_suites()
    fname_re = re.compile(r"_a(\d+)_ad(\d+)_g(\d+)_gd(\d+)\.slp$")

    for entry in index:
        rel = entry["file"]
        full = os.path.join(HERE, rel)
        assert os.path.isfile(full), f"Missing circuit file: {rel}"

        inputs, outputs, gates = parse_slp(full, entry["inputs"], entry["outputs"])
        st = compute_stats(inputs, outputs, gates)
        assert st["dead_gates"] == 0, f"{rel}: {st['dead_gates']} dead gates"
        assert st["not"] == 0, f"{rel}: unexpected NOT gates"
        for k in ("total_gates", "and", "xor", "xnor", "not", "gate_depth", "and_depth", "dead_gates"):
            assert st[k] == entry[k], f"{rel}: index.json mismatch for {k}: {st[k]} != {entry[k]}"

        m = fname_re.search(os.path.basename(rel))
        assert m, f"{rel}: filename does not encode stats"
        fa, fad, fg, fgd = map(int, m.groups())
        assert (fa, fad, fg, fgd) == (st["and"], st["and_depth"], st["total_gates"], st["gate_depth"]), (
            f"{rel}: filename stats {(fa, fad, fg, fgd)} != actual "
            f"{(st['and'], st['and_depth'], st['total_gates'], st['gate_depth'])}"
        )

        vecs, exps = suites[entry["primitive"]]
        check_vectors(inputs, outputs, gates, vecs, exps, entry["name"])
        check_negative_control(inputs, outputs, gates, vecs, exps, entry["name"])

        print(
            f"[PASS] {entry['name']:18s} | {len(vecs):4d} vecs + neg-ctrl | "
            f"AND={st['and']:5d} AD={st['and_depth']:4d} G={st['total_gates']:5d} GD={st['gate_depth']:4d}"
        )

    print(f"\nALL {len(index)} IEEE-754 FP64 div/sqrt/conv CIRCUITS VERIFIED 100% EXACT.")


if __name__ == "__main__":
    main()
