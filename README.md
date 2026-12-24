# DiskClean

DiskClean is an open-source disk-cleaning utility for Linux. It provides a command-line interface and a PySide6 graphical interface for reviewing disk usage and managing selected cleanup tasks.

**Lightweight by design. No ads. Open source under GPL-3.0.**

> DiskClean is designed to support a range of Linux distributions. Cleanup options depend on the distribution, installed package manager, optional tools, and user permissions. Always review a cleanup action before confirming it.

## Features

- **CLI and GUI:** Use `diskclean` from a terminal or launch DiskClean’s graphical interface.
- **Disk usage inspection:** Scan a selected folder and identify large files and subfolders.
- **Preview before cleanup:** Review the estimated space to be freed before confirming cleanup actions.
- **Dry-run support:** Preview applicable operations without performing the cleanup.
- **Downloads review:** Optionally inspect files in `~/Downloads`, select individual files, and move selected items to Trash.
- **XDG-aware paths:** Use `XDG_CACHE_HOME` and `XDG_DATA_HOME` when set, with standard home-directory paths as fallbacks.
- **Optional cleanup targets:** Flatpak, Docker, and system journal cleanup options are shown only when the corresponding tools are available.
- **Minimal elevated access:** User-owned cleanup tasks do not require administrator privileges. System-wide tasks may request elevation.
- **No ads:** DiskClean is intended to provide its features without advertisements.

## Supported systems

DiskClean targets Linux. It reads distribution information from `/etc/os-release` and checks for supported package managers at runtime, including:

- `apt`
- `dnf`
- `yum`
- `pacman`
- `zypper`
- `apk`
- `xbps`
- `eopkg`

Compatibility is not identical across all distributions. Available package cleanup operations depend on the detected package manager and how the distribution configures it. Optional targets also depend on whether Flatpak, Docker, or `journalctl` is installed.

The graphical interface requires PySide6. Some system-wide cleanup actions may require `sudo` in the CLI or `pkexec` in the GUI. DiskClean does not need administrator access for ordinary user-cache, Trash, or Downloads tasks.

## Cleanup targets

| Target | What it does | Typical permissions |
|---|---|---|
| User cache | Cleans the configured user cache directory, or `~/.cache` by default | User |
| Trash | Manages the user’s Trash directory | User |
| Downloads | Lets you select individual files to move to Trash using `gio trash` | User |
| Package cache | Runs the relevant cleanup operation for a detected package manager | Administrator may be required |
| Journal logs | Offers journal cleanup using a size limit | Administrator may be required |
| Flatpak runtimes | Offers removal of unused Flatpak runtimes when Flatpak is installed | User, depending on installation |
| Docker leftovers | Offers Docker system pruning when Docker is installed | Administrator may be required |

DiskClean’s Downloads view is capped at 500 entries. Review selected items carefully before moving them to Trash.

## Safety

DiskClean is designed to make cleanup actions reviewable:

- It provides a preview of estimated space savings before confirmation.
- It supports dry-run behavior where applicable.
- Destructive operations require confirmation.
- User-level tasks are separated from system-level tasks where possible.
- Downloads files are moved to Trash rather than permanently deleted.

Space estimates are approximate and can change while files are being modified. Package-manager, journal, Flatpak, and Docker cleanup behavior is controlled partly by the corresponding system tool. Read the confirmation dialog and command description before proceeding.

## Install a release

Download the package that matches your system from the project's GitHub Releases page:

- **AppImage:** Generic Linux package.
- **RPM:** Fedora, RHEL, openSUSE, and compatible systems, subject to package compatibility.
- **DEB:** Debian, Ubuntu, and compatible systems, subject to package compatibility.

The GUI requires PySide6. The project's packaging and dependency metadata specify how dependencies are installed for each package format. Optional cleanup tools such as Flatpak, Docker, and `journalctl` must be installed separately to use their corresponding targets.

### AppImage

Make the downloaded AppImage executable, then launch it:

```bash
chmod +x diskclean-1.0.0-x86\_64.AppImage
./diskclean-1.0.0-x86\_64.AppImage

### Screenshots 
<img width="820" height="592" alt="image" src="https://github.com/user-attachments/assets/a530e8bb-c13f-4545-85e5-a2d0da560ebc" />

