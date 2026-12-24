#!/usr/bin/env python3
"""diskclean - selectable Linux disk cleaner (GPL-3.0)."""
import argparse
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path.home()


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def dir_size(path: Path) -> int:
    """Total size of a directory tree, without following symlinks."""
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def scan_files(path: Path, older_than_days: int | None = None):
    """Yield (path, size, mtime) for regular files under path."""
    cutoff = time.time() - older_than_days * 86400 if older_than_days else None
    for root, _dirs, files in os.walk(path):
        for name in files:
            p = Path(root, name)
            try:
                st = p.lstat()
            except OSError:
                continue
            if cutoff is None or st.st_mtime < cutoff:
                yield p, st.st_size, st.st_mtime


@dataclass
class Target:
    key: str
    name: str
    description: str
    root: bool = False
    # Directories whose contents are removed (for "contents" targets)
    paths: list[Path] = field(default_factory=list)
    # Command to run (for "command" targets)
    command: list[str] | None = None
    # Size estimate directory for command targets
    estimate_path: Path | None = None
    # Downloads-style target: user picks individual files
    file_mode: bool = False


import platform  # add to the imports at the top of the file

XDG_CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache"))
XDG_DATA = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share"))

# package manager -> (clean command, package cache directory)
PACKAGE_MANAGERS = {
    "apt":    (["apt-get", "clean"],              Path("/var/cache/apt/archives")),
    "dnf":    (["dnf", "clean", "all"],           Path("/var/cache/dnf")),
    "yum":    (["yum", "clean", "all"],           Path("/var/cache/yum")),
    "pacman": (["pacman", "-Sc", "--noconfirm"],  Path("/var/cache/pacman/pkg")),
    "zypper": (["zypper", "clean", "--all"],      Path("/var/cache/zypper")),
    "apk":    (["apk", "cache", "clean"],         Path("/var/cache/apk")),
    "xbps":   (["xbps-remove", "-O"],             Path("/var/cache/xbps")),
    "eopkg":  (["eopkg", "delete-cache"],         Path("/var/cache/eopkg/packages")),
}


def distro_name() -> str:
    """Return the human-readable distro name from /etc/os-release."""
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.system() or "Unknown Linux"


def detect_package_manager() -> str | None:
    """Return the first supported package manager found on this system."""
    for pm in PACKAGE_MANAGERS:
        if shutil.which(pm):
            return pm
    return None


def build_targets() -> dict[str, Target]:
    """Build only the cleanup targets that make sense on this machine."""
    targets = {
        "cache": Target(
            "cache", "User cache", "Application caches",
            paths=[XDG_CACHE],
        ),
        "trash": Target(
            "trash", "Trash", "Files in the desktop trash",
            paths=[XDG_DATA / "Trash"],
        ),
        "downloads": Target(
            "downloads", "Downloads", "Files in ~/Downloads you choose to remove "
            "(moved to Trash, never deleted outright)",
            paths=[HOME / "Downloads"], file_mode=True,
        ),
    }

    if shutil.which("journalctl"):
        targets["journal"] = Target(
            "journal", "Old journal logs", "Vacuums systemd journal to 200 MB",
            root=True, command=["journalctl", "--vacuum-size=200M"],
            estimate_path=Path("/var/log/journal"),
        )

    pm = detect_package_manager()
    if pm:
        cmd, cache_dir = PACKAGE_MANAGERS[pm]
        targets["packages"] = Target(
            "packages", f"Package cache ({pm})",
            "Downloaded package files no longer needed",
            root=True, command=cmd, estimate_path=cache_dir,
        )

    if shutil.which("flatpak"):
        targets["flatpak"] = Target(
            "flatpak", "Unused Flatpak runtimes",
            "Runtimes no installed app needs",
            command=["flatpak", "uninstall", "--unused", "-y"],
        )

    if shutil.which("docker"):
        targets["docker"] = Target(
            "docker", "Docker leftovers",
            "Stopped containers, dangling images, unused networks",
            root=True, command=["docker", "system", "prune", "-f"],
        )

    return targets


TARGETS: dict[str, Target] = build_targets()



def preview(t: Target, older_than_days: int | None = None) -> int:
    """Print what a target would free and return the estimated bytes."""
    if t.file_mode:
        files = sorted(scan_files(HOME / "Downloads", older_than_days),
                       key=lambda x: x[1], reverse=True)
        total = sum(s for _, s, _ in files)
        print(f"\n[{t.name}] {len(files)} file(s), {human(total)}")
        for p, s, _ in files[:50]:
            print(f"   {human(s):>10}  {p}")
        if len(files) > 50:
            print(f"   ... and {len(files) - 50} more")
        return total
    if t.command:
        size = dir_size(t.estimate_path) if t.estimate_path and t.estimate_path.exists() else 0
        note = f"~{human(size)}" if size else "size unknown"
        print(f"\n[{t.name}] runs: {' '.join(t.command)}  ({note})")
        return size
    total = sum(dir_size(p) for p in t.paths if p.exists())
    print(f"\n[{t.name}] ~{human(total)} in {', '.join(str(p) for p in t.paths)}")
    return total


def elevate_prefix(use_pkexec: bool) -> list[str]:
    if os.geteuid() == 0:
        return []
    return ["pkexec"] if use_pkexec else ["sudo"]


def clean(t: Target, older_than_days: int | None = None, use_pkexec: bool = False) -> None:
    if t.file_mode:
        files = [p for p, _, _ in scan_files(HOME / "Downloads", older_than_days)]
        for p in files:
            trash_file(p)
        print(f"Moved {len(files)} file(s) to Trash.")
        return
    if t.command:
        cmd = (elevate_prefix(use_pkexec) if t.root else []) + t.command
        subprocess.run(cmd, check=False)
        return
    for base in t.paths:
        if not base.exists():
            continue
        for child in base.iterdir():
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child, ignore_errors=True)
            else:
                child.unlink(missing_ok=True)


def trash_file(p: Path) -> None:
    """Send a file to the desktop trash when gio is available."""
    if shutil.which("gio"):
        subprocess.run(["gio", "trash", str(p)], check=False)
    else:
        p.unlink(missing_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Selectable Linux disk cleaner")
    ap.add_argument("--list", action="store_true", help="list available targets")
    ap.add_argument("--select", help="comma-separated target keys, or 'all'")
    ap.add_argument("--older-than", type=int, metavar="DAYS",
                    help="for downloads: only files older than DAYS")
    ap.add_argument("--dry-run", action="store_true", help="preview only")
    ap.add_argument("--yes", action="store_true", help="skip confirmation")
    args = ap.parse_args()

    if args.list or not args.select:
        print(f"System: {distro_name()} (package manager: {detect_package_manager() or 'none found'})\n")
        for t in TARGETS.values():
            tag = " (root)" if t.root else ""
            print(f"{t.key:<10} {t.name}{tag}: {t.description}")
        return 0

    keys = list(TARGETS) if args.select == "all" else args.select.split(",")
    unknown = [k for k in keys if k not in TARGETS]
    if unknown:
        print(f"Unknown target(s): {', '.join(unknown)}", file=sys.stderr)
        return 2

    selected = [TARGETS[k] for k in keys]
    # Downloads is never included by "all" unless explicitly named
    if args.select == "all":
        selected = [t for t in selected if not t.file_mode]

    for t in selected:
        preview(t, args.older_than)
        if args.dry_run:
            continue
        if not args.yes and input(f"Clean {t.name}? [y/N] ").lower() != "y":
            print("Skipped.")
            continue
        clean(t, args.older_than)
    return 0


if __name__ == "__main__":
    sys.exit(main())
