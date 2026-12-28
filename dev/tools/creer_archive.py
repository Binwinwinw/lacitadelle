#!/usr/bin/env python3
"""Crée l'archive ZIP autonome de La Citadelle pour les utilisateurs."""

from __future__ import annotations

import stat
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ARCHIVE_PATH = PROJECT_ROOT / "lacitadelle-distribution.zip"

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_ARCHIVE_SIZE = 5 * 1024 * 1024
README_CONTENT = (
    "1. Extract this archive to a writable folder.\n"
    "2. Run install.bat (Windows), install.sh (Linux), or install.command (macOS).\n"
    "   Python 3.10+ and Internet are required for the first installation.\n"
    "3. Use lancer.bat, lancer.sh, or lancer.command to start La Citadelle.\n"
)
ROOT_WRAPPERS = (
    "install.bat",
    "install.sh",
    "install.command",
    "lancer.bat",
    "lancer.sh",
    "lancer.command",
)
ARCHIVE_FILES = (
    *ROOT_WRAPPERS,
    "Caddyfile",
    "LICENSE",
    "README.fr.md",
    "README.md",
    "pyproject.toml",
    "dev/docs/ARCHITECTURE.md",
    "dev/docs/BACKLOG.md",
    "dev/docs/ETAT-PROJET.md",
    "dev/docs/MODELES-TESTES.md",
    "dev/docs/RUNBOOK.md",
    "dev/tools/admin.py",
    "dev/tools/auth.py",
    "dev/tools/bootstrap.py",
    "dev/tools/chat.py",
    "dev/tools/citadelle_memory.py",
    "dev/tools/client.py",
    "dev/tools/create_admin.py",
    "dev/tools/diagnostic.py",
    "dev/tools/install.py",
    "dev/tools/lancer.py",
    "dev/tools/llamafile_config.json",
    "dev/tools/login_server.py",
    "dev/tools/model_health.py",
    "dev/tools/nodes/call_model.py",
    "dev/tools/nodes/extract_pdf.py",
    "dev/tools/nodes/extract_structured.py",
    "dev/tools/nodes/extract_text.py",
    "dev/tools/nodes/index_fts5.py",
    "dev/tools/nodes/query_sql.py",
    "dev/tools/nodes/search_web.py",
    "dev/tools/nodes/structured_worker.py",
    "dev/tools/paths.py",
    "dev/tools/prompts/system.txt",
    "dev/tools/security.py",
    "dev/tools/security_files.py",
    "dev/tools/settings.py",
    "dev/tools/static.py",
    "dev/tools/tokenizer.py",
    "dev/tools/web/admin.html",
    "dev/tools/web/change-password.html",
    "dev/tools/web/chat.html",
    "dev/tools/web/chat.js",
    "dev/tools/web/diagnostic.html",
    "dev/tools/web/login.html",
    "dev/tools/web/register.html",
    "dev/tools/web/settings.html",
    "dev/tools/web/style.css",
    "dev/tools/web/vendor/marked.umd.js",
    "dev/tools/web/vendor/purify.min.js",
    "dev/tools/workflow_engine.py",
    "dev/tools/workflow_runner.py",
    "dev/workflows/analyse_md.py",
    "dev/workflows/analyse_pdf.py",
    "dev/workflows/analyse_sql.py",
)


def collect_files() -> list[tuple[Path, str]]:
    """Retourne les fichiers du paquet et leurs chemins dans l'archive."""
    files: list[tuple[Path, str]] = []

    for name in ARCHIVE_FILES:
        path = PROJECT_ROOT / name
        if path.is_symlink():
            raise ValueError(f"Fichier requis non régulier : {path}")
        if not path.exists():
            raise FileNotFoundError(f"Fichier requis absent : {path}")
        if not path.is_file():
            raise ValueError(f"Fichier requis non régulier : {path}")
        size = path.stat().st_size
        if size > MAX_FILE_SIZE:
            raise ValueError(
                f"Fichier requis trop volumineux : {path} "
                f"({size} octets; limite {MAX_FILE_SIZE} octets)"
            )
        files.append((path, name))

    return sorted(files, key=lambda item: item[1])


def add_file(archive: zipfile.ZipFile, path: Path, archive_name: str) -> None:
    """Ajoute un fichier en préservant les droits Unix des wrappers shell."""
    if path.suffix not in {".sh", ".command"}:
        archive.write(path, archive_name)
        return

    info = zipfile.ZipInfo.from_file(path, archive_name)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o755) << 16
    content = path.read_bytes().replace(b"\r\n", b"\n")
    archive.writestr(info, content)


def main() -> int:
    files = collect_files()
    with zipfile.ZipFile(
        ARCHIVE_PATH,
        "w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as archive:
        for path, archive_name in files:
            add_file(archive, path, archive_name)
        archive.writestr("LISEZMOI.txt", README_CONTENT)

    archive_size = ARCHIVE_PATH.stat().st_size
    if archive_size >= MAX_ARCHIVE_SIZE:
        ARCHIVE_PATH.unlink()
        raise SystemExit(
            f"ERREUR : archive trop volumineuse ({archive_size} octets; "
            f"limite {MAX_ARCHIVE_SIZE} octets)."
        )

    print(
        f"Archive creee : {ARCHIVE_PATH.name} "
        f"({len(files) + 1} fichiers, {archive_size} octets)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
