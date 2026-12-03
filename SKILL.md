---
name: notebook-page
description: Add a page to (or create) one of our notebook-style HTML guides. The LLM writes only a short page .md; notebook_page.py turns it into HTML. Use for any "put this in the guide/html" request.
---

# notebook-page
Use it whenever the user wants a page added to an existing notebook-style HTML guide, or wants a brand-new guide started. Never use it to write the guide's HTML directly.
Rule for the LLM: do NOT read or write the guide HTML. Write only a page file in the format below, save it as a `.md` file, then run the script. That keeps it cheap: a page costs as many tokens as its text.

## Run
```
python ~/.claude/skills/notebook-page/notebook_page.py add  GUIDE.html page.md          # inserts before the last page
python ~/.claude/skills/notebook-page/notebook_page.py add  GUIDE.html page.md --at 3   # inserts as page 3
python ~/.claude/skills/notebook-page/notebook_page.py new  OUT.html pages.md --from ~/.claude/skills/notebook-page/templates/guide-template.html --name "My Guide"
python ~/.claude/skills/notebook-page/notebook_page.py check GUIDE.html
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

## Prompt to paste into a free LLM
> Write a page in this format (paste the "Page format" block). Content: <your notes>. Reply with the page text only, no explanation, no HTML.

Then save the reply as `page.md` and run `add`.
