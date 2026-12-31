import json, time, urllib.request
from bandpass_repeater import ThermalBandpassRepeater

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen2.5-coder:7b"
ROOT_SPEC = "INVARIANT: language=C20; zero_heap_alloc=true; deterministic_bus=1; max_latency_us=500"

def call_ollama(prompt: str) -> dict:
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False, "options": {"temperature": 0, "num_predict": 32}}).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return {"tokens": data.get("prompt_eval_count", 0), "eval_ms": round(data.get("prompt_eval_duration", 0) / 1_000_000.0, 2), "text": data.get("response", "").strip()}

def run_live_proof(hops: int = 5) -> None:
    rep = ThermalBandpassRepeater(root_spec=ROOT_SPEC, cooling_rate=10)
    rep.ingest("inv_core", ROOT_SPEC, heat=95, settled=True)
    rolling = ROOT_SPEC
    raw_tokens, bus_tokens = 0, 0
    raw_ms, bus_ms, cpu_us = 0.0, 0.0, 0.0
    print(f"MODEL={MODEL} | HOPS={hops}")
    print("HOP | RAW_TOK | BUS_TOK | TOK_SAVED | RAW_PREFILL_MS | BUS_PREFILL_MS | REPEATER_US")
    for h in range(1, hops + 1):
        chatter = f"Sure! Here is a verbose agent reflection for hop {h} summarizing prior steps, speculative notes, and redundant context."
        rolling += " | " + chatter
        rep.ingest(f"chatter_{h}", chatter, heat=25, settled=False)
        out = rep.step_hop(ROOT_SPEC, active_ids=["inv_core"])
        us = out["telemetry"].elapsed_us
        cpu_us += us
        r_res = call_ollama(f"Verify invariant and reply OK: {rolling}")
        bus_payload = json.dumps({"anchor": out["anchor"], "bus": out["exec_bus"]}, separators=(",", ":"))
        b_res = call_ollama(f"Verify invariant and reply OK: {bus_payload}")
        rt, bt = r_res["tokens"], b_res["tokens"]
        rm, bm = r_res["eval_ms"], b_res["eval_ms"]
        raw_tokens += rt
        bus_tokens += bt
        raw_ms += rm
        bus_ms += bm
        saved_pct = round((1.0 - (bt / max(1, rt))) * 100.0, 1)
        print(f"{h:>3} | {rt:>7} | {bt:>7} | {saved_pct:>8.1f}% | {rm:>14.2f} | {bm:>14.2f} | {us:>11.2f}")
    tot_saved = round((1.0 - (bus_tokens / max(1, raw_tokens))) * 100.0, 2)
    print("-" * 82)
    print(f"TOTAL_RAW_TOKENS={raw_tokens} | TOTAL_BUS_TOKENS={bus_tokens} | TOKEN_REDUCTION={tot_saved}%")
    print(f"TOTAL_RAW_PREFILL_MS={round(raw_ms, 2)} | TOTAL_BUS_PREFILL_MS={round(bus_ms, 2)} | TOTAL_CPU_OVERHEAD_US={round(cpu_us, 2)}")

if __name__ == "__main__":
    run_live_proof(5)
