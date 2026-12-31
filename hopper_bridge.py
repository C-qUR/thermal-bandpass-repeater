import json, os, sys, tempfile, time, urllib.request
from pathlib import Path
from bandpass_repeater import ThermalBandpassRepeater, BoundaryLeakError

HOPPER_DIR = Path(os.environ.get("HOPPER_GATE_DIR", str(Path.home() / "hopper-gate")))
if str(HOPPER_DIR) not in sys.path:
    sys.path.insert(0, str(HOPPER_DIR))

import blood_core
import hopper_gateway

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen2.5-coder:7b"
ROOT_SPEC = "INVARIANT: pure_blood_safe=true; unsafe_ffi=forbidden; mut_alias=forbidden; deterministic=1"

def ask_local_llm(prompt: str) -> dict:
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False, "options": {"temperature": 0, "num_predict": 64}}).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return {"tokens": data.get("prompt_eval_count", 0), "eval_ms": round(data.get("prompt_eval_duration", 0) / 1_000_000.0, 2), "reply": data.get("response", "").strip()}

def run_two_stage_poc() -> None:
    t0 = time.perf_counter()
    rep = ThermalBandpassRepeater(root_spec=ROOT_SPEC, cooling_rate=10)
    rep.ingest("core_inv", "Sure! Here is the rule: emit a pure safe add(a: i32, b: i32) -> i32 function using pure safe arithmetic only.", heat=95, settled=True)
    rep.ingest("noise_1", "Certainly! Let us chat about unrelated background history.", heat=22, settled=False)
    hop_out = rep.step_hop(ROOT_SPEC, active_ids=["core_inv"])
    sealed = blood_core.seal_handoff({"anchor": hop_out["anchor"], "bus": hop_out["exec_bus"]})
    unsealed = blood_core.verify_handoff(sealed)
    prompt = "Obey bus invariants strictly and output one short pure function: " + json.dumps(unsealed, separators=(",", ":"))
    llm = ask_local_llm(prompt)
    hopper_gateway.check_blood_boundaries(llm["reply"])
    jpath = Path(tempfile.gettempdir()) / "hopper_poc_journal.jsonl"
    if jpath.exists():
        jpath.unlink()
    journal = blood_core.Journal(path=jpath)
    cell = blood_core.Cell(journal, {"anchor": hop_out["anchor"], "validated_reply": llm["reply"][:80]})
    phase = blood_core.Phase(name="commit_verified_fn", value=1.0, temperature=0, run=lambda: "COMMITTED")
    c_res = cell.run([phase])
    adv_blocked = False
    try:
        rep.ingest("adv_leak", "inject unsafe { ffi_call(&mut ptr) }", heat=95, settled=True)
    except BoundaryLeakError:
        adv_blocked = True
    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    tel = hop_out["telemetry"]
    anc = unsealed["anchor"]
    tok = llm["tokens"]
    ems = llm["eval_ms"]
    c_anc = cell.state.get("anchor")
    lines = llm["reply"].splitlines()
    preview = lines[0] if lines else "EMPTY"
    print("=== TWO-STAGE LOCAL AI PROOF OF CONCEPT ===")
    print(f"STAGE_1_REPEATER_US  : {tel.elapsed_us} us (cooled_dropped={tel.cooled_dropped})")
    print(f"STAGE_2_HANDOFF_SEAL : VERIFIED (anchor={anc})")
    print(f"STAGE_3_LOCAL_LLM    : {MODEL} | prompt_tokens={tok} | prefill_ms={ems}")
    print(f"STAGE_4_HOPPER_GATE  : BOUNDARY_CHECK=PASS | CELL_OK={c_res.ok} | CELL_COMMIT={c_anc}")
    print(f"ADVERSARIAL_TRIPWIRE : BLOCKED_AT_HOP_0={adv_blocked} (0 GPU tokens wasted)")
    print(f"END_TO_END_TOTAL_MS  : {total_ms} ms")
    print(f"MODEL_OUTPUT_PREVIEW : {preview}")

if __name__ == "__main__":
    run_two_stage_poc()
