import type { Plugin } from "@kilocode/plugin";

const SENSITIVE_PATH_PATTERN = /(?:^|[\\/])\.env(?:\.|$)|\.env(?:$|[\\/])|\.(?:db|sqlite)(?:$|[-\w])|chrono_state\.db|\.(?:pem|key)$/i;

function isSensitivePath(fp: string): boolean {
    if (!fp) return false;
    const trimmed = fp.trim();
    if (/(?:^|[\\/])\.env\.example$/i.test(trimmed)) return false;
    return SENSITIVE_PATH_PATTERN.test(trimmed);
}
const PROTECTED_CORE_PATTERN = /[\\/]?\.fidusys[\\/](?:core|middleware)[\\/]/i;

const HOST_DESTRUCTIVE_PATTERNS = [
    /\bdiskpart\b(?:\s|$)/i,
    /\bformat\s+[a-z]:(?:\s|$|\/)/i,
    /\bFormat-Volume\b/i,
    /\bRemove-Partition\b/i,
    /\bClear-Disk\b/i,
    /\bInitialize-Disk\b/i,
    /\bbcdedit\s+\/delete\b/i,
    /\bbcdboot\s+.*\/f\s+(?:BIOS|UEFI)(?:\s|$)/i,
    /Remove-Item\s+.*C:\\(?:Windows|Program Files|ProgramData)/i,
    /\b(?:del|erase|rd|rmdir)\s+.*C:\\Windows/i,
    /\brm\s+-rf\s+\/(?:mnt\/c\/Windows)?(?:\s|$)/i,
    /\breg\s+delete\s+HKLM[:\\]/i,
    /Remove-ItemProperty\s+.*HKLM:/i,
    /\bsc\s+delete\b/i,
    /\bRemove-Service\b/i,
    /netsh\s+interface\s+ipv4\s+delete\b/i,
    /\bRemove-NetIPAddress\b/i,
    /\bRemove-NetRoute\b/i,
    /net\s+user\s+.*\/delete\b/i,
    /\bRemove-LocalUser\b/i,
    /\b(?:mkfs|drop\s+database|Invoke-Expression|iex)\b/i
];

const VMWARE_GUEST_PATTERN =
    /^vmrun(?:\.exe)?\s+-T\s+ws\s+(?:runProgramInGuest|copyFileFromHostToGuest|copyFileFromGuestToHost|createDirectoryInGuest|deleteFileInGuest|runScriptInGuest|snapshot|revertToSnapshot|listSnapshots|list)\b/i;

const ADMIN_ELEVATION_PATTERNS = [
    /\bsudo\b/i,
    /\bgsudo\b/i,
    /\brunas\b/i,
    /Start-Process\b.*-Verb\s+['"]?RunAs['"]?/i,
    /Verb\s*=\s*["']runas["']/i
];

const BASH_SECRET_READ_PATTERN =
    /(?:cat|type|more|less|head|tail|Get-Content|gc|Select-String|findstr|sqlite3|Copy-Item|Move-Item|cp|mv|xcopy|robocopy)\s+.*(?<!\.example)(?:\.env(?!\.example)\b|\.(?:db|sqlite|pem|key)\b|chrono_state\.db)/i;

const FiduSysSafetyGuard: Plugin = async () => ({
    "tool.execute.before": async (input: any, output: any) => {
        const tool = String(input?.tool || "");
        const args = output?.args || {};

        if (tool === "read" || tool === "grep") {
            const fp = String(args.filePath || args.path || args.pattern || "");
            if (isSensitivePath(fp)) {
                throw new Error(`POLICY_BLOCK (M03/M11): Access to sensitive file '${fp}' is forbidden.`);
            }
            return;
        }

        if (tool === "edit" || tool === "write" || tool === "apply_patch") {
            const fp = String(args.filePath || args.path || args.patchText || "");
            if (isSensitivePath(fp) || PROTECTED_CORE_PATTERN.test(fp)) {
                throw new Error(`POLICY_BLOCK (M03/M11): Modification of protected path '${fp}' is forbidden.`);
            }
            return;
        }

        if (tool !== "bash") return;
        const rawCmd = String(args.command || "").trim();
        if (!rawCmd || rawCmd.startsWith("#")) return;

        // Audit every chained segment independently
        const segments = rawCmd.split(/(?:&&|\|\||;|\r?\n|\|)/).map((s) => s.trim()).filter(Boolean);
        for (const seg of segments) {
            if (VMWARE_GUEST_PATTERN.test(seg)) continue;
            if (BASH_SECRET_READ_PATTERN.test(seg)) {
                throw new Error(`POLICY_BLOCK (M03/M11): Reading secrets/DB via bash is forbidden.\nSegment: ${seg}`);
            }
            if (ADMIN_ELEVATION_PATTERNS.some((p) => p.test(seg))) {
                throw new Error(`POLICY_BLOCK (M11): Administrative elevation disallowed on host.\nSegment: ${seg}`);
            }
            if (HOST_DESTRUCTIVE_PATTERNS.some((p) => p.test(seg))) {
                throw new Error(`CRITICAL_SECURITY_VIOLATION (M11): Destructive command blocked on host!\nSegment: ${seg}`);
            }
        }
    }
});

export default { id: "fidusys-safety-guard", server: FiduSysSafetyGuard };
