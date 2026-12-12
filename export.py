"""Turns a person's list into one friendly file they can download.

The file is a small web page: it opens in any browser on a phone or
computer, looks like a neat checklist, and prints nicely. Hidden inside
it is a copy of the list that Daily Brain can read back in, so the same
file is also the backup used to restore or move a list.
"""

import html
import json
import re
from datetime import date

# The hidden copy of the list sits inside this tag in the page.
DATA_TAG = re.compile(
    r'<script type="application/json" id="daily-brain-data">(.*?)</script>', re.DOTALL)

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>My Daily Brain list, {date_text}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         background: #f6f6f8; color: #1f2933; margin: 0; padding: 24px 16px; }}
  main {{ max-width: 560px; margin: 0 auto; }}
  h1 {{ font-size: 1.6rem; margin: 0; }}
  .sub {{ color: #6b7280; margin: 4px 0 6px; }}
  .note {{ color: #9ca3af; font-size: .85rem; margin: 0 0 20px; }}
  section {{ background: #fff; border-radius: 14px; padding: 14px 18px; margin-bottom: 14px;
            box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
  h2 {{ font-size: 1.05rem; margin: 0 0 8px; }}
  h2 small {{ color: #9ca3af; font-weight: normal; }}
  label {{ display: flex; gap: 10px; align-items: flex-start; padding: 6px 0;
          font-size: 1rem; cursor: pointer; }}
  input {{ width: 18px; height: 18px; margin-top: 2px; accent-color: #4f46e5; flex: none; }}
  input:checked + span {{ text-decoration: line-through; color: #9ca3af; }}
  footer {{ color: #9ca3af; font-size: .8rem; text-align: center; margin-top: 18px; }}
  @media print {{ .note {{ display: none; }} body {{ background: #fff; }} section {{ box-shadow: none; border: 1px solid #ddd; }} }}
</style>
</head>
<body>
<main>
  <h1>🧠 My Daily Brain list</h1>
  <p class="sub">{date_text} · <span id="count">{done} of {total} done</span></p>
  <p class="note">Ticking boxes here is just for this page. It doesn't change your list in the app.</p>
{sections}
  <footer>Saved from Daily Brain. To bring this list back into the app,
  open “Back up or move your list” and restore this file.</footer>
</main>
<script type="application/json" id="daily-brain-data">{data}</script>
<script>
  // Keep the "X of Y done" line up to date as boxes are ticked.
  const boxes = document.querySelectorAll("input[type=checkbox]");
  const update = () => {{
    const done = [...boxes].filter(b => b.checked).length;
    document.getElementById("count").textContent =
      done === boxes.length && done > 0 ? `All ${{done}} done 🎉` : `${{done}} of ${{boxes.length}} done`;
  }};
  boxes.forEach(b => b.addEventListener("change", update));
</script>
</body>
</html>
"""


def list_page(state, categories, icon_for):
    """Build the page. categories is the display order; icon_for gives each icon."""
    tasks = state["tasks"]
    sections = []
    for category in categories:
        in_category = [t for t in tasks if t["category"] == category]
        if not in_category:
            continue
        items = "\n".join(
            f'    <label><input type="checkbox"{" checked" if t["done"] else ""}>'
            f'<span>{html.escape(t["task"])}</span></label>'
            for t in in_category)
        sections.append(
            f"  <section>\n    <h2>{icon_for(category)} {html.escape(category)} "
            f"<small>({len(in_category)})</small></h2>\n{items}\n  </section>")
    if not sections:
        sections.append("  <section>Your list is empty.</section>")

    # "</" is written as "<\/" so a task can never end the hidden tag early.
    data = json.dumps(state, ensure_ascii=False).replace("</", "<\\/")
    return PAGE.format(
        date_text=f"{date.today():%A, %B} {date.today().day}, {date.today().year}",
        done=sum(t["done"] for t in tasks), total=len(tasks),
        sections="\n".join(sections), data=data)


def read_backup(raw):
    """Read a downloaded list page, or an older .json backup, back into data."""
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    found = DATA_TAG.search(text)
    return json.loads(found.group(1) if found else text)
