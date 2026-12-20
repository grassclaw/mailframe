.PHONY: check test example preview site site-fresh

# The gate: unit tests, build and check the four examples, then hold the project page's
# copies of the mail HTML to what was just built.
check: test example site-fresh

test:
	python3 -m unittest discover -s tests -v

example:
	for name in welcome release export branded; do \
		python3 -m mailframe build examples/$$name/mail.json --out examples/$$name/out || exit 1; \
		python3 -m mailframe check examples/$$name/mail.json --out examples/$$name/out || exit 1; \
	done

# Needs Chrome or Chromium on the machine.
preview:
	for name in welcome release export branded; do python3 -m mailframe preview --out examples/$$name/out || exit 1; done

# The project page in docs/ shows the built examples themselves. Copy them in after a build.
site: example
	for name in welcome release export; do \
		mkdir -p docs/examples/$$name/images; \
		cp examples/$$name/out/index.html docs/examples/$$name/index.html; \
		cp examples/$$name/out/images/hero.gif examples/$$name/out/images/mark.png docs/examples/$$name/images/; \
	done
	cp brand/mark.svg docs/mark.svg

# The HTML is the same on every machine; the hero depends on the fonts found, so only the HTML is compared here.
site-fresh:
	for name in welcome release export; do cmp examples/$$name/out/index.html docs/examples/$$name/index.html || exit 1; done
