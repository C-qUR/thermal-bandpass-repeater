# thermal-bandpass-repeater

Zero-dependency Python standard-library multi-stage thermal bandpass bus adapter for multi-agent LLM pipelines.

## Problem: Multi-Agent Infinite Mirror Context Rot
- Passing raw text summaries across sequential agent hops acts like two mirrors facing each other: each lossy reflection strips exact invariants while compounding conversational bloat.
- A single dropped invariant or leaked boundary reference at Hop 0 compounds downstream into massive token bloat and GPU retry cascades.
- Unlike 150-600 MB orchestration frameworks that add extra LLM calls per hop, `bandpass_repeater.py` (<25 KB, 0 third-party dependencies) runs on CPU in microseconds and locks downstream bus payloads to O(1) constant size.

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

## Quickstart
```bash
# Run offline deterministic unit test suite
python -m unittest -v test_bandpass_repeater.py

# Run live A/B hardware benchmark against local Ollama
python ollama_live_proof.py
```

## Intellectual Property & License
Architecture and implementation authored by C-qUR. Released under the MIT License.
