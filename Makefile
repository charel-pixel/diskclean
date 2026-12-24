PREFIX ?= /usr

install:
	install -Dm755 diskclean.py $(DESTDIR)$(PREFIX)/lib/diskclean/diskclean.py
	install -Dm755 gui.py $(DESTDIR)$(PREFIX)/lib/diskclean/gui.py
	install -Dm755 packaging/diskclean $(DESTDIR)$(PREFIX)/bin/diskclean
	install -Dm755 packaging/diskclean-gui $(DESTDIR)$(PREFIX)/bin/diskclean-gui
	install -Dm644 diskclean.desktop $(DESTDIR)$(PREFIX)/share/applications/diskclean.desktop
	install -Dm644 diskclean.svg $(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/diskclean.svg
	install -Dm644 LICENSE $(DESTDIR)$(PREFIX)/share/licenses/diskclean/LICENSE

