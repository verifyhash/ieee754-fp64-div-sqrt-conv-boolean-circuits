# IEEE-754 Binary64 (FP64) Division, Square Root, and Int64 Conversion Zero-NOT Boolean Circuits (1.08x–26x Improvements vs Bristol Fashion)

Eight verified, zero-NOT, zero-dead-gate straight-line Boolean circuits over `{AND, XOR, XNOR}` implementing the remaining four **IEEE-754 binary64 (double-precision)** operations in the canonical **Bristol Fashion MPC-Circuits** suite (`fp64_div`, `fp64_sqrt`, `fp64_f2i`, `fp64_i2f`; [nigelsmart.github.io/MPC-Circuits](https://nigelsmart.github.io/MPC-Circuits/)), with exact `roundTiesToEven`, full subnormal support, `+-0` (including signed-zero preservation `sqrt(-0.0) = -0.0`), `+-Inf`, and canonical quiet `NaN` (`0x7FF8000000000000`).

All four IEEE-754 binary64 benchmarks in this release (`fp64_div`, `fp64_sqrt`, `fp64_f2i`, `fp64_i2f`) strictly improve on their Bristol Fashion counterparts across AND count, total gates, AND-depth, gate depth, and zero `NOT` gates (by `1.08x` to `26.24x` depending on primitive and metric). Together with our separate companion release `verifyhash/ieee754-fp64-boolean-circuits` (`fp64_eq`, `fp64_lt`, `fp64_floor`, `fp64_ceil`, `fp64_add`, `fp64_mul`; verified in that repository), this covers all 10 Bristol Fashion IEEE-754 binary64 benchmarks.

## Headline Improvements vs Bristol Fashion MPC-Circuits

All Bristol Fashion baseline metrics below were measured directly from the upstream `.txt` files (`FP-sqrt.txt`, `FP-div.txt`, `FP-i2f.txt`, `FP-f2i.txt`):

- **`fp64_sqrt` (IEEE-754 binary64 square root):**
  - `fp64_sqrt_min_and`: **`3,683` AND** (**`24.84x` smaller**, `-87,821` ANDs vs Bristol Fashion `91,504`), **`13,508` total gates** (**`15.66x` smaller** vs `211,524`), **`AD = 1,530`** (`4.25x` shallower vs `6,507`), **`GD = 4,578`** (`4.08x` shallower vs `18,683`), `0 NOT` (vs `19,900 INV`). Strictly dominates `FP-sqrt.txt` on every metric simultaneously.
  - `fp64_sqrt_min_ad`: **`9,340` AND** (`9.80x` smaller), **`21,071` gates** (`10.04x` smaller), **`AD = 350`** (**`18.59x` shallower** than `6,507`), **`GD = 712`** (**`26.24x` shallower** than `18,683`), `0 NOT`.
- **`fp64_div` (IEEE-754 binary64 division):**
  - `fp64_div_min_and`: **`7,923` AND** (**`10.38x` smaller**, `-74,346` ANDs vs `82,269`), **`31,171` gates** (**`5.90x` smaller** vs `184,007`), `AD = 3,028` (`1.20x` shallower vs `3,619`), `GD = 8,928` (vs `10,349`), `0 NOT` (vs `17,587 INV`). Strictly dominates `FP-div.txt`.
  - `fp64_div_min_ad`: **`21,044` AND** (`3.91x` smaller), **`46,536` gates** (`3.95x` smaller), **`AD = 447`** (**`8.10x` shallower** than `3,619`), **`GD = 905`** (**`11.44x` shallower** than `10,349`), `0 NOT`.
- **`fp64_i2f` (signed `int64 -> double`, exact `roundTiesToEven`):**
  - `fp64_i2f_min_and`: **`703` AND** (**`3.44x` smaller** vs `2,416`), **`1,979` gates** (`3.61x` smaller vs `7,136`), `AD = 145` (vs `206`), `GD = 416` (vs `555`), `0 NOT` (vs `1,115 INV`).
  - `fp64_i2f_min_ad`: **`920` AND** (`2.63x` smaller), **`2,071` gates** (`3.45x` smaller), **`AD = 39`** (**`5.28x` shallower**), **`GD = 62`** (**`8.95x` shallower**), `0 NOT`.
- **`fp64_f2i` (`double -> signed int64`, exact `roundTiesToEven` matching `FP-f2i.txt`):**
  - `fp64_f2i_min_and`: **`765` AND** (**`1.92x` smaller** vs `1,467`), **`2,009` gates** (`1.96x` smaller vs `3,932`), `AD = 87` (vs `94`), `GD = 235` (vs `273`), `0 NOT` (vs `840 INV`).
  - `fp64_f2i_min_ad`: **`1,017` AND** (`1.44x` smaller), **`2,132` gates** (`1.84x` smaller), **`AD = 37`** (**`2.54x` shallower**), **`GD = 59`** (**`4.63x` shallower**), `0 NOT`.


### Comparison Against `encryptogroup/ABY` (`fp_nostatus_*_64.aby`, Demmler et al. ACM CCS 2015)

In addition to Bristol Fashion (Archer, Atapoor, and Smart, LATINCRYPT 2021), `fp64_div` and `fp64_sqrt` compare favorably against the measured `encryptogroup/ABY` status-free 64-bit netlists (Demmler et al., ACM CCS 2015, Table 4):
- **`fp64_div`**: `fp64_div_min_ad` (`21,044` AND / `AD = 447` / `GD = 905`) strictly dominates ABY `fp_nostatus_div_64` (`22,741` NL / `AD = 994` / `GD = 1,895`) on both AND count (`1.08x` fewer) and AND-depth (`2.22x` shallower). `fp64_div_min_and` (`7,923` AND / `AD = 3,028`) achieves `2.87x` fewer ANDs than ABY at higher depth (a Pareto trade-off).
- **`fp64_sqrt`**: `fp64_sqrt_min_ad` (`9,340` AND / `AD = 350` / `GD = 712`) strictly dominates ABY `fp_nostatus_sqrt_64` (`12,706` NL / `AD = 557` / `GD = 1,050`) on both AND count (`1.36x` fewer) and AND-depth (`1.59x` shallower). `fp64_sqrt_min_and` (`3,683` AND / `AD = 1,530`) achieves `3.45x` fewer ANDs than ABY at higher depth (a Pareto trade-off).

## Complete Comparison Table

All metrics below are computed directly from `circuits/index.json` and the measured upstream Bristol Fashion `.txt` files:

| Circuit | I/O Bits | `#AND` (vs Bristol Fashion) | `AD` (vs BF) | Total Gates (vs BF) | `#NOT` (vs BF `INV`) | `GD` (vs BF) |
| --- | :---: | ---: | ---: | ---: | ---: | ---: |
| `fp64_f2i_min_and` | `64 -> 64` | **`765`** (`1.92x` vs `1,467`) | **`87`** (`1.08x` vs `94`) | `2,009` (`1.96x` vs `3,932`) | `0` (vs `840`) | `235` (`1.16x` vs `273`) |
| `fp64_f2i_min_ad` | `64 -> 64` | **`1,017`** (`1.44x` vs `1,467`) | **`37`** (`2.54x` vs `94`) | `2,132` (`1.84x` vs `3,932`) | `0` (vs `840`) | `59` (`4.63x` vs `273`) |
| `fp64_i2f_min_and` | `64 -> 64` | **`703`** (`3.44x` vs `2,416`) | **`145`** (`1.42x` vs `206`) | `1,979` (`3.61x` vs `7,136`) | `0` (vs `1,115`) | `416` (`1.33x` vs `555`) |
| `fp64_i2f_min_ad` | `64 -> 64` | **`920`** (`2.63x` vs `2,416`) | **`39`** (`5.28x` vs `206`) | `2,071` (`3.45x` vs `7,136`) | `0` (vs `1,115`) | `62` (`8.95x` vs `555`) |
| `fp64_div_min_and` | `128 -> 64` | **`7,923`** (`10.38x` vs `82,269`) | **`3,028`** (`1.20x` vs `3,619`) | `31,171` (`5.90x` vs `184,007`) | `0` (vs `17,587`) | `8,928` (`1.16x` vs `10,349`) |
| `fp64_div_min_ad` | `128 -> 64` | **`21,044`** (`3.91x` vs `82,269`) | **`447`** (`8.10x` vs `3,619`) | `46,536` (`3.95x` vs `184,007`) | `0` (vs `17,587`) | `905` (`11.44x` vs `10,349`) |
| `fp64_sqrt_min_and` | `64 -> 64` | **`3,683`** (`24.84x` vs `91,504`) | **`1,530`** (`4.25x` vs `6,507`) | `13,508` (`15.66x` vs `211,524`) | `0` (vs `19,900`) | `4,578` (`4.08x` vs `18,683`) |
| `fp64_sqrt_min_ad` | `64 -> 64` | **`9,340`** (`9.80x` vs `91,504`) | **`350`** (`18.59x` vs `6,507`) | `21,071` (`10.04x` vs `211,524`) | `0` (vs `19,900`) | `712` (`26.24x` vs `18,683`) |

> **I/O and IEEE-754 convention note:** All 64-bit IEEE-754 binary64 values use standard LSB-first little-endian bit layout (`bit 0..51 = fraction`, `bit 52..62 = biased exponent`, `bit 63 = sign`), and 64-bit signed integers use standard LSB-first two's complement. `fp64_div` concatenates `a[0..63] || b[0..63]`. All NaN outputs emit the canonical quiet NaN `0x7FF8000000000000` (IEEE-754-2019 permits any quiet NaN payload). `fp64_sqrt(-0.0)` preserves `-0.0` per IEEE-754. `fp64_f2i` implements IEEE-754 `roundTiesToEven` matching Bristol Fashion `FP-f2i.txt` across the full representable signed 64-bit integer domain `[-2^63, 2^63 - 1024]`, returning `INT64_MIN` (`0x8000000000000000`, the standard x86 `cvtsd2si` integer-indefinite sentinel) for out-of-range inputs, `+-Inf`, and `NaN`.

## Constructions and Attribution

> **Scope and attribution note:** These circuits instantiate established floating-point and binary arithmetic methods—IEEE-754 binary64 `roundTiesToEven`, divide-and-conquer leading-zero counting (`CLZ`), logarithmic barrel shifting with parallel sticky-bit aggregation, pre-aligned 54-step restoring binary division with exact remainder-OR sticky detection, triangular growing-width 53-step digit-by-digit binary square root exploiting parity non-tie rounding (`(2S+1)^2` is odd while `4*M*2^54` is even, eliminating sticky logic), and ripple-carry / Sklansky (1960) parallel-prefix adders—as concrete, verified zero-NOT `{AND, XOR, XNOR}` netlists strictly improving on Bristol Fashion `MPC-Circuits` (Smart et al.) across every circuit in this suite.

## Verification

Run the standalone, zero-dependency verifier (3,079 IEEE-754 vectors for `fp64_div` including the full `32x32` special-value grid, subnormals, subnormal/subnormal division, ties-to-even, overflow, and underflow; 3,393 vectors for `fp64_sqrt` including exact squares, `+-1 ULP` neighbors, subnormals, and signed `-0.0`; 2,593 vectors for `fp64_f2i`; 3,202 vectors for `fp64_i2f`; plus exact stat/filename checks and last-gate negative mutation controls):

```bash
python3 verify_fp64_div_sqrt_conv.py
sha256sum -c SHA256SUMS
```

## References

- IEEE, *IEEE Standard for Floating-Point Arithmetic*, IEEE Std 754-2019.
- N. P. Smart et al., *Bristol Fashion MPC Circuits* (`FP-div.txt`, `FP-sqrt.txt`, `FP-f2i.txt`, `FP-i2f.txt`), [https://nigelsmart.github.io/MPC-Circuits/](https://nigelsmart.github.io/MPC-Circuits/).
- D. Archer, S. Atapoor, and N. P. Smart, *The Cost of IEEE Arithmetic in Secure Computation*, LATINCRYPT 2021 (IACR ePrint 2021/054).
- D. Demmler, G. Dessouky, F. Koushanfar, A.-R. Sadeghi, T. Schneider, and S. Zeitouni, *Automated Synthesis of Optimized Circuits for Secure Computation*, ACM CCS 2015 (`encryptogroup/ABY/bin/circ`).
- P. Pullonen and S. Siim, *Combining Secret Sharing and Garbled Circuits for Efficient Private IEEE 754 Floating-Point Computations*, FC 2015 (IACR ePrint 2014/990).
- D. Rathee, A. Bhattacharya, R. Sharma, D. Gupta, N. Chandran, and A. Rastogi, *SecFloat: Accurate Floating-Point Meets Secure 2-Party Computation*, IEEE S&P 2022 (IACR ePrint 2022/322).
- J. Sklansky, *Conditional-Sum Addition Logic*, IRE Trans. Electronic Computers, EC-9(2):226–231, 1960.
- M. D. Ercegovac and T. Lang, *Digital Arithmetic*, Morgan Kaufmann, 2004 (digit-by-digit restoring division and square root).

## License

MIT License — see [LICENSE](LICENSE).
