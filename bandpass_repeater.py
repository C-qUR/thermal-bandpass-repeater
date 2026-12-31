import hashlib, json, re, time
from dataclasses import dataclass
from typing import Dict, List, Any

class AnchorDriftError(Exception):
    pass

class BoundaryLeakError(Exception):
    pass

@dataclass
class SignalSlot:
    slot_id: str
    content: str
    heat: int
    settled: bool = False
    hops_idle: int = 0

@dataclass
class RepeaterTelemetry:
    hop: int
    raw_chars: int
    emitted_chars: int
    draft_routed: int
    bus_emitted: int
    cooled_dropped: int
    elapsed_us: float

class ThermalBandpassRepeater:
    UNSAFE_PATTERNS = (r"\bunsafe\b", r"\bffi\b", r"&mut\b", r"ctypes\.", r"__import__")

    def __init__(self, root_spec: str, cooling_rate: int = 8):
        self.root_spec = root_spec
        self.root_hash = hashlib.sha256(root_spec.encode("utf-8")).hexdigest()
        self.cooling_rate = cooling_rate
        self.slots: Dict[str, SignalSlot] = {}
        self.history: List[RepeaterTelemetry] = []

    def verify_anchor(self, current_spec: str) -> None:
        digest = hashlib.sha256(current_spec.encode("utf-8")).hexdigest()
        if digest != self.root_hash:
            raise AnchorDriftError(f"Root anchor mismatch: expected {self.root_hash[:12]}, got {digest[:12]}")

    def _strip_noise(self, text: str) -> str:
        cleaned = re.sub(r"^(?:(?:sure|certainly|here is|as an ai|note that)[:!,.\s-]+)+", "", text.strip(), flags=re.I)
        return re.sub(r"\s+", " ", cleaned).strip()

    def _check_boundary(self, text: str) -> None:
        for pat in self.UNSAFE_PATTERNS:
            if re.search(pat, text, flags=re.I):
                raise BoundaryLeakError(f"Blocked boundary leak matching pattern: {pat}")

    def ingest(self, slot_id: str, raw_text: str, heat: int, settled: bool = False) -> None:
        self._check_boundary(raw_text)
        cleaned = self._strip_noise(raw_text)
        if not cleaned:
            return
        self.slots[slot_id] = SignalSlot(slot_id=slot_id, content=cleaned, heat=max(0, min(100, heat)), settled=settled, hops_idle=0)

    def step_hop(self, current_spec: str, active_ids: List[str] = None) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self.verify_anchor(current_spec)
        active_set = set(active_ids or [])
        raw_chars = sum(len(s.content) for s in self.slots.values())
        draft_band, exec_bus, to_drop = [], [], []
        for sid, slot in self.slots.items():
            if sid not in active_set:
                slot.hops_idle += 1
                slot.heat = max(0, slot.heat - self.cooling_rate)
            if slot.heat < 20:
                to_drop.append(sid)
            elif 40 <= slot.heat <= 84 and not slot.settled:
                draft_band.append({"id": sid, "heat": slot.heat, "payload": slot.content})
            elif slot.heat >= 85 or (slot.settled and slot.heat >= 20):
                exec_bus.append({"id": sid, "heat": slot.heat, "payload": slot.content})
        for sid in to_drop:
            del self.slots[sid]
        emitted_payload = json.dumps({"anchor": self.root_hash[:16], "bus": exec_bus}, separators=(",", ":"))
        elapsed_us = (time.perf_counter() - t0) * 1_000_000.0
        tel = RepeaterTelemetry(
            hop=len(self.history) + 1,
            raw_chars=raw_chars,
            emitted_chars=len(emitted_payload),
            draft_routed=len(draft_band),
            bus_emitted=len(exec_bus),
            cooled_dropped=len(to_drop),
            elapsed_us=round(elapsed_us, 2),
        )
        self.history.append(tel)
        return {"anchor": self.root_hash[:16], "draft_band": draft_band, "exec_bus": exec_bus, "telemetry": tel}

def run_10_hop_benchmark() -> Dict[str, Any]:
    root = "INVARIANT: zero_std_drift=true; max_alloc=0; deterministic_bus=1"
    rep = ThermalBandpassRepeater(root_spec=root, cooling_rate=10)
    rep.ingest("inv_core", root, heat=95, settled=True)
    rep.ingest("hyp_opt", "Explore lock-free ring buffer layout for stage 2", heat=65, settled=False)
    unanchored_stream = root
    total_unanchored_chars, total_emitted_chars = 0, 0
    for hop in range(1, 11):
        chatter = f"Sure! Here is a verbose agent reflection for hop {hop} repeating prior context and speculative notes."
        unanchored_stream += " | " + chatter
        total_unanchored_chars += len(unanchored_stream)
        rep.ingest(f"chatter_{hop}", chatter, heat=25, settled=False)
        out = rep.step_hop(root, active_ids=["inv_core"])
        total_emitted_chars += out["telemetry"].emitted_chars
    reduction_pct = round((1.0 - (total_emitted_chars / max(1, total_unanchored_chars))) * 100.0, 2)
    retained = any(x["id"] == "inv_core" for x in out["exec_bus"])
    return {"hops": 10, "anchor_retained": retained, "reduction_pct": reduction_pct, "final_slots": len(rep.slots)}
