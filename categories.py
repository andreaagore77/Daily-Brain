"""Keyword rules that sort tasks into categories, plus a helper that
splits a spoken or typed "brain dump" into separate tasks."""

import re

# Built-in categories. Each has a list of keywords. Categories are
# checked in this order, and the first match wins. A person's own
# custom categories are checked BEFORE these (see categorize below).
CATEGORIES = {
    "School": ["exam", "homework", "study", "class", "lecture",
               "assignment", "quiz", "professor"],
    "Business": ["invoice", "client", "order", "product", "grant",
                 "funding", "sponsor"],
    "Health & Wellness": ["doctor", "dentist", "appointment", "checkup",
                          "therapy", "pharmacy", "prescription", "workout",
                          "gym", "yoga", "meditate", "vitamins"],
    "Work": ["meeting", "shift", "report", "email", "deadline",
             "project", "call"],
}

# Not a starting point: a task only lands here if NO keyword list matches.
DEFAULT_CATEGORY = "Personal"


def matches(task, keyword):
    """True if the keyword appears in the task as a whole word.

    "recall" does NOT count as "call". Simple plurals do count:
    "exams" matches "exam" and "classes" matches "class".
    """
    # \b means "word boundary"; (s|es)? allows an optional plural ending.
    pattern = r"\b" + re.escape(keyword.lower()) + r"(s|es)?\b"
    return re.search(pattern, task.lower()) is not None


def categorize(task, custom_categories=None, learned=None):
    """Return the category for one task.

    custom_categories is a list like
        [{"name": "Kids", "keywords": ["soccer", "daycare"]}]
    learned is what Daily Brain picked up from this person moving tasks,
    like {"mom": "Personal"} (see learn_from_move below).

    Order: the person's own categories, then what it learned from them,
    then the built-in keywords. So a person's own habits always win.
    """
    for c in custom_categories or []:
        if any(matches(task, keyword) for keyword in c["keywords"]):
            return c["name"]
    if learned:
        for word in task_words(task):
            if word in learned:
                return learned[word]
    for category, keywords in CATEGORIES.items():
        if any(matches(task, keyword) for keyword in keywords):
            return category
    return DEFAULT_CATEGORY


# Words too common to tell us anything about what a task is.
COMMON_WORDS = set("""
a an the my our your his her their this that these those some any more
to for of in on at by with from into about up down out off over and or
but so then also just too very really need needs get got go going do
make take put send text finish start set new old today
tomorrow tonight week morning night later soon it its it's i me we us
you all one two three back things thing stuff
pay buy clean fix book schedule pick drop wash write read watch plan
look find bring grab sign fill update review reply print try ask tell
""".split())  # the last two lines are everyday action words

BUILT_IN_KEYWORDS = {k for keywords in CATEGORIES.values() for k in keywords}


def word_stem(word):
    """Very simple plural trimming so "shops" and "shop" count as one."""
    if len(word) > 4 and word.endswith("es") and word[-3] in "sxz":
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def task_words(task):
    """The meaningful words in a task, e.g. "Call my mom" -> {"mom"}."""
    words = {word_stem(w) for w in re.findall(r"[a-z']+", task.lower())}
    return {w for w in words if len(w) >= 3 and w not in COMMON_WORDS}


def learn_from_move(task, category, learned):
    """Remember where this person put a task, so similar tasks follow.

    Moving "Call mom" to Personal teaches {"mom": "Personal"}. Built-in
    keywords like "call" are not learned, so "call my client" still goes
    to Work. Returns the words that were learned.
    """
    new_words = [w for w in task_words(task) if w not in BUILT_IN_KEYWORDS]
    for w in new_words:
        learned[w] = category
    return new_words


# Filler phrases people say out loud before a task. Longer phrases come
# first so "ok so" is removed as a whole before "ok" is checked.
FILLER_STARTS = [
    "don't forget to", "i've got to", "remember to", "i need to",
    "i have to", "i should", "i gotta", "let's add", "lets add",
    "and then", "okay so", "ok so", "k so", "as well as",
    "and", "then", "also", "plus", "okay", "ok", "so", "k", "um", "uh",
]

# A list number like "1." or "2)" (not part of a price or time like "$3.50").
LIST_NUMBER = r"(?<![^\s])\d{1,2}[.)](?=\s)"

# A bullet at the start of a line, like "- milk", "* milk" or "• milk".
BULLET = r"^[ \t]*[-*•][ \t]+"

# Words that show a line ending in ":" is an intro, not a task.
HEADER_WORDS = r"\b(tasks?|to-?dos?|to do|list|things|today'?s?|plan)\b"


def break_out_list(text):
    """Put each numbered item on its own line and remove the numbers.

    "1. sweep 2. trash 3. mop" -> "sweep\ntrash\nmop"
    Only counts as a list if there are at least 2 numbers, or a number
    starts a line, so "buy 2 apples" is never touched.
    """
    starts_a_line = re.search(r"(?m)^[ \t]*\d{1,2}[.)]\s", text)
    if starts_a_line or len(re.findall(LIST_NUMBER, text)) >= 2:
        text = re.sub(r"\s*" + LIST_NUMBER + r"\s*", "\n", text)
    return re.sub(BULLET, "", text, flags=re.MULTILINE)


def remove_headers(text):
    """Drop intro lines like "ok today's tasks for the shop:".

    A line is an intro if it ends with a colon, or if the part before a
    colon talks about tasks or a list ("my to do list: sweep, mop").
    "call mom: ask about dinner" is kept as a task.
    """
    kept = []
    for line in text.split("\n"):
        before, colon, after = line.partition(":")
        if colon and (not after.strip()
                      or re.search(HEADER_WORDS, before, re.IGNORECASE)):
            line = after  # keep only what came after the intro
        kept.append(line)
    return "\n".join(kept)


# Short titles that end with a period but don't end a sentence.
ABBREVIATIONS = r"\b(dr|mr|mrs|ms|prof|st|appt)\."


def clean_task(text):
    """Trim spaces, punctuation and filler words from the start of a task."""
    task = text.replace("’", "'").strip(" .,;!?\t\n")
    changed = True
    while changed:  # repeat, so "ok so let's add ..." is fully cleaned
        changed = False
        for filler in FILLER_STARTS:
            if task.lower() == filler:
                return ""  # the whole piece was just filler, e.g. "ok"
            if task.lower().startswith(filler + " "):
                task = task[len(filler):].strip(" .,;!?")
                changed = True
                break
    # Capitalize the first letter so the list looks neat.
    return task[:1].upper() + task[1:]


def word_count(text):
    return len(clean_task(text).split())


def split_on_and(piece):
    """Split on "and" only when BOTH sides have at least 2 words.

    "email my professor and call mom" -> 2 tasks
    "buy salt and pepper"             -> stays 1 task
    """
    parts = re.split(r"\s+and\s+", piece, flags=re.IGNORECASE)
    tasks = [parts[0]]
    for part in parts[1:]:
        if word_count(tasks[-1]) >= 2 and word_count(part) >= 2:
            tasks.append(part)
        else:
            tasks[-1] = tasks[-1] + " and " + part  # keep them together
    return tasks


def split_tasks(brain_dump, keep_together=()):
    """Turn one block of text into a list of separate tasks.

    Splits on new lines, commas, semicolons, sentence-ending periods,
    "as well as", and (carefully) "and".

    keep_together is a person's own list of phrases that must never be
    split, like "lemon pepper and garlic blend".

    Example:
        "ok so study for my exam, email my professor and pick up groceries"
        -> ["Study for my exam", "Email my professor", "Pick up groceries"]
    """
    text = brain_dump.replace("’", "'")

    # 1. Protect the person's keep-together phrases by swapping each one
    #    for a placeholder that contains nothing we split on.
    protected = {}
    for i, phrase in enumerate(p.strip() for p in keep_together if p.strip()):
        placeholder = f"KEEPTOGETHER{i}X"
        text, count = re.subn(re.escape(phrase), placeholder, text,
                              flags=re.IGNORECASE)
        if count:
            protected[placeholder] = phrase

    # 2. "Dr. Smith" shouldn't be split at the period, so hide that
    #    period for now and put it back at the end.
    text = re.sub(ABBREVIATIONS, r"\1ABBRDOT", text, flags=re.IGNORECASE)

    # 3. Put numbered items on their own lines, and skip intro lines.
    text = remove_headers(break_out_list(text))

    # 4. Split into pieces.
    pieces = re.split(r"[\n,;]+|\.(?=\s|$)|\bas well as\b", text,
                      flags=re.IGNORECASE)
    tasks = []
    for piece in pieces:
        for task in split_on_and(piece):
            # 5. Put the protected phrases back.
            for placeholder, phrase in protected.items():
                task = task.replace(placeholder, phrase)
            task = clean_task(task.replace("ABBRDOT", "."))
            if task:
                tasks.append(task)
    return tasks
