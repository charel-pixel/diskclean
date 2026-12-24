Name:           diskclean
Version:        1.0.0
Release:        1%{?dist}
Summary:        Clean up disk space on Linux
License:        GPL-3.0-only
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
Requires:       python3, python3-pyside6

%description
Scan folders and clear caches, trash, old logs, and unused packages.

%prep
%setup -q

%install
make install DESTDIR=%{buildroot} PREFIX=/usr

%files
%{_bindir}/diskclean
%{_bindir}/diskclean-gui
%{_prefix}/lib/diskclean/diskclean.py
%{_prefix}/lib/diskclean/gui.py
%{_datadir}/applications/diskclean.desktop
%{_datadir}/icons/hicolor/scalable/apps/diskclean.svg
%license %{_datadir}/licenses/diskclean/LICENSE

%changelog
* Thu Dec 24 2026 charel <charel@gmail.com> - 1.0.0-1
- Initial release
