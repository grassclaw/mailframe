# mailframe: agent guide

Read `SKILL.md` before writing or editing a mail spec. Read `docs/DESIGN.md` before changing the code.

- The gate is `make check`. Run it before any commit and read its exit status.
- The design is `docs/DESIGN.md`; the rules it rests on are in section 2 and each has a test.
- Never add a CSS background image, a `<style>` block, a script or a web font to the mail. `mailframe check` refuses them.
- Never claim a mail client works without saying how that was established. See the table in `README.md`.
- Use a project's own colours and its own mark. Do not copy another product's logo into a spec.
- Example data is fictional. Keep real names, real addresses and private hosts out of specs, tests and docs.
