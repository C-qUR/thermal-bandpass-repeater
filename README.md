# thermal-bandpass-repeater

Zero-dependency Python standard-library multi-stage thermal bandpass bus adapter for multi-agent LLM pipelines.

## Two-Stage Defense-in-Depth (`thermal-bandpass-repeater` + `hopper-gate`)
- **Stage A -- `thermal-bandpass-repeater` (Hop-0 Signal Conditioning):** Enforces SHA-256 root anchor lock (`AnchorDriftError`), strips conversational bloat, blocks pre-GPU boundary leaks (`BoundaryLeakError`), and locks bus payloads to O(1) constant token footprint in ~15 us on CPU.
- **Stage B -- `hopper-gate` (Cryptographic Handoff & Compiler/AST Promotion Gate):** Seals bus payloads via `blood_core.seal_handoff`, verifies generated replies with `hopper_gateway.check_blood_boundaries`, and commits state transitions through `blood_core.Cell` with O(1) snapshot rollback.

## Multi-Stage Bandpass Architecture
1. **Root Anchor Lock:** SHA-256 verification against the frozen root specification (`AnchorDriftError` on drift).
2. **Stage 1 (Step-Down Noise Filter, `heat >= 20`):** Strips conversational filler, blocks unsafe/FFI/`&mut` boundary leaks (`BoundaryLeakError`), and cools idle slots.
3. **Stage 2 (Exploratory Draft Band, `40 <= heat <= 84`):** Routes unsettled hypotheses to a low-power draft band.
4. **Stage 3 (Execution Invariant Bus, `heat >= 85` or settled `heat >= 20`):** Emits compact, deterministic JSON invariants with the 16-char root anchor hash.
5. **10-Hop Anti-Drift Benchmark:** Measures cumulative unanchored stream bloat against deterministic bandpass bus retention across 10 sequential hops.

## Live Local Hardware Proof (`qwen2.5-coder:7b` via Ollama)
Measured on AMD Ryzen 7 9850X3D + AMD Radeon RX 9070 XT (5-hop A/B run via `ollama_live_proof.py`):

| Hop | Unanchored Tokens | Bandpass Bus Tokens | Token Savings | Raw Prefill (ms) | Bus Prefill (ms) | CPU Overhead (us) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 85 | 95 | -11.8% | 81.55 | 30.78 | 18.20 |
| 2 | 110 | 95 | +13.6% | 17.60 | 9.94 | 40.50 |
| 3 | 135 | 95 | +29.6% | 18.45 | 9.87 | 24.10 |
| 4 | 160 | 95 | +40.6% | 18.44 | 9.93 | 24.10 |
| 5 | 185 | 95 | +48.6% | 18.54 | 9.88 | 25.90 |
| **Total** | **675** | **475** | **+29.63%** | **154.58 ms** | **70.40 ms (-54.5%)** | **132.80 us** |

### End-to-End Two-Stage PoC (`hopper_bridge.py`)
- **Stage 1 Repeater:** `14.6 us` (`cooled_dropped=1`)
- **Stage 2 Handoff Seal:** `VERIFIED` (`anchor=726cc10ed29aff83`)
- **Stage 3 Local LLM (`qwen2.5-coder:7b`):** `105` prompt tokens, `33.68 ms` prefill
- **Stage 4 `hopper-gate` Commit:** `BOUNDARY_CHECK=PASS`, `CELL_OK=True`
- **Adversarial Leak Tripwire:** `BLOCKED_AT_HOP_0=True` (`0` GPU tokens wasted)

## Quickstart
```bash
# Run offline deterministic unit test suite
python -m unittest -v test_bandpass_repeater.py

# Run live A/B hardware benchmark against local Ollama
python ollama_live_proof.py

# Run end-to-end two-stage PoC with hopper-gate
python hopper_bridge.py
```

## Intellectual Property & License
Architecture and implementation authored by C-qUR. Released under the MIT License.
