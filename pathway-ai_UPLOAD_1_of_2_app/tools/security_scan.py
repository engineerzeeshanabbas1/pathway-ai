"""Pre-push security scan. Usage: python tools/security_scan.py [repo_folder]
Fails (exit 1) on leaked secrets, forbidden tracked files, dangerous code and SQL built from strings."""
import re, subprocess, sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache"}
TEXT_EXT = {".py", ".md", ".toml", ".json", ".yml", ".yaml", ".txt", ".cfg", ".ini", ".env", ".html", ".css", ".js"}
SECRET_PATTERNS = {
    "Groq/OpenAI-style key": re.compile(r"\b(gsk_|sk-)[A-Za-z0-9_\-]{20,}"),
    "AWS key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Private key block": re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "Hardcoded credential": re.compile(r"(?i)\b(api[_-]?key|secret|password|token|pin)\b\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"),
}
FORBIDDEN_NAMES = {".env", "secrets.toml", "credentials.json", "id_rsa"}
FORBIDDEN_EXT = {".db", ".sqlite", ".sqlite3", ".pem", ".key"}
DANGEROUS = {
    "eval(": re.compile(r"(?<![\w.])eval\("), "exec(": re.compile(r"(?<![\w.])exec\("), "pickle": re.compile(r"\bimport pickle\b|\bpickle\.loads?\("),
    "os.system": re.compile(r"\bos\.system\("), "subprocess": re.compile(r"\bsubprocess\."), "shell=True": re.compile(r"shell\s*=\s*True"),
    "yaml.load": re.compile(r"\byaml\.load\("), "__import__": re.compile(r"__import__\("),
    "SQL from string": re.compile(r"execute(many)?\(\s*(f[\"']|[\"'][^\"']*[\"']\s*(%|\+|\.format))"),
}
WARN_PATTERN = re.compile(r"unsafe_allow_html\s*=\s*True")

def tracked_files():
    if (root / ".git").exists():
        try:
            out = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")
            return [root / f for f in out if f]
        except Exception:
            pass
    return [p for p in root.rglob("*") if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS)]

errors, warns = [], []
for p in tracked_files():
    rel = p.relative_to(root).as_posix()
    if p.name in FORBIDDEN_NAMES or p.suffix in FORBIDDEN_EXT:
        if not rel.endswith(".example") and rel != ".gitignore": errors.append(f"FORBIDDEN FILE in repo: {rel}")
        continue
    if p.suffix not in TEXT_EXT and p.name not in {".gitignore"}: continue
    if rel.startswith("tools/security_scan.py") or rel.endswith("secrets.toml.example"): continue
    try: text = p.read_text(errors="ignore")
    except Exception: continue
    for n, line in enumerate(text.splitlines(), 1):
        for label, rx in SECRET_PATTERNS.items():
            if rx.search(line):
                if label == "Hardcoded credential" and (rel.startswith("tests/") or "example" in line.lower() or "os.environ" in line or "secret(" in line): continue
                errors.append(f"SECRET? {label}: {rel}:{n}")
        if p.suffix == ".py" and not rel.startswith("tests/"):
            for label, rx in DANGEROUS.items():
                if rx.search(line) and "# scan-ok" not in line: errors.append(f"DANGEROUS CODE {label}: {rel}:{n}")
            if WARN_PATTERN.search(line) and "# scan-ok" not in line: warns.append(f"REVIEW unsafe_allow_html (escape inputs!): {rel}:{n}")
gi = root / ".gitignore"
need = [".env", "secrets.toml", "*.db", "data/index"]
if not gi.exists(): errors.append("MISSING .gitignore")
else:
    g = gi.read_text()
    for item in need:
        if item not in g: errors.append(f".gitignore must contain {item}")
for w in warns[:40]: print("WARN", w)
print("\n".join(errors) if errors else "security scan: no problems found")
sys.exit(1 if errors else 0)
