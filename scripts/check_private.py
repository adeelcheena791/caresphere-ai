"""Stops private data from reaching GitHub. Run before every upload:

    python scripts/check_private.py

It reads the files git would upload (or all files that are not ignored, when git
is not set up yet) and reports keys, passwords and private files. It never prints
the secret itself."""
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIVATE_NAMES = [".env", ".env.*", "*.pem", "*.key", "*.dump", "*.sqlite*", "*.db", ".dev_secret_key"]
SKIP_FOLDERS = {".git", "node_modules", ".next", ".venv", "__pycache__", ".pytest_cache", "uploads", "backups"}
SECRETS = {
    "Groq key": r"\bgsk_[A-Za-z0-9]{30,}", "OpenAI style key": r"\bsk-[A-Za-z0-9_-]{24,}", "Google key": r"\bAIza[\w-]{33,}",
    "NVIDIA key": r"\bnvapi-[\w-]{30,}", "GitHub token": r"\b(ghp|gho|ghs|github_pat)_\w{30,}", "AWS key": r"\bAKIA[0-9A-Z]{16}\b",
    "Hugging Face token": r"\bhf_[A-Za-z0-9]{30,}", "Private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Signed link": r"[?&](X-Amz-Signature|Signature|sig)=[\w%-]{20,}",
    "Filled setting": r"(?m)^[ \t]*[A-Z_]*(API_KEY|SECRET_KEY|PASSWORD|TOKEN)[ \t]*=[ \t]*(?!change-me|\$|\s)[^\s#\"'(]{16,}\s*$",
}


def files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        return [ROOT / n for n in out.decode("utf-8", "replace").split("\0") if n]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if p.is_file() and not SKIP_FOLDERS & set(p.relative_to(ROOT).parts)
                and not any(fnmatch.fnmatch(p.name, n) for n in PRIVATE_NAMES)]


def main() -> int:
    problems, checked = [], files()
    for path in checked:
        name = path.relative_to(ROOT).as_posix()
        if path.name != ".env.example" and any(fnmatch.fnmatch(path.name, n) for n in PRIVATE_NAMES):
            problems.append(f"{name}: private file")
            continue
        if not path.is_file() or path.stat().st_size > 3_000_000:
            continue
        data = path.read_bytes()
        if b"\0" in data[:2000]:
            continue
        text = data.decode("utf-8", "replace")
        for label, pattern in SECRETS.items():
            m = re.search(pattern, text)
            if m:
                problems.append(f"{name}:{text.count(chr(10), 0, m.start()) + 1}: {label}")
    if problems:
        print("STOP. Do not upload. Private data found in:\n  " + "\n  ".join(problems))
        return 1
    print(f"Safe to upload: {len(checked)} files checked, nothing private found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
