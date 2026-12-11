# Updating

Your repository is a copy of the tool, so improvements made later do not arrive by
themselves. To bring them in, on your own computer:

```sh
git remote add tool https://github.com/solafide-dev/sermon-index.git   # once
git fetch tool
git merge tool/main --allow-unrelated-histories
```

`--allow-unrelated-histories` is only needed the first time.

git will ask you to settle any file changed on both sides. The rule of thumb:

- **Yours:** `site.toml`, everything in `data/` except `data/bible/`, your assets folder,
  and the schedule in `.github/workflows/site.yml`.
- **The tool's:** everything in `sermons/`, `tests/` and `docs/`.

Then check it still works before pushing:

```sh
uv sync
uv run python -m sermons.build
```

If `site.toml` needs a new setting, the build says so in plain words. New optional
settings have defaults, so an older `site.toml` keeps working; compare with the tool's copy
to see what is new.

This is why the guides suggest changing the look through `site.toml`, your own stylesheet
and your own assets folder instead of editing the tool's files: nothing of yours is then
in the way of an update.

This process has not been tested on a real church's repository yet. A command that updates
`site.toml` between versions by itself is planned.
