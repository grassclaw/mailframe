.PHONY: check test example preview site site-fresh

# The gate: unit tests, build and check the two examples the README shows, then hold the project page's
# copies of the mail HTML to what was just built.
check: test example site-fresh

test:
	python3 -m unittest discover -s tests -v

example:
	python3 -m mailframe build examples/checkin/mail.json --out examples/checkin/out
	python3 -m mailframe check examples/checkin/mail.json --out examples/checkin/out
	python3 -m mailframe build examples/export/mail.json --out examples/export/out
	python3 -m mailframe check examples/export/mail.json --out examples/export/out

# Needs Chrome or Chromium on the machine.
preview:
	python3 -m mailframe preview --out examples/checkin/out
	python3 -m mailframe preview --out examples/export/out

# The project page in docs/ shows the built examples themselves. Copy them in after a build.
site: example
	for name in checkin export; do \
		mkdir -p docs/examples/$$name/images; \
		cp examples/$$name/out/index.html docs/examples/$$name/index.html; \
		cp examples/$$name/out/images/hero.gif examples/$$name/out/images/mark.png docs/examples/$$name/images/; \
	done
	cp brand/mark.svg docs/mark.svg

# The HTML is the same on every machine; the hero depends on the fonts found, so only the HTML is compared here.
site-fresh:
	cmp examples/checkin/out/index.html docs/examples/checkin/index.html
	cmp examples/export/out/index.html docs/examples/export/index.html
