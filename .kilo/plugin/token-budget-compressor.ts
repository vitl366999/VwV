import type { Plugin } from "@kilocode/plugin";
import * as fs from "fs";
import * as path from "path";
import * as crypto from "crypto";

const MAX_LINES = 400;
const MAX_BYTES = 10240;
const MAX_TMP_LOGS = 20;
const callCommands = new Map<string, string>();

function pruneOldLogs(tempDir: string): void {
    try {
        const files = fs.readdirSync(tempDir)
            .filter((f) => f.startsWith("output_") && f.endsWith(".log"))
            .map((f) => ({ name: f, mtime: fs.statSync(path.join(tempDir, f)).mtimeMs }))
            .sort((a, b) => b.mtime - a.mtime);
        for (const old of files.slice(MAX_TMP_LOGS)) {
            fs.unlinkSync(path.join(tempDir, old.name));
        }
    } catch {
        // non-fatal
    }
}

const TokenBudgetCompressor: Plugin = async () => ({
    "tool.execute.before": async (input: any, output: any) => {
        if (input?.tool === "bash" && input?.callID) {
            callCommands.set(String(input.callID), String(output?.args?.command || "bash"));
        }
    },
    "tool.execute.after": async (input: any, output: any) => {
        if (input?.tool !== "bash") return;
        const callId = input?.callID ? String(input.callID) : "";
        const cmd = callCommands.get(callId) || "bash";
        if (callId) callCommands.delete(callId);

        if (!output || typeof output.output !== "string") return;
        const raw = output.output;
        if (raw.includes("Full output saved to:") || raw.includes("OUTPUT COMPRESSED")) return;

        const lines = raw.split(/\r?\n/);
        if (lines.length <= MAX_LINES && Buffer.byteLength(raw, "utf8") <= MAX_BYTES) return;

        const tempDir = path.join(process.cwd(), ".fidusys", "tmp");
        if (!fs.existsSync(tempDir)) fs.mkdirSync(tempDir, { recursive: true });

        const hash = crypto.createHash("md5").update(cmd).digest("hex").slice(0, 8);
        const dumpFile = path.join(tempDir, `output_${Date.now()}_${hash}.log`);
        fs.writeFileSync(dumpFile, raw, "utf8");
        pruneOldLogs(tempDir);

        const head = lines.slice(0, 40).join("\n");
        const tail = lines.slice(-40).join("\n");
        output.output =
            `=== OUTPUT COMPRESSED (${lines.length} lines, dump: ${dumpFile}) ===\n` +
            `=== HEAD ===\n${head}\n\n... [TRUNCATED BY M12 TOKEN BUDGET] ...\n\n=== TAIL ===\n${tail}`;
    }
});

export default { id: "token-budget-compressor", server: TokenBudgetCompressor };
