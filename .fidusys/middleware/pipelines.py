import hashlib
import json
import re
import subprocess
import time
from typing import Any

from core.config_loader import get_bounds, get_confidence_weights
from core.models import IngestionContext, ProbeDispatchContext


class EphemeralTelemetryRingBuffer:
    def __init__(self, capacity: int = 256):
        self.capacity = capacity
        self.buffer: list[dict[str, Any]] = []
        self.index = 0
        self.suppression_counts: dict[str, int] = {}

    def record_suppression(self, signal_hash: str):
        self.suppression_counts[signal_hash] = (
            self.suppression_counts.get(signal_hash, 0) + 1
        )
        item = {
            "hash": signal_hash,
            "timestamp": time.time(),
            "count": self.suppression_counts[signal_hash],
        }
        if len(self.buffer) < self.capacity:
            self.buffer.append(item)
        else:
            self.buffer[self.index] = item
            self.index = (self.index + 1) % self.capacity


class InboundIngestionPipeline:
    def __init__(self, ring_buffer: EphemeralTelemetryRingBuffer):
        self.ring_buffer = ring_buffer
        self.recent_hashes: dict[str, float] = {}

    def execute(self, ctx: IngestionContext) -> IngestionContext:
        ansi_escape = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
        clean_text = (
            ansi_escape.sub("", ctx.raw_payload)
            .replace("\ufeff", "")
            .replace("\x00", "")
            .strip()
        )

        extracted_dict = None
        try:
            extracted_dict = json.loads(clean_text)
        except Exception:
            match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", clean_text, re.DOTALL)
            if match:
                try:
                    extracted_dict = json.loads(match.group(1))
                except Exception:
                    pass
            if not extracted_dict:
                decoder = json.JSONDecoder()
                for idx, ch in enumerate(clean_text):
                    if ch == "{":
                        try:
                            obj, _ = decoder.raw_decode(clean_text, idx)
                            if isinstance(obj, dict):
                                extracted_dict = obj
                                break
                        except Exception:
                            continue

        if not extracted_dict or not isinstance(extracted_dict, dict):
            ctx.errors.append("NO_STRUCTURED_JSON_EXTRACTED")
            return ctx

        standard_keys = {"entity_id", "attribute", "value", "source", "confidence", "trace_id"}
        ctx.entity_id = extracted_dict.get("entity_id", "unknown.entity")
        ctx.attribute = extracted_dict.get("attribute", "status")
        ctx.value = extracted_dict.get("value", None)
        ctx.source = extracted_dict.get("source", "measured")
        raw_conf = float(extracted_dict.get("confidence", 1.0))
        ctx.trace_id = extracted_dict.get("trace_id", f"tr_{int(time.time() * 1000)}")
        ctx.metadata = {k: v for k, v in extracted_dict.items() if k not in standard_keys}

        debounce_sec = float(get_bounds().get("debounce_window_ms", 250)) / 1000.0
        sig_hash = hashlib.sha256(
            f"{ctx.entity_id}:{ctx.attribute}:{json.dumps(ctx.value, sort_keys=True, ensure_ascii=False)}".encode()
        ).hexdigest()
        now = time.time()
        if sig_hash in self.recent_hashes and (
            now - self.recent_hashes[sig_hash] < debounce_sec
        ):
            ctx.is_suppressed = True
            self.ring_buffer.record_suppression(sig_hash)
            ctx.suppression_count = self.ring_buffer.suppression_counts.get(sig_hash, 1)
            return ctx
        self.recent_hashes[sig_hash] = now

        weights = get_confidence_weights()
        multiplier = float(weights.get(ctx.source, weights.get("doubt_floor", 0.3)))
        ctx.confidence = round(max(0.1, min(1.0, raw_conf * multiplier)), 3)

        if not ctx.entity_id or not ctx.attribute or ctx.value is None:
            ctx.errors.append("SCHEMA_CONTRACT_VIOLATION_MISSING_FIELDS")

        return ctx


class OutboundProbeDispatchPipeline:
    DANGEROUS_PATTERNS = [
        r"rm\s+-rf\s+/",
        r"\bmkfs\b",
        r"\bformat\s+[a-z]:(?:\s|$|/)",
        r"\bFormat-Volume\b",
        r"\bRemove-Partition\b",
        r"\bInitialize-Disk\b",
        r"\bdiskpart\b(?:\s|$)",
        r"\bClear-Disk\b",
        r"\bbcdedit\s+/delete\b",
        r"\bbcdboot\s+.*\/f\s+(?:BIOS|UEFI)(?:\s|$)",
        r"\breg\s+delete\s+HKLM[:\\]",
        r"Remove-ItemProperty\s+.*HKLM:",
        r"\bsc\s+delete\b",
        r"\bRemove-Service\b",
        r"\bRemove-NetIPAddress\b",
        r"\bRemove-NetRoute\b",
        r"\bRemove-LocalUser\b",
        r"drop\s+database",
        r"\b(?:Invoke-Expression|iex)\b",
        r":\(\)\{\s*:\|:&\s*\};:",
    ]

    def execute(self, ctx: ProbeDispatchContext) -> ProbeDispatchContext:
        cmd = ctx.probe.shell_command

        for p in self.DANGEROUS_PATTERNS:
            if re.search(p, cmd, re.IGNORECASE):
                ctx.errors.append(
                    f"CRITICAL_SECURITY_VIOLATION: Command blocked by safety auditor: {cmd}"
                )
                ctx.fallback_prompt = "Запуск заблокирован политикой безопасности."
                return ctx

        if ctx.user_policies.get("policy.no_admin_elevation", True):
            if re.search(r"\b(?:sudo|gsudo|runas)\b|Start-Process\b.*-Verb\s+[\x27\"]?RunAs[\x27\"]?", cmd, re.IGNORECASE):
                ctx.errors.append(
                    "POLICY_BLOCK: Administrative elevation disallowed by UserPolicy"
                )
                ctx.fallback_prompt = f"Команда требует прав sudo/admin, что запрещено вашей политикой: {cmd}"
                return ctx

        if not ctx.auto_terminal_allowed:
            ctx.fallback_prompt = self._build_fallback(ctx.probe)
            return ctx

        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=ctx.probe.timeout_ms / 1000.0,
            )
            ctx.exit_code = proc.returncode
            ctx.output_payload = (
                proc.stdout if proc.returncode == 0 else (proc.stdout or proc.stderr)
            )
            if proc.returncode != 0:
                ctx.errors.append(
                    f"Probe execution error (exit_code={proc.returncode})"
                )
                ctx.fallback_prompt = self._build_fallback(ctx.probe)
        except subprocess.TimeoutExpired:
            ctx.is_timed_out = True
            ctx.errors.append(f"Probe execution TIMEOUT (> {ctx.probe.timeout_ms} ms)")
            ctx.fallback_prompt = self._build_fallback(ctx.probe)
        except Exception as e:
            ctx.errors.append(f"Execution driver failure: {e!s}")
            ctx.fallback_prompt = self._build_fallback(ctx.probe)

        return ctx

    def _build_fallback(self, probe) -> str:
        return (
            "### ТРЕБУЕТСЯ РУЧНОЕ ВЫПОЛНЕНИЕ ЗОНДА (Fallback-контур)\n"
            "Команда для выполнения в терминале:\n"
            f"```bash\n{probe.shell_command}\n```\n\n"
            "После выполнения скопируйте вывод в блок JSON:\n"
            "```json\n{\n"
            f'  "entity_id": "{probe.target_entity}",\n'
            f'  "attribute": "{probe.target_attribute}",\n'
            '  "value": "<ВСТАВЬТЕ_РЕЗУЛЬТАТ>",\n'
            '  "source": "measured",\n'
            '  "confidence": 1.0\n'
            "}\n```"
        )
