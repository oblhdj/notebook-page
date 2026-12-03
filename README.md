# notebook-page

HEAD
A Claude Code skill (and standalone script) that turns a short Markdown page into a notebook-style HTML guide: lined paper, coloured boxes, tables, checklists and answer boxes saved in the reader's browser.

A Claude Code skill (and standalone script) that turns a short Markdown page into a notebook-style HTML guide, with lined paper, coloured boxes, tables, checklists and answer boxes saved in the reader's browser.
origin/develop

The LLM only ever writes a small `.md` page file. `notebook_page.py` does all the HTML, so you never read or edit the big guide file by hand, and a page costs about as many tokens as its text.123

## Install

Copy this folder into your Claude Code skills directory, e.g.:

```
git clone https://github.com/<you>/notebook-page.git ~/.claude/skills/notebook-page
```

(On Windows, `~/.claude/skills/notebook-page` is usually `C:\Users\<you>\.claude\skills\notebook-page`.)

Claude Code will then offer `/notebook-page` as a skill. You can also run the script directly without Claude Code — see below.

## Requirements

- Python 3.8 or later (no extra packages to install)
- Works the same on Windows, macOS and Linux

## Usage

```
python notebook_page.py add  GUIDE.html page.md          # inserts before the last page
python notebook_page.py add  GUIDE.html page.md --at 3   # inserts as page 3
python notebook_page.py new  OUT.html pages.md --from templates/guide-template.html --name "My Guide"
python notebook_page.py check GUIDE.html                 # list pages, test links and ids
```

`add` keeps a backup `GUIDE.html.bak` and renumbers pages and prev/next buttons automatically.

## Page format

```
# Page heading
tab: Short name for the page menu
tags: !red tag, normal tag

Plain lines become paragraphs. Inline: **bold**, *italic*, ==highlight==, `code`, [link](https://…)

### Small heading
- bullet
  - sub-bullet (2 spaces)
1. numbered

| Header | Header |
|---|---|
| ok: green cell | no: red cell |

::: goal Box title          (kinds: goal red, tip green, warn orange, blue, yellow)
any content, lists, tables
:::

$$ r = v · t / 2            (boxed equation)
!small grey small note
[ ] checklist item          (ticks are saved in the browser)
?? Question label | placeholder text   (answer box, saved in the browser)
>> Done when: …             (green "done" line)
===                         (starts the next page, when one file holds several pages)
```

See [SKILL.md](SKILL.md) for the full rules, and [examples/](examples/) for two complete sample pages.

## Why

Free or token-limited LLMs can write a page in this format cheaply (it's just text), and the heavy lifting — HTML, CSS, page numbering, nav buttons, saved state — is all handled by the script, deterministically, every time.

## License

MIT — see [LICENSE](LICENSE).
