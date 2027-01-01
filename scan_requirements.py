import ast
import sys
from pathlib import Path

# Dossiers à ignorer pendant l'analyse
IGNORE_DIRS = {".venv", "venv", "__pycache__", ".git", "build", "dist"}

# Correspondance pour les paquets dont le nom d'import != nom pip
IMPORT_TO_PIP = {
    "PIL": "Pillow",
    "cv2": "opencv-python",
    "yaml": "PyYAML",
    "bs4": "beautifulsoup4",
    "sklearn": "scikit-learn",
    "dotenv": "python-dotenv",
    "dateutil": "python-dateutil",
}

def extract_imports_from_file(py_file: Path) -> set[str]:
    """Lit un fichier .py et retourne les noms de modules de premier niveau importés."""
    imports = set()
    try:
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
    except (SyntaxError, UnicodeDecodeError) as e:
        print(f"  [Ignoré] Erreur de lecture sur {py_file} : {e}")
        return imports

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            # Ignore les imports relatifs (ex: from .utils import helper)
            if node.level == 0 and node.module:
                imports.add(node.module.split(".")[0])
    return imports

def scan_project_requirements(project_dir: Path):
    local_modules = set()
    py_files = []

    # 1. Collecte des fichiers .py et des noms de modules locaux
    for path in project_dir.rglob("*.py"):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        py_files.append(path)
        local_modules.add(path.stem)

    for init_file in project_dir.rglob("__init__.py"):
        if any(part in IGNORE_DIRS for part in init_file.parts):
            continue
        local_modules.add(init_file.parent.name)

    # 2. Analyse des imports
    raw_imports = set()
    for py_file in py_files:
        raw_imports.update(extract_imports_from_file(py_file))

    # 3. Filtrage : on retire les modules natifs Python et les fichiers locaux
    stdlib = sys.stdlib_module_names
    external = {
        IMPORT_TO_PIP.get(mod, mod)
        for mod in raw_imports
        if mod not in stdlib and mod not in local_modules
    }

    # 4. Lecture du requirements.txt existant pour ne rien écraser
    req_path = project_dir / "requirements.txt"
    existing_lines = []
    existing_names = set()

    if req_path.exists():
        for line in req_path.read_text(encoding="utf-8").splitlines():
            clean = line.strip()
            existing_lines.append(line)
            if clean and not clean.startswith("#"):
                pkg_name = (
                    clean.split("==")[0]
                    .split(">=")[0]
                    .split("<=")[0]
                    .split("~=")[0]
                    .strip()
                    .lower()
                )
                existing_names.add(pkg_name)

    # 5. Ajout uniquement des paquets manquants
    to_add = sorted(pkg for pkg in external if pkg.lower() not in existing_names)

    if not to_add:
        print(f"Analyse terminée ({len(py_files)} fichier(s)). requirements.txt est déjà à jour !")
        return

    with req_path.open("a" if req_path.exists() else "w", encoding="utf-8") as f:
        if req_path.exists() and existing_lines and existing_lines[-1].strip() != "":
            f.write("\n")
        for pkg in to_add:
            f.write(f"{pkg}\n")

    print(f"Analyse terminée ({len(py_files)} fichier(s)). Ajouté(s) à requirements.txt :")
    for pkg in to_add:
        print(f"  + {pkg}")

if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    scan_project_requirements(target.resolve())
