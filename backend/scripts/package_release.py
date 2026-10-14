import os
import zipfile
import hashlib
from pathlib import Path

def package_source_release():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    release_dir = os.path.join(root_dir, "release")
    os.makedirs(release_dir, exist_ok=True)
    zip_path = os.path.join(release_dir, "Genesis-Career-Intelligence-Platform-v1.0.0-source.zip")

    # Exclusions per requirement:
    # excluding .env, live API keys, database files, student uploads, generated reports, node_modules, dist, cache directories and compiled Python files.
    exclude_dirs = {
        ".git", ".pytest_cache", "__pycache__", "node_modules", "dist",
        ".gemini", ".venv", "venv", ".idea", ".vscode", "reports",
        "generated_reports", "uploads", "backups", "release", "scratch"
    }
    exclude_files = {
        ".env", "database.db", "database.db-shm", "database.db-wal"
    }
    exclude_extensions = {
        ".pyc", ".pyo", ".pyd", ".log", ".tmp", ".db", ".sqlite", ".sqlite3"
    }

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith(".")]
            rel_root = os.path.relpath(root, root_dir)
            if any(part in exclude_dirs for part in rel_root.split(os.sep)):
                continue
            for file in files:
                if file in exclude_files:
                    continue
                ext = os.path.splitext(file)[1].lower()
                if ext in exclude_extensions or file.endswith(".sqlite3-journal"):
                    continue
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, root_dir)
                zipf.write(file_path, arcname)

    hasher = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    sha256 = hasher.hexdigest()
    size_mb = os.path.getsize(zip_path) / (1024 * 1024)

    print(f"RELEASE_ZIP_PATH={zip_path}")
    print(f"RELEASE_ZIP_SHA256={sha256}")
    print(f"RELEASE_ZIP_SIZE_MB={size_mb:.2f}")

    # Write checksum file
    sha_file = os.path.join(release_dir, "Genesis-Career-Intelligence-Platform-v1.0.0-source.zip.sha256")
    with open(sha_file, "w") as f:
        f.write(f"{sha256}  Genesis-Career-Intelligence-Platform-v1.0.0-source.zip\n")

if __name__ == "__main__":
    package_source_release()
