import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from core.chrono_engine import ChronoEngine
from core.models import ObservationSignal


class MultiAgentReconciler:
    VALID_SOURCES = {"measured", "user_declared", "inferred", "external"}

    def __init__(self, engine: ChronoEngine, manifest_path: str | None = None):
        self.engine = engine
        if manifest_path is None:
            env_manifest = os.environ.get("FIDUSYS_MANIFEST_PATH")
            if env_manifest:
                manifest_path = env_manifest
            else:
                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                manifest_path = os.path.join(base_dir, "state_manifest.json")
        self.manifest_path = manifest_path

    @staticmethod
    def compute_canonical_hash(data: dict[str, Any]) -> str:
        items = []
        for k in sorted(data.keys()):
            v = data[k]
            items.append(f"{k}={json.dumps(v, sort_keys=True, ensure_ascii=False)}")
        raw = "&".join(items)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def compute_markdown_sha256(content: str) -> str:
        cleaned = re.sub(r"(?im)^.*(?:SHA256|content_sha256):.*$", "", content).replace(
            "\r\n", "\n"
        )
        return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()

    def export_canonical_manifest(self) -> str:
        proj = self.engine.get_projection()
        state_map: dict[str, Any] = {}
        for k, item in proj.items():
            state_map[k] = {
                "value": item.value,
                "confidence": item.confidence,
                "source": item.source,
                "version": item.version,
            }

        sha = self.compute_canonical_hash(state_map)
        manifest_doc = {
            "manifest_version": "3.2",
            "state_hash": sha,
            "state": state_map,
        }

        os.makedirs(os.path.dirname(os.path.abspath(self.manifest_path)), exist_ok=True)
        with open(self.manifest_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest_doc, f, indent=2, ensure_ascii=False)
            f.write("\n")
        return sha

    def index_knowledge_artifacts(self, project_root: str | None = None) -> int:
        root_dir = (
            Path(project_root)
            if project_root
            else Path(__file__).resolve().parent.parent.parent
        )
        local_proj = self.engine.get_projection()
        targets: list[tuple[str, Path]] = []

        cs_dir = root_dir / ".fidusys" / "cheatsheets"
        if cs_dir.is_dir():
            for p in sorted(cs_dir.glob("*.md")):
                slug = p.stem.replace("-", "_").replace(".", "_")
                targets.append((f"knowledge.cheatsheet.{slug}", p))

        gui_dir = root_dir / "APPS_GUI_GUIDES"
        if gui_dir.is_dir():
            for p in sorted(gui_dir.rglob("*.md")):
                if "_assets" in p.parts:
                    continue
                rel = p.relative_to(gui_dir).with_suffix("").as_posix()
                slug = rel.replace("/", ".").replace("-", "_")
                targets.append((f"gui.guide.{slug}", p))

        indexed = 0
        for entity_id, path in targets:
            sha = self.compute_markdown_sha256(path.read_text(encoding="utf-8"))
            key = f"{entity_id}.sha256"
            existing = local_proj.get(key)
            if existing is not None and existing.value == sha:
                continue
            obs = ObservationSignal(
                entity_id=entity_id,
                attribute="sha256",
                value=sha,
                source="measured",
                confidence=1.0,
                trace_id="reconcile_knowledge_index",
            )
            ok, _, _ = self.engine.commit_observation(obs, -1)
            if ok:
                indexed += 1

        expected_keys = {f"{entity_id}.sha256" for entity_id, _ in targets}
        stale_keys = [
            k
            for k in local_proj
            if k.endswith(".sha256")
            and (k.startswith("knowledge.cheatsheet.") or k.startswith("gui.guide."))
            and k not in expected_keys
        ]
        removed = 0
        if stale_keys:
            with self.engine.connection() as conn:
                conn.execute("BEGIN IMMEDIATE;")
                try:
                    for sk in stale_keys:
                        ent, attr = sk.rsplit(".", 1)
                        conn.execute(
                            "DELETE FROM state_projection WHERE entity_id = ? AND attribute = ?",
                            (ent, attr),
                        )
                        removed += 1
                    conn.execute("COMMIT;")
                except Exception:
                    conn.execute("ROLLBACK;")
                    raise

        if indexed > 0 or removed > 0 or not os.path.exists(self.manifest_path):
            self.export_canonical_manifest()
        return indexed

    def reconcile_incoming_manifest(self) -> tuple[int, int, list[str]]:
        if not os.path.exists(self.manifest_path):
            self.export_canonical_manifest()
            return 0, 0, []

        with open(self.manifest_path, "r", encoding="utf-8") as f:
            try:
                manifest = json.load(f)
            except Exception as e:
                return 0, 0, [f"CORRUPTED_MANIFEST_JSON: {e!s}"]

        ext_state = manifest.get("state", {})
        ext_hash = manifest.get("state_hash", "")
        calc_hash = self.compute_canonical_hash(ext_state)

        if not ext_hash or ext_hash != calc_hash:
            return (
                0,
                0,
                [
                    "CHECKSUM_MISMATCH: Manifest missing hash, tampered, or partially downloaded"
                ],
            )

        local_proj = self.engine.get_projection()
        applied = 0
        conflicts = 0
        notes: list[str] = []

        for k, ext_val in ext_state.items():
            if "." not in k:
                continue
            ent, attr = k.rsplit(".", 1)
            raw_src = ext_val.get("source", "external")
            inc_src = raw_src if raw_src in self.VALID_SOURCES else "external"

            if k not in local_proj:
                conf = float(ext_val.get("confidence", 0.5))
                adj_conf = round(conf * 0.8, 3) if inc_src == "external" else conf
                obs = ObservationSignal(
                    entity_id=ent,
                    attribute=attr,
                    value=ext_val["value"],
                    source="external" if inc_src == "external" else inc_src,
                    confidence=adj_conf,
                    trace_id="reconcile_import",
                )
                ok, _, _ = self.engine.commit_observation(obs, 0)
                if ok:
                    applied += 1
            else:
                loc = local_proj[k]
                if loc.source == "measured" and inc_src != "measured":
                    conflicts += 1
                    notes.append(f"Conflict: retained local verified fact for {k}")
                elif ext_val.get("version", 0) > loc.version:
                    obs = ObservationSignal(
                        entity_id=ent,
                        attribute=attr,
                        value=ext_val["value"],
                        source=inc_src,
                        confidence=float(ext_val.get("confidence", 0.5)),
                        trace_id="reconcile_update",
                    )
                    ok, _, msg = self.engine.commit_observation(obs, loc.version)
                    if ok and not msg.startswith("Ignored:"):
                        applied += 1
                    elif ok and msg.startswith("Ignored:"):
                        conflicts += 1
                        notes.append(f"Conflict: retained local {loc.source} fact for {k}")

        if applied > 0 or not os.path.exists(self.manifest_path):
            self.export_canonical_manifest()
        return applied, conflicts, notes
