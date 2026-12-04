from pathlib import Path
import re
import py_compile

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

# All modules that belong to this project's src package.
local_modules = {
    p.stem for p in SRC.glob("*.py")
    if p.name != "__init__.py"
}

def fix_file(path: Path):
    text = path.read_text(encoding="utf-8")
    original = text

    # Fix direct local imports:
    # from emergency_pipeline import ...
    # -> from src.emergency_pipeline import ...
    for module in sorted(local_modules, key=len, reverse=True):
        text = re.sub(
            rf"(?m)^(\s*from\s+){re.escape(module)}(\s+import\s+)",
            rf"\1src.{module}\2",
            text,
        )

        # Fix plain imports:
        # import emergency_pipeline
        # -> from src import emergency_pipeline
        text = re.sub(
            rf"(?m)^(\s*)import\s+{re.escape(module)}\s*$",
            rf"\1from src import {module}",
            text,
        )

    # Fix live_data package imports.
    text = re.sub(
        r"(?m)^(\s*from\s+)live_data(\.[A-Za-z_][A-Za-z0-9_]*)?(\s+import\s+)",
        r"\1src.live_data\2\3",
        text,
    )

    # Fix accidental double-prefixes if any.
    text = text.replace("from src.src.", "from src.")
    text = text.replace("import src.src.", "import src.")

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False

changed = []
for path in SRC.rglob("*.py"):
    if "__pycache__" in path.parts or path.name == "__init__.py":
        continue
    if fix_file(path):
        changed.append(str(path.relative_to(ROOT)))

print("\n=== IMPORT FIX COMPLETE ===")
print(f"Project: {ROOT}")
print(f"Files changed: {len(changed)}")

for item in changed:
    print(f"  FIXED: {item}")

print("\n=== SYNTAX CHECK ===")
errors = []

for path in SRC.rglob("*.py"):
    if "__pycache__" in path.parts:
        continue
    try:
        py_compile.compile(
            str(path),
            doraise=True,
        )
        print(f"  OK: {path.relative_to(ROOT)}")
    except Exception as exc:
        errors.append((path, exc))
        print(f"  ERROR: {path.relative_to(ROOT)}")
        print(f"         {exc}")

app = ROOT / "app.py"
if app.exists():
    try:
        py_compile.compile(str(app), doraise=True)
        print("  OK: app.py")
    except Exception as exc:
        errors.append((app, exc))
        print("  ERROR: app.py")
        print(f"         {exc}")

if errors:
    print("\nSome files still have syntax errors.")
    print("Fix those errors before starting Streamlit.")
    raise SystemExit(1)

print("\n=== DONE ===")
print("All Python files passed syntax compilation.")
print("\nNext command:")
print("streamlit run app.py")
