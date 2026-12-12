"""Spots groups of tasks that could use their own category.

Personal is the catch-all: a task lands there when nothing else fits.
When several Personal tasks share a theme, Daily Brain offers to make a
new category for them. Everything here is simple rules, no AI service.
"""

import re

from categories import CATEGORIES, DEFAULT_CATEGORY, matches

# Common themes people's lists fall into. If 2 or more Personal tasks
# match one of these, Daily Brain suggests it as a category.
THEMES = {
    "Errands": {"icon": "🛒", "keywords": [
        "buy", "groceries", "grocery", "store", "shopping", "target",
        "walmart", "costco", "mall", "post office"]},
    "Home": {"icon": "🏠", "keywords": [
        "clean", "laundry", "dishes", "sweep", "mop", "vacuum", "trash",
        "garbage", "recycling", "dust", "fold", "tidy", "organize"]},
    "Money": {"icon": "💰", "keywords": [
        "pay", "bill", "rent", "bank", "budget", "taxes", "insurance",
        "credit card", "venmo", "zelle"]},
    "Pets": {"icon": "🐾", "keywords": [
        "dog", "cat", "vet", "puppy", "kitten", "litter", "pet"]},
    "Kids": {"icon": "👶", "keywords": [
        "kids", "daycare", "babysitter", "diaper", "pediatrician",
        "school pickup", "soccer practice"]},
    "Family & Friends": {"icon": "🙏", "keywords": [
        "mom", "dad", "grandma", "grandpa", "sister", "brother",
        "birthday", "aunt", "uncle", "cousin"]},
}

# Words too common to make a good category on their own.
COMMON_WORDS = set("""
a an the my our your his her their this that these those some any more
to for of in on at by with from into about up down out off over and or
but so then also just too very really need needs get got go going do
make take put send text call check finish start set new old today
tomorrow tonight week morning night later soon it its it's i me we us
you all one two three back things thing stuff
""".split())


def personal_tasks(tasks):
    return [t for t in tasks if t["category"] == DEFAULT_CATEGORY and not t.get("done")]


def word_stem(word):
    """Very simple plural trimming so "shops" and "shop" count as one."""
    if len(word) > 4 and word.endswith("es") and word[-3] in "sxz":
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def find_suggestion(tasks, custom_categories=(), dismissed=()):
    """Return the best category suggestion, or None.

    A suggestion looks like
        {"name": "Home", "icon": "🏠", "keywords": ["sweep", "mop"],
         "task_ids": [...], "tasks": ["Sweep", "Mop the floor"]}
    It needs at least 2 Personal tasks. Names the person already has, or
    said "No thanks" to, are skipped.
    """
    pool = personal_tasks(tasks)
    if len(pool) < 2:
        return None
    taken = {c["name"].lower() for c in custom_categories}
    taken |= {n.lower() for n in CATEGORIES} | {DEFAULT_CATEGORY.lower()}
    skip = taken | {d.lower() for d in dismissed}
    options = []

    # 1. Known themes, like Home or Errands.
    for name, theme in THEMES.items():
        if name.lower() in skip:
            continue
        hits = [t for t in pool if any(matches(t["task"], k) for k in theme["keywords"])]
        if len(hits) >= 2:
            used = [k for k in theme["keywords"] if any(matches(t["task"], k) for t in hits)]
            # Save the whole theme list, so future tasks sort here too.
            options.append((len(hits), name, theme["icon"], theme["keywords"], hits, used))

    # 2. A word several tasks share, like "shop" in
    #    "sweep the shop" and "restock the shop shelves".
    by_word = {}
    for t in pool:
        words = {word_stem(w) for w in re.findall(r"[a-z']+", t["task"].lower())}
        for w in words:
            if len(w) >= 3 and w not in COMMON_WORDS:
                by_word.setdefault(w, []).append(t)
    for word, hits in by_word.items():
        name = word.title()
        if len(hits) >= 2 and name.lower() not in skip:
            options.append((len(hits), name, "📌", [word], hits, [word]))

    if not options:
        return None
    # Most tasks wins. On a tie, a known theme (listed first) wins.
    count, name, icon, keywords, hits, _ = max(options, key=lambda o: o[0])
    return {"name": name, "icon": icon, "keywords": list(keywords),
            "task_ids": [t["id"] for t in hits], "tasks": [t["task"] for t in hits]}
