# thermal-bandpass-repeater

Zero-dependency Python standard-library multi-stage thermal bandpass bus adapter for multi-agent LLM pipelines.

## Problem: Multi-Agent Infinite Mirror Context Rot
- Passing raw text summaries across sequential agent hops acts like two mirrors facing each other: each lossy reflection strips exact invariants while compounding conversational bloat.
- A single dropped invariant or leaked boundary reference at Hop 0 compounds downstream into massive token bloat and GPU retry cascades.
- Unlike 150-600 MB orchestration frameworks that add extra LLM calls per hop, `bandpass_repeater.py` (<25 KB, 0 third-party dependencies) runs on CPU in microseconds and cuts downstream bus payloads by 70%+.

## Multi-Stage Bandpass Architecture
1. **Root Anchor Lock:** SHA-256 verification against the frozen root specification (`AnchorDriftError` on drift).
2. **Stage 1 (Step-Down Noise Filter, `heat >= 20`):** Strips conversational filler, blocks unsafe/FFI/`&mut` boundary leaks (`BoundaryLeakError`), and cools idle slots.
3. **Stage 2 (Exploratory Draft Band, `40 <= heat <= 84`):** Routes unsettled hypotheses to a low-power draft band.
4. **Stage 3 (Execution Invariant Bus, `heat >= 85` or settled `heat >= 20`):** Emits compact, deterministic JSON invariants with the 16-char root anchor hash.
5. **10-Hop Anti-Drift Benchmark:** Measures cumulative unanchored stream bloat against deterministic bandpass bus retention across 10 sequential hops.

## Quickstart
```bash
python -m unittest -v test_bandpass_repeater.py
```

## Intellectual Property & License
Architecture and implementation authored by C-qUR. Released under the MIT License.
