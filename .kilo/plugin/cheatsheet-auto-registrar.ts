import type { Plugin } from "@kilocode/plugin";
import * as fs from "fs";
import * as path from "path";
import * as crypto from "crypto";

const callFilePaths = new Map<string, string>();
const HEADER_PAIRS: Array<[string, string]> = [
    ["## Симптомы", "## Symptoms"],
    ["## Первопричина", "## Root Cause"],
    ["## Экспресс-команда", "## Express CLI"],
    ["## Пошаговое решение", "## Step-by-step Solution"],
    ["## Критерий верификации", "## Verification Criteria"],
    ["## Провенанс", "## Provenance"], ["## Провананс", "## Provenance"]
];

const GUI_META_KEYS = ["title:", "doc_id:", "author_agent:", "hash_registry:", "status:"];
const HOST_CMD_PATTERN = /\b(?:vnetlib64\.exe|vmware-networks|netsh|diskpart|bcdboot|bcdedit|reg|sc|Format-Volume|Clear-Disk|Remove-Partition|Initialize-Disk)\b/i;

function computeCanonicalContentHash(content: string): string {
    const cleaned = content
        .replace(/^.*(?:SHA256|content_sha256):.*$/gim, "")
        .replace(/\r\n/g, "\n");
    return crypto.createHash("sha256").update(cleaned, "utf8").digest("hex");
}

function validateAndHash(absPath: string): { valid: boolean; sha256: string; warnings: string[] } {
    const content = fs.readFileSync(absPath, "utf8");
    const sha256 = computeCanonicalContentHash(content);
    const norm = absPath.replace(/\\/g, "/");
    const warnings: string[] = [];

    if (norm.includes("/.fidusys/cheatsheets/")) {
        const missing = HEADER_PAIRS
            .filter(([ru, en]) => !content.includes(ru) && !content.includes(en))
            .map(([ru, en]) => `${ru} / ${en}`);
        if (missing.length > 0) warnings.push(`Missing sections: ${missing.join(", ")}`);
    } else if (norm.includes("/APPS_GUI_GUIDES/")) {
        const base = path.basename(norm);
        const isServiceDoc =
            base === "AGENTS.md" ||
            base === "DOCS_STANDARD.md" ||
            norm.endsWith("/APPS_GUI_GUIDES/index.md") ||
            norm.includes("/_workflows/") ||
            norm.includes("/_learning/");

        if (!isServiceDoc) {
            const missingMeta = GUI_META_KEYS.filter((k) => !content.includes(k));
            if (missingMeta.length > 0) warnings.push(`Missing frontmatter: ${missingMeta.join(", ")}`);

            if (/^status:\s*['"]?verified/im.test(content)) {
                const refMatch = content.match(/^source_ref:\s*['"]?([^\r\n'"]+)/im);
                if (!refMatch) {
                    warnings.push("status=verified requires source_ref screenshot path");
                } else {
                    const imgPath = path.resolve(path.dirname(absPath), refMatch[1].trim());
                    if (!fs.existsSync(imgPath)) {
                        warnings.push(`Missing screenshot file: ${refMatch[1].trim()}`);
                    }
                }
            }
            if (HOST_CMD_PATTERN.test(content) && !content.includes("[MANUAL HOST EXECUTION ONLY]")) {
                warnings.push("Host CLI detected without [MANUAL HOST EXECUTION ONLY] safety tag (M11)");
            }
        }
    }
    return { valid: warnings.length === 0, sha256, warnings };
}

const CheatsheetAutoRegistrar: Plugin = async () => ({
    "tool.execute.before": async (input: any, output: any) => {
        if ((input?.tool === "edit" || input?.tool === "write" || input?.tool === "apply_patch") && input?.callID) {
            const fp = String(output?.args?.filePath || output?.args?.path || "");
            if (fp) callFilePaths.set(String(input.callID), fp);
        }
    },
    "tool.execute.after": async (input: any, output: any) => {
        if (input?.tool !== "edit" && input?.tool !== "write" && input?.tool !== "apply_patch") return;
        const callId = input?.callID ? String(input.callID) : "";
        const fp = callFilePaths.get(callId) || String(input?.args?.filePath || input?.args?.path || "");
        if (callId) callFilePaths.delete(callId);
        if (!fp || !fp.endsWith(".md")) return;

        const norm = fp.replace(/\\/g, "/");
        if (!norm.includes(".fidusys/cheatsheets/") && !norm.includes("APPS_GUI_GUIDES/")) return;

        const absPath = path.isAbsolute(fp) ? fp : path.join(process.cwd(), fp);
        if (!fs.existsSync(absPath)) return;

        try {
            const check = validateAndHash(absPath);
            const note = check.valid
                ? `[M09 Provenance] Canonical SHA256=${check.sha256} (run 'python .fidusys/cli.py reconcile')`
                : `[M09/M11 Validation Warning] ${check.warnings.join(" | ")} | SHA256=${check.sha256}`;
            if (output && typeof output.output === "string") {
                output.output = `${output.output}\n${note}`;
            }
        } catch {
            // non-fatal
        }
    }
});

export default { id: "cheatsheet-auto-registrar", server: CheatsheetAutoRegistrar };
