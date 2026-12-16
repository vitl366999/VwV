import os
import stat


def install_git_hooks():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    root_dir = os.path.dirname(base_dir)
    git_hooks_dir = os.path.join(root_dir, ".git", "hooks")
    if not os.path.exists(git_hooks_dir):
        return False

    post_merge_script = "#!/bin/sh\npython .fidusys/cli.py reconcile\n"
    pre_commit_script = "#!/bin/sh\npython .fidusys/cli.py reconcile\ngit add .fidusys/state_manifest.json\n"
    for name, content in [
        ("post-merge", post_merge_script),
        ("pre-commit", pre_commit_script),
    ]:
        path = os.path.join(git_hooks_dir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        try:
            st = os.stat(path)
            os.chmod(path, st.st_mode | stat.S_IEXEC)
        except Exception:
            pass
    return True


if __name__ == "__main__":
    install_git_hooks()
