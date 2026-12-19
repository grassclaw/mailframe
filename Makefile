.PHONY: check test example preview

# The gate: unit tests, then build and check the two examples the README shows.
check: test example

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
