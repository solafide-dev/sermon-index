# Updating

Your repository is a copy of this project, so improvements made later do not arrive by
themselves. `CHANGELOG.md` at the top of the project lists what changed in each version
and anything you need to do.

## If your copy is a fork

On your repository's page on GitHub, press **Sync fork**, then **Update branch**. If
GitHub says there are conflicts, do it on a computer instead (below).

## On a computer

```sh
git remote add upstream https://github.com/solafide-dev/sermon-index.git   # once
git fetch upstream
git merge upstream/main
```

A copy made before the project was rearranged into `tools/`, or made with "Use this
template", needs `--allow-unrelated-histories` on the merge the first time, and the steps
under that version in `CHANGELOG.md`.

git will ask you to settle any file changed on both sides. The rule of thumb:

- **Yours:** `church.toml`, everything in `data/`, everything in `branding/`, and the
  schedule in `.github/workflows/site.yml`.
- **The project's:** everything in `tools/` and `docs/`, and `AGENTS.md`, `README.md` and
  `CHANGELOG.md`.

A person or an AI agent can settle these; tell the agent that rule.

Then check it still works before pushing:

```sh
cd tools/sermon-index
uv sync
uv run python -m sermons.check
uv run python -m sermons.build
```

If `church.toml` needs a new setting, the build says so in plain words. New optional
settings have defaults, so an older `church.toml` keeps working. Compare yours with
`tools/sermon-index/church.example.toml`, which always shows every setting, to see what
is new.

This is why the guides suggest changing the look through `church.toml` and your
`branding/` folder instead of editing files in `tools/`: nothing of yours is then in the
way of an update.

This process has not been tested on a real church's repository yet.
