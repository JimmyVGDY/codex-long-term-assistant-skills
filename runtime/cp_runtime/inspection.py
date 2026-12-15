"""中文：按需读取当前仓库，报告可验证事实与待核查线索，不执行仓库代码。
English: Bounded repository diagnostics. No project code is executed, and hints are not findings of fact.
"""
from __future__ import annotations

import hashlib
import posixpath
import re
from collections import Counter, defaultdict, deque
from pathlib import Path

from .capability_store import CapabilityError, bounded_read, safe_path
from .common import RuntimeContractError, validate_identifier
from .resume_snapshot import SnapshotBudget, SnapshotLimit, _git

LIMITS = {"quick": (0, 0, 3), "standard": (250, 4 << 20, 8), "deep": (1600, 24 << 20, 25)}
MARKERS = {"pyproject.toml": "Python", "requirements.txt": "Python", "package.json": "Node",
           "go.mod": "Go", "pom.xml": "Maven", "Cargo.toml": "Rust", "build.gradle": "Gradle",
           "build.gradle.kts": "Gradle", "Dockerfile": "Docker"}
CODE = {".py", ".java", ".rs", ".cs", ".go", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".vue", ".sql"}
WEB = (".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".vue")
SENSITIVE = re.compile(r"(?i)(^|/)(?:\.env(?:\..+)?|[^/]*\.(pem|p12|key|pfx)|[^/]*(backup|dump)[^/]*\.sql)$")
TEST = re.compile(r"(/tests?/|/__tests__/|/test_|\.test\.|\.spec\.|Test\.java$|_test\.go$)", re.I)
IMPORT = re.compile(r"""(?:^|\s)(?:(?:import|export)\s+(?!type\b)(?:[^'";\n]{0,420}?\sfrom\s*)?|(?:require|import)\s*\(\s*)['"]([^'"\n]{1,256})['"]""")
SERVER = re.compile(r"^(?:node:|fs(?:/|$)|child_process$|electron(?:-updater)?$|better-sqlite3$|sqlite3$)")
IGNORED = {".git", "node_modules", "dist", "build", "target", "__pycache__", "vendor", ".venv"}


def _names(data):
    return [v.decode("utf-8", "surrogateescape") for v in data.split(b"\0") if v]


def _resolve(name, spec, names):
    if spec.startswith("."):
        base = posixpath.normpath(posixpath.join(posixpath.dirname(name), spec))
    elif spec.startswith("@/"):
        base = "src/" + spec[2:]
    else:
        return None
    if base.startswith("../") or base.startswith("/"):
        return None
    for value in (base, base + "/index"):
        for ext in ("", *WEB):
            if value + ext in names:
                return value + ext
    return None


def _web_analysis(files, budget, unknown):
    edges, server = defaultdict(set), {}
    for name, content in files.items():
        if not name.endswith(WEB):
            continue
        budget.check_time()
        for line in content.splitlines():
            if len(line) > 4096 or line.lstrip().startswith(("//", "*", "/*")):
                continue
            if re.search(r"\bimport\s*\{\s*type\s+\w+(?:\s*,\s*type\s+\w+)*\s*\}", line):
                line = re.sub(r"\bimport\s*\{\s*type\s+\w+(?:\s*,\s*type\s+\w+)*\s*\}\s*from\s*['\"][^'\"]+['\"]", "", line)
            for match in IMPORT.finditer(line):
                spec = match[1]
                if SERVER.match(spec):
                    server[name] = "node-runtime"
                else:
                    target = _resolve(name, spec, files)
                    if target:
                        edges[name].add(target)
                    elif spec.startswith((".", "@/")):
                        unknown.append("UNRESOLVED_IMPORT")
                if len(edges[name]) >= 96:
                    unknown.append("DEPENDENCY_LIMIT")
                    break
            if len(edges[name]) >= 96:
                break
    hints = []
    for start in sorted(edges.keys() | server.keys()):
        browser = bool(re.search(r"(^|/)(renderer|client|browser)/", start))
        queue, seen = deque([(start, [start])]), {start}
        reported = set()
        while queue:
            budget.check_time()
            node, chain = queue.popleft()
            if browser and node in server and "node" not in reported:
                hints.append({"kind": "RENDERER_SERVER_DEPENDENCY", "path": chain})
                reported.add("node")
            if len(chain) > 12 or len(seen) > 128:
                unknown.append("DEPENDENCY_LIMIT")
                break
            for child in sorted(edges.get(node, ())):
                if child == start and "cycle" not in reported:
                    hints.append({"kind": "DEPENDENCY_CYCLE", "path": chain + [child]})
                    reported.add("cycle")
                elif child not in seen:
                    seen.add(child)
                    queue.append((child, chain + [child]))
    return hints, edges


def inspect(repo: Path, mode="quick", deferred=()):
    if mode not in LIMITS:
        raise ValueError("INSPECTION_MODE")
    if len(deferred) > 30:
        raise ValueError("INSPECTION_DEFERRED_BOUND")
    for ident in deferred:
        validate_identifier(ident, "issue")
    root = safe_path(repo)
    cap, remaining, seconds = LIMITS[mode]
    budget = SnapshotBudget(timeout=seconds, byte_limit=4 << 20)
    facts, hints, scanned, unknown = {}, [], 0, []
    try:
        actual = _git(root, ["rev-parse", "--show-toplevel"], budget).decode().strip()
        if safe_path(Path(actual)) != root:
            raise RuntimeContractError("INSPECT_REPOSITORY_ROOT_REQUIRED")
        head = _git(root, ["rev-parse", "HEAD"], budget).decode().strip()
        facts["head"] = head
        names = _names(_git(root, ["ls-files", "-z", "--cached"], budget))
        paths = [n for n in names if not IGNORED.intersection(n.split("/"))]
        facts.update(tracked=len(names), marker_types=sorted({MARKERS[posixpath.basename(n)] for n in paths
                     if posixpath.basename(n) in MARKERS}), test_paths=sum(bool(TEST.search("/" + n)) for n in paths),
                     tracked_sensitive_names=sum(bool(SENSITIVE.search(n)) and not n.endswith(".example") for n in names))
        facts["source_extensions"] = dict(Counter(posixpath.splitext(n)[1] for n in paths
                                                  if posixpath.splitext(n)[1] in CODE))
        if not facts["test_paths"]:
            unknown.append("NO_TEST_PATH_DETECTED")
        if cap:
            changes = Counter()
            if mode == "deep":
                history = _git(root, ["log", "-n", "30", "--format=", "--no-ext-diff", "--no-textconv",
                                      "--no-renames", "--name-only", "-z", "HEAD", "--"], budget)
                changes.update(n.lstrip("\n") for n in _names(history))
            source = [n for n in paths if posixpath.splitext(n)[1] in CODE and not SENSITIVE.search(n)]
            selected = sorted(source, key=lambda n: (-changes[n], n))[:cap]
            if len(selected) < len(source):
                unknown.append("SOURCE_COUNT_LIMIT")
            files, hashes, migrations = {}, defaultdict(list), defaultdict(list)
            env_reads, declarations = set(), set()
            if ".env.example" in paths:
                try:
                    example = bounded_read(safe_path(root / ".env.example"), 65536).decode()
                    declarations.update(re.findall(r"(?m)^([A-Z][A-Z0-9_]*)\s*=", example))
                except (OSError, UnicodeError, CapabilityError):
                    unknown.append("CONFIG_UNREADABLE")
            for name in selected:
                budget.check_time()
                if remaining <= 0:
                    unknown.append("SOURCE_BYTE_LIMIT")
                    break
                try:
                    data = bounded_read(safe_path(root / name), min(remaining, 512 * 1024))
                    remaining -= len(data)
                    if b"\0" in data:
                        unknown.append("BINARY_SOURCE")
                        continue
                    files[name] = data.decode("utf-8-sig")
                except (UnicodeError, OSError, CapabilityError):
                    unknown.append("SOURCE_UNREADABLE_OR_OVERSIZE")
                    continue
                scanned += 1
                if len(data) >= 256:
                    hashes[hashlib.sha256(data).digest()].append(name)
                migration = re.search(r"(?i)(^|/)(migrations?)/V?(\d+)[_.-].*\.sql$", name)
                if migration:
                    migrations[(posixpath.dirname(name), migration[3])].append(name)
                env_reads.update(re.findall(r"\b(?:process\.env\.|os\.getenv\(['\"])([A-Z][A-Z0-9_]*)", files[name]))
            facts["source_files"] = len(source)
            facts["source_bytes"] = LIMITS[mode][1] - remaining
            for group in hashes.values():
                if len(group) > 1:
                    hints.append({"kind": "IDENTICAL_SOURCE", "path": group[:5]})
            for group in migrations.values():
                if len(group) > 1:
                    hints.append({"kind": "MIGRATION_VERSION_REUSED", "path": group[:5]})
            if declarations:
                hints.append({"kind": "CONFIG_REVIEW", "undeclared_count": len(env_reads - declarations),
                              "unseen_count": len(declarations - env_reads)})
            web_hints, edges = _web_analysis(files, budget, unknown)
            hints.extend(web_hints)
            hotspots = [{"path": n, "lines": len(t.splitlines()), "local_imports": len(edges.get(n, ())),
                         "recent_changes": changes[n] if mode == "deep" else None} for n, t in files.items()]
            facts["hotspots"] = sorted(hotspots, key=lambda h: (-(h["recent_changes"] or 0),
                                          -h["local_imports"], -h["lines"], h["path"]))[:10]
            if mode == "deep":
                referenced = set().union(*edges.values())
                for n in sorted(files):
                    if (n.endswith(WEB) and "/shared/" in n and n not in referenced
                            and not TEST.search(n) and not posixpath.basename(n).startswith("index.")):
                        hints.append({"kind": "NO_STATIC_CONSUMER", "path": [n]})
                doc = _git(root, ["log", "-1", "--format=%H", "--", "README.md", "AGENTS.md"], budget).strip()
                if doc:
                    facts["commits_since_entry_docs"] = int(_git(root, ["rev-list", "--count",
                                                                 doc.decode() + ".." + head], budget))
            if _git(root, ["rev-parse", "HEAD"], budget).decode().strip() != head:
                budget.fail("HEAD_CHANGED")
    except SnapshotLimit as exc:
        budget.fail(str(exc))
    completed = not unknown and budget.complete
    if cap:
        unknown.append("DYNAMIC_IMPORTS_ALIASES_AND_EXTERNAL_CONSUMERS_NOT_PROVEN")
    if len(hints) > 40:
        unknown.append("HINT_LIMIT")
        completed = False
    return {"schema": "project-inspection/1", "mode": mode, "facts": facts, "hints": hints[:40],
            "unknowns": sorted(set(unknown + budget.limitations)), "deferred_issue_ids": sorted(set(deferred)),
            "coverage": {"scanned": scanned, "scan_completed": completed,
                         "complete_within_limits": completed and not unknown,
                         "source_limit": cap, "hint_count": len(hints)}, "execution_authorization": "NONE"}


def add_commands(sub, emit):
    item = sub.add_parser("project-inspect")
    item.add_argument("--repo-path", required=True, type=Path)
    item.add_argument("--mode", choices=sorted(LIMITS), default="quick")
    item.add_argument("--deferred-id", action="append", default=[])
    item.set_defaults(func=lambda args: emit(inspect(args.repo_path, args.mode, args.deferred_id)))
