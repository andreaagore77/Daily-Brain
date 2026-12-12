"""Spots groups of tasks that could use their own category.

It looks at each person's own list, in every category, so it fits
whatever they actually write. When several tasks share a theme or a
word, Daily Brain offers to make a category for them. Suggestions the
person turns down are remembered and not shown again. Everything here
is simple rules, no AI service.
"""

from categories import (BUILT_IN_KEYWORDS, CATEGORIES, DEFAULT_CATEGORY, matches,
                        task_words)

# Common themes people's lists fall into. If 2 or more tasks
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

def candidate_tasks(tasks, custom_categories):
    """Tasks that could move: not done, and not already in one of the
    person's own categories. Tasks moved by hand are left alone, unless
    they were moved to Personal, the catch-all."""
    own = {c["name"] for c in custom_categories}
    return [t for t in tasks
            if not t.get("done") and t["category"] not in own
            and (not t.get("moved") or t["category"] == DEFAULT_CATEGORY)]


def find_suggestion(tasks, custom_categories=(), dismissed=()):
    """Return the best category suggestion, or None.

    A suggestion looks like
        {"name": "Home", "icon": "🏠", "keywords": ["sweep", "mop"],
         "task_ids": [...], "tasks": ["Sweep", "Mop the floor"]}
    It needs at least 2 tasks from any category (other than the
    person's own) that share a theme or a word. Names the person already has, or
    said "No thanks" to, are skipped.
    """
    pool = candidate_tasks(tasks, custom_categories)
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
        # Only catch-all (Personal) tasks, so a Business "pay invoice"
        # isn't pulled into Money.
        hits = [t for t in pool if t["category"] == DEFAULT_CATEGORY and any(matches(t["task"], k) for k in theme["keywords"])]
        if len(hits) >= 2:
            used = [k for k in theme["keywords"] if any(matches(t["task"], k) for t in hits)]
            # Save the whole theme list, so future tasks sort here too.
            options.append((len(hits), name, theme["icon"], theme["keywords"], hits, used))

    # 2. A word several tasks share, in any category, like "shop" in
    #    "sweep the shop" and "restock the shop shelves".
    by_word = {}
    for t in pool:
        # Built-in keywords like "report" already sort tasks, so skip them.
        for w in task_words(t["task"]) - BUILT_IN_KEYWORDS:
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
