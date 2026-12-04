# Top-level Makefile for TF0070RGB.
# eagle/ - Gerbers, schematic PDF, BOM/CPL (terriblefire78/eagle:v1, eagle-pdf)

.PHONY: all eagle clean help

all: eagle

eagle:
	$(MAKE) -C eagle all

clean:
	$(MAKE) -C eagle clean

help:
	$(MAKE) -C eagle help
