import type { Plugin } from "@kilocode/plugin";

const FiduSysHooks: Plugin = async () => ({
    "shell.env": async (_input: any, output: any) => {
        if (output && output.env) {
            output.env.PYTHONUTF8 = "1";
            output.env.PYTHONIOENCODING = "utf-8";
        }
    }
});

export default { id: "fidusys-hooks", server: FiduSysHooks };
