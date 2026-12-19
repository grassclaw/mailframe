# Contributing

1. Fork, branch from `main`, and keep one change per commit.
2. Commit subjects follow Conventional Commits: `<type>(<scope>): <summary>`, lowercase, imperative,
   72 characters or fewer. Types: feat, fix, docs, test, refactor, perf, build, ci, chore.
3. Run the gate before you push: `make check`. It runs the unit tests, builds and checks the three examples,
   then compares the project page's copies of the mail HTML with what it just built.
4. A change to how the mail is drawn comes with a fresh `out/` folder under each example and, if you have
   Chrome or Chromium, a fresh `make preview`.
   Then run `make site`: the project page in `docs/` shows the built examples. The gate fails when the page's
   copy of a mail's HTML differs from a fresh build, and a test holds the page's images to the committed examples.
5. A claim about a mail client says how it was established: seen (which client, when), documented
   (where), or not tested. The table in the README is the record; change it only with evidence.

The README's header, section rules and footer are drawn by [markframe](https://github.com/grassclaw/markframe) from
`brand/readme/spec.json`. After changing that spec or a README heading, re-render from a markframe checkout and commit the result:

```sh
python3 scripts/render.py ../mailframe/brand/readme/spec.json -o ../mailframe/brand/readme --asset-prefix ./brand/readme \
  --update-readme ../mailframe/README.md --repo-root ../mailframe --check --clean --check-links --check-contrast
```

Report a mail client that breaks the example by opening an issue with the client, its version, the
platform and a screenshot.
