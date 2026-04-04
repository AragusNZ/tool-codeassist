PREFIX ?= /usr/local
DESTDIR ?=

.PHONY: install uninstall

install:
	install -d $(DESTDIR)$(PREFIX)/lib/codeassist/bin
	install -d $(DESTDIR)$(PREFIX)/lib/codeassist/lib
	install -d $(DESTDIR)$(PREFIX)/lib/codeassist/share
	install -m755 bin/codeassist $(DESTDIR)$(PREFIX)/lib/codeassist/bin/codeassist
	cd lib && find convert codeassist -name '*.py' -print | LC_ALL=C sort | while read -r _rel; do \
		_d="$(DESTDIR)$(PREFIX)/lib/codeassist/lib/$$(dirname "$$_rel")"; \
		install -d "$$_d"; \
		install -m644 "$$_rel" "$(DESTDIR)$(PREFIX)/lib/codeassist/lib/$$_rel"; \
	done
	install -m644 lib/convert/py.typed "$(DESTDIR)$(PREFIX)/lib/codeassist/lib/convert/py.typed"
	install -m644 lib/codeassist/py.typed "$(DESTDIR)$(PREFIX)/lib/codeassist/lib/codeassist/py.typed"
	install -m644 share/VERSION $(DESTDIR)$(PREFIX)/lib/codeassist/share/VERSION
	install -d $(DESTDIR)$(PREFIX)/share/man/man1
	install -m644 man/codeassist.1 $(DESTDIR)$(PREFIX)/share/man/man1/codeassist.1
	install -d $(DESTDIR)$(PREFIX)/bin
	ln -snf ../lib/codeassist/bin/codeassist $(DESTDIR)$(PREFIX)/bin/codeassist

uninstall:
	rm -f $(DESTDIR)$(PREFIX)/bin/codeassist
	rm -rf $(DESTDIR)$(PREFIX)/lib/codeassist
	rm -f $(DESTDIR)$(PREFIX)/share/man/man1/codeassist.1 \
		$(DESTDIR)$(PREFIX)/share/man/man1/codeassist.1.gz
