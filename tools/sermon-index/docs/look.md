# Look and branding

All of this is in `[branding]` in `church.toml`. Build and view locally to try things:

```sh
uv run python -m sermons.build --no-pagefind
uv run python -m http.server -d ../../dist 8000
```

## Start with a theme

```toml
[branding]
theme = "classic"
```

| Theme | Look |
| --- | --- |
| `classic` | Black header, blue accent, rounded corners. |
| `midnight` | Black and gold, dark on every device, engraved-style capitals. |
| `paper` | Light header, warm background, serif headings. |
| `bold` | Coloured header, square corners, condensed headings. |

Anything you set below is laid over the theme.

## Name, logo and icons

- `wordmark_bold` and `wordmark_plain` are the name in the header.
- `assets` names the folder for your own files. It is `branding` in a new repository.
  Anything in it replaces the built-in file of the same name:
  `favicon.svg`, `favicon.ico`, `apple-touch-icon.png` (180×180), and `share.png`
  (1200×630, the picture shown when a link is shared).
- `logo` is the file name of the header logo, in that folder. SVG or PNG. Leave it empty
  for no logo.

## Colours and fonts

`[branding.colors]` and `[branding.colors.dark]` set colours for light and dark mode.
`accent` is the one to change first: links, buttons and highlights follow it. `band` is the
header. `[branding.fonts]` sets the heading and body fonts and the stylesheet that loads
them (a Google Fonts link works).

## Shape and layout

```toml
[branding.style]
sermon_list = "cards"       # "rows" (compact text) or "cards" (a grid with pictures)
radius = "12px"             # roundness of boxes; "0px" for square
pills = "round"             # passage and topic labels: "round" or "square"
wordmark_case = "upper"     # "upper" or "normal"
heading_case = "upper"      # "upper" or "normal"
logo_height = "2rem"
width = "normal"            # "narrow", "normal" or "wide"
```

Cards suit a YouTube source, where every sermon has a picture.

## Going further

- `stylesheet = "custom.css"` loads a stylesheet of your own from the assets folder, after
  the built-in one. Use it for anything the settings do not reach.
- `templates = "branding/templates"` names a folder of replacement page templates. A file
  there with the same name as one in `tools/sermon-index/sermons/templates/` is used instead. A page you replace
  stops receiving improvements when you [update](updating.md), so prefer settings and CSS.

Avoid editing anything inside `tools/`, such as the built-in `style.css` or templates, for
the same reason.

## Other things you can turn off

- `[site] credit = false` removes the "Created with the Sermon Indexer" line in the footer.
- The Speakers page appears by itself once more than one person has preached.
