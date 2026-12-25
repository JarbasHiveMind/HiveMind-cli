#!/usr/bin/env python3
"""Compare the tables and names in README.md, AGENTS.md and docs/ with the source.

Uses the standard library only and does not import the package.
Run from any directory: python3 docs/check_examples.py
"""
import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "hivemind_cli_terminal"

errors = []


def page(name):
    return (ROOT / name).read_text(encoding="utf-8")


def rows(name, header):
    """Cells of each row of the table whose header line starts with `header`."""
    lines = page(name).splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(header))
    out = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        out.append([cell.strip() for cell in line.strip("|").split("|")])
    return out


def compare(what, documented, actual):
    if documented != actual:
        errors.append(f"{what}: page {documented!r}, source {actual!r}")
    print(f"compared {what}: {len(actual)} items")


def calls(tree, attribute):
    return [node for node in ast.walk(tree) if isinstance(node, ast.Call)
            and getattr(node.func, "attr", getattr(node.func, "id", None)) == attribute]


def normal_string(node):
    """Text of a string node, with \\0 in place of each formatted value."""
    if isinstance(node, ast.Constant):
        return node.value
    return "".join(part.value if isinstance(part, ast.Constant) else "\0"
                   for part in node.values)


init = ast.parse((PACKAGE / "__init__.py").read_text(encoding="utf-8"))
main = ast.parse((PACKAGE / "__main__.py").read_text(encoding="utf-8"))

# command options
options = {}
for call in calls(main, "add_argument"):
    kw = {k.arg: ast.literal_eval(k.value) for k in call.keywords
          if k.arg in ("required", "default", "action")}
    if kw.get("required"):
        default = "required"
    elif kw.get("action") == "store_true":
        default = "off"
    elif kw.get("default") is None:
        default = "none"
    else:
        default = f"`{kw['default']}`"
    options[f"`{call.args[0].value}`"] = default
compare("options table", {r[0]: r[1] for r in rows("docs/configuration.md", "| Option |")}, options)

# constructor of the terminal class
terminal = next(n for n in init.body if isinstance(n, ast.ClassDef) and n.name == "JarbasCliTerminal")
args = next(n for n in terminal.body if getattr(n, "name", "") == "__init__").args
signature = {a.arg: ast.literal_eval(d) for a, d in zip(args.args[1:], args.defaults)}
compare("constructor table",
        {r[0].strip("`"): ast.literal_eval(r[1].strip("`"))
         for r in rows("docs/architecture.md", "| Parameter |")},
        signature)

# message types that the CLI sends and handles
types = {call.args[0].value for name in ("Message", "on_mycroft") for call in calls(init, name)}
compare("message table",
        {r[1].strip("`") for r in rows("docs/architecture.md", "| Direction |")}, types)

# printed lines that the troubleshooting page quotes
strings = [normal_string(n) for tree in (init, main) for n in ast.walk(tree)
           if isinstance(n, ast.JoinedStr)
           or isinstance(n, ast.Constant) and isinstance(n.value, str)]
quoted = [r[0].strip("`") for r in rows("docs/troubleshooting.md", "| Line |")]
compare("printed lines", quoted,
        [q for q in quoted if any(re.sub(r"<[^>]+>", "\0", q) in s for s in strings)])

# printed lines and exit codes that the usage page quotes
usage = page("docs/usage.md")
printed = ["ask mycroft:", " Mycroft:", "You > ", "Mycroft > ", "Input > ",
           "WARNING: curses interface not available",
           "You did not specify a host to connect",
           "scan for node and attempt to connect? y/n:",
           "Found HiveMind node:", "failed to connect:"]
compare("usage lines", [t for t in printed if t.strip() in usage],
        [t for t in printed if any(t in s for s in strings)])
# a run with no exit() call ends with 0, a text argument of exit() is not a code
codes = {str(c.args[0].value) for c in calls(main, "exit") if isinstance(c.args[0], ast.Constant)} | {"0"}
compare("exit codes", {r[0].strip("`") for r in rows("docs/usage.md", "| Code |")}, codes)

# identity name, in the source and in each command of the pages
app = next(k.value.value for call in calls(init, "NodeIdentity") for k in call.keywords
           if k.arg == "app_name")
pages = ["README.md", "AGENTS.md"] + [f"docs/{p.name}" for p in sorted((ROOT / "docs").glob("*.md"))]
named = {m for p in pages for m in re.findall(r"--app ([\w.-]+)", page(p))}
compare("identity name", named, {app})

# console script
scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
compare("console script", {"hivemind-cli"} if "`hivemind-cli`" in page("README.md") else set(),
        set(scripts))

# test files and workflow files
compare("test files",
        {r[0].strip("`") for r in rows("docs/development.md", "| File |")},
        {p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").rglob("test_*.py")})
compare("workflow files",
        {r[0].strip("`") for r in rows("docs/development.md", "| Workflow file |")},
        {p.name for p in (ROOT / ".github" / "workflows").iterdir()})

# the page list of the index
index = set(re.findall(r"\]\(([a-z0-9-]+\.md)\)", page("docs/index.md")))
compare("index pages", index, {p.name for p in (ROOT / "docs").glob("*.md")} - {"index.md"})

for error in errors:
    print("DIFFERENT", error)
sys.exit(1 if errors else 0)
