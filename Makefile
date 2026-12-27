KVERSION ?= $(shell uname -r)
KDIR ?= /lib/modules/$(KVERSION)/build
CACHE ?= $(HOME)/.cache/mbp143
OUT ?= $(CURDIR)/build/$(KVERSION)
DRIVERS ?= t1 audio
export KVERSION KDIR CACHE OUT DRIVERS DESTDIR
.PHONY: modules fetch install uninstall
modules fetch install uninstall:
	@bash portable/kbuild.sh $@
