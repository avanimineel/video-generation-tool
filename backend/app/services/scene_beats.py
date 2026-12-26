"""One row per person on a spoken line.

Characters, action, and motion stay the summary. Each row says who does what,
how that person moves, and which spoken words time it.
"""
from __future__ import annotations

import re

INKS = ("slate", "mustard", "burnt orange")

_MOVES = (
    ({"leave", "leaves", "leaving", "goodbye"}, "Wave, then drift out"),
    ({"walk", "walks", "walking", "enter", "enters", "entering", "open", "opens", "opening", "find", "finds"}, "Walk across"),
    ({"greet", "greets", "greeting", "wave", "waves", "waving", "hello"}, "Wave"),
    ({"offer", "offers", "offering"}, "Offer"),
    ({"stand", "stands", "standing"}, "Rise"),
    ({"sit", "sits", "sitting", "hold"}, "Hold"),
)
_BEATS = set().union(*(_words for _words, _move in _MOVES)) | {"come", "comes", "coming", "up", "run", "runs", "running"}
_MATCH_SKIP = {"when", "your", "into", "with", "from", "that", "this", "them", "they", "have", "been", "will", "then", "than", "after", "before"}
_WORD = re.compile(r"[a-z0-9']+")


def _clip(value, limit: int = 80) -> str:
    return " ".join(str(value or "").split())[:limit].strip()


def _tokens(text: str) -> list:
    return _WORD.findall((text or "").lower())


def _parts(text: str) -> list:
    text = " ".join(str(text or "").split())
    if not text:
        return []
    return [bit.strip(" .") for bit in re.split(r"\s*(?:,|;|\band\b)\s*", text, flags=re.I) if bit.strip(" .")]


def _move_parts(text: str) -> list:
    """A comma stays inside one move. 'Rise, then a slow push' is one instruction."""
    text = " ".join(str(text or "").split())
    if not text:
        return []
    return [bit.strip(" .") for bit in re.split(r"\s*(?:;|\band\b|\|)\s*", text, flags=re.I) if bit.strip(" .")]


def _physical_run(tokens: set) -> bool:
    return bool(tokens & {"run", "runs", "running"} and tokens & {"into", "across", "to", "toward", "towards", "away"})


def _is_beat(text: str) -> bool:
    tokens = set(_tokens(text))
    if tokens & (_BEATS - {"come", "comes", "coming", "up", "run", "runs", "running"}):
        return True
    if tokens & {"come", "comes", "coming"} and "into" in tokens:
        return True
    if _physical_run(tokens):
        return True
    return "get up" in (text or "").lower()


def _move_for(text: str) -> str:
    low = (text or "").lower()
    tokens = set(_tokens(text))
    if "get up" in low or tokens & {"stand", "stands", "standing"}:
        return "Rise"
    for words, move in _MOVES:
        if tokens & words:
            return move
    if tokens & {"come", "comes", "coming"} and "into" in tokens:
        return "Walk across"
    if _physical_run(tokens):
        return "Walk across"
    return "Hold"


def _place(who: str) -> bool:
    return bool(set(_tokens(who)) & {
        "room", "seat", "seats", "clinic", "school", "village", "house", "home",
        "dinner", "door", "table", "chair", "book", "flower",
    })


def _actor(whos: list) -> str:
    for who in whos:
        if not _place(who):
            return who
    return whos[0]


def _moving(who: str) -> bool:
    tokens = _tokens(who)
    return any(token.startswith("mov") or token in {"walk", "walking", "enter", "entering", "leave", "leaving"} for token in tokens)


def _seated(who: str) -> bool:
    return (not _place(who)) and bool(set(_tokens(who)) & {"sit", "sits", "sitting", "seated"})


def _story_seated(who: str) -> bool:
    return _seated(who) or who in {"you", "parent", "parents", "person seated"}


def _seated_who(whos: list, spoken: str) -> str:
    low = (spoken or "").lower()
    if not (("seated" in low) or ("your seat" in low) or ("get up" in low) or ("you're seated" in low)):
        return ""
    for who in whos:
        if _story_seated(who):
            return who
    living = [who for who in whos if not _place(who)]
    if len(living) >= 2:
        return living[-1]
    return living[0] if living else ""


def _pick_who(clause: str, whos: list, seated_who: str = "") -> str:
    if not whos:
        return "Person"
    tokens = set(_tokens(clause))
    low = (clause or "").lower()
    if tokens & {"leave", "leaves", "leaving", "goodbye", "walk", "walks", "walking", "enter", "enters", "entering", "come", "comes", "open", "opens", "find", "finds", "greet", "greets", "greeting", "wave", "waves", "hello"} or _physical_run(tokens):
        for who in whos:
            if _moving(who):
                return who
        if tokens & {"find", "finds"} and seated_who:
            return seated_who
        return _actor(whos)
    if "get up" in low or tokens & {"offer", "offers", "seat", "seated", "sit", "sits", "sitting"}:
        if seated_who and seated_who in whos:
            return seated_who
        for who in whos:
            if _seated(who):
                return who
        return _actor(whos)
    return _actor(whos)


def _match_action(clause: str, actions: list) -> str:
    keys = {token for token in _tokens(clause) if len(token) >= 4 and token not in _MATCH_SKIP}
    best = ""
    best_n = 0
    for action in actions:
        shared = len(keys & set(_tokens(action)))
        if shared > best_n:
            best, best_n = action, shared
    return best or clause


def _when(clause: str, does: str, spoken: str) -> str:
    spoken = " ".join(str(spoken or "").split())
    for phrase in (clause, does):
        phrase = " ".join(str(phrase or "").split())
        if phrase and spoken and phrase.lower() in spoken.lower():
            start = spoken.lower().find(phrase.lower())
            return spoken[start:start + len(phrase)].strip(" ,.")
    return _clip(clause or does or spoken, 80)


def _paint(rows: list) -> None:
    seen = {}
    count = 0
    for row in rows:
        ink = row.get("ink") if row.get("ink") in INKS else ""
        who = row.get("who") or "Person"
        if who in seen:
            row["ink"] = seen[who]
            continue
        row["ink"] = ink or INKS[count % len(INKS)]
        seen[who] = row["ink"]
        count += 1


def _character_motion(move: str) -> bool:
    low = (move or "").lower()
    if any(word in low for word in ("ease", "apart", "card", "word", "sides", "wind")):
        return False
    return bool(low)


def _apply_motion(rows: list, motion: str) -> None:
    moves = [move for move in _move_parts(motion) if _character_motion(move)]
    if not moves or not rows:
        return
    if len(moves) == len(rows):
        for row, move in zip(rows, moves):
            row["move"] = _clip(move, 80)
        return
    if len(moves) == 1:
        travel = [row for row in rows if row.get("move") != "Hold"]
        target = travel[0] if len(travel) == 1 else (rows[0] if not travel else None)
        if target is not None:
            target["move"] = _clip(moves[0], 80)
            return
    for row, move in zip(rows, moves):
        row["move"] = _clip(move, 80)


_STORY_SKIP = _MATCH_SKIP | _BEATS | {
    "give", "gives", "giving", "take", "takes", "taking", "make", "makes", "making",
    "stay", "stays", "staying", "keep", "keeps", "point", "talk", "line", "story",
    "picture", "pictures", "whole", "first", "next", "over", "under", "about",
    "their", "there", "where", "which", "while", "would", "could", "should",
    "everyone", "someone", "anyone", "people", "thing", "things", "same",
    "already", "still", "just", "only", "back", "down", "through", "across",
    "follow", "follows", "following", "spoken", "lines", "helps", "help",
}


_NAMED_PEOPLE = (
    "parent", "parents", "daughter", "daughters", "girl", "girls", "child", "children",
    "guest", "guests", "student", "students", "elder", "elders", "mentor", "mentors",
    "classmate", "teacher", "teachers", "family", "cousin", "sister", "mother", "father",
    "toddler", "toddlers", "person", "people", "boy", "woman", "man", "friend", "friends",
    "doctor", "patient", "nurse", "player", "coach", "worker", "customer", "neighbor",
    "baby", "babies", "husband", "wife", "son", "brother", "kid", "kids", "adult", "adults",
)
_ANIMALS = (
    "dog", "dogs", "cat", "cats", "bird", "birds", "horse", "horses", "cow", "cows",
    "goat", "goats", "sheep", "rabbit", "rabbits", "fish", "lion", "tiger", "elephant",
    "monkey", "mouse", "chicken", "duck", "pig", "fox", "wolf", "deer", "bear",
    "snake", "frog", "bee", "butterfly", "animal", "animals", "pet", "pets",
)
_PLANTS = (
    "flower", "flowers", "plant", "plants", "tree", "trees", "rose", "roses",
    "garden", "seed", "seeds",
)
_OBJECTS = (
    "book", "books", "seat", "seats", "chair", "chairs", "table", "tables",
    "door", "doors", "window", "windows", "dinner", "food", "plate", "cup",
    "bag", "phone", "letter", "gift", "ball", "toy", "house", "home", "school",
    "village", "room", "clinic",
)
_ALIASES = {"parenting": "parent"}
_LIVING = set(_NAMED_PEOPLE) | set(_ANIMALS) | set(_PLANTS) | set(_ALIASES.values())
_ROLE_NAMES = {"person walking in", "everyone", "everyone in the room", "person seated", "you"}
_SAME_CAST = (
    frozenset({"girl", "girls", "daughter", "daughters", "toddler", "toddlers", "child", "children", "kid", "kids"}),
    frozenset({"boy", "boys", "son", "sons"}),
)
_AGE_WORDS = {
    "one": "one", "two": "two", "three": "three", "four": "four", "five": "five",
    "six": "six", "seven": "seven", "eight": "eight", "nine": "nine", "ten": "ten",
    "1": "one", "2": "two", "3": "three", "4": "four", "5": "five",
    "6": "six", "7": "seven", "8": "eight", "9": "nine", "10": "ten",
}
_AGE_TOKEN = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|\d{1,2})"


def _living(name: str) -> bool:
    return name in _LIVING


def people_in_line(spoken: str) -> list:
    """The characters this spoken line names: people, animals, plants, and things."""
    text = " ".join(str(spoken or "").split())
    low = text.lower()
    tokens = set(_tokens(text))
    people = []

    def add(name: str) -> None:
        if name and name not in people and len(people) < 4:
            people.append(name)

    for token in _tokens(text):
        if token in _ALIASES:
            add(_ALIASES[token])
    for word in _NAMED_PEOPLE:
        if word in tokens:
            add(word)
    for word in _ANIMALS:
        if word in tokens:
            add(word)
    for word in _PLANTS:
        if word in tokens:
            add(word)
    named_here = [name for name in people if _living(name)]
    walking = "person walking in" in low or tokens & {"walk", "walks", "walking", "enter", "enters", "entering"} or "comes into" in low or "come into" in low
    if walking and not named_here:
        add("person walking in")
    if "everyone in the room" in low or "everyone" in tokens:
        add("everyone in the room" if "room" in tokens or "everyone in the room" in low else "everyone")
    if "person seated" in low or (("your seat" in low or "seated" in tokens) and "person walking in" not in people):
        add("person seated")
    for word in _OBJECTS:
        if word in tokens:
            stem = word[:-1] if word.endswith("s") and word[:-1] in _OBJECTS else word
            if stem in people or word in people:
                continue
            add(word)
    if "you" in tokens and not people:
        add("you")
    return people


def story_people(story: str) -> list:
    """The people named in the story, in the order the story names them."""
    people = []
    for part in _parts(story) or [story]:
        for person in people_in_line(part):
            if person not in people:
                people.append(person)
    if not people:
        people = people_in_line(story)
    return people


def _raw_cast(story: str, scenes: list) -> list:
    """Every name the story and the lines used, before names that mean the same people are joined."""
    names = []
    for person in story_people(story):
        if person not in _ROLE_NAMES and person not in names:
            names.append(person)
    for scene in scenes or []:
        for person in people_in_line((scene or {}).get("text") or ""):
            if person not in _ROLE_NAMES and person not in names:
                names.append(person)
    return names


def cast_aliases(story: str, scenes: list, names: list | None = None) -> dict:
    """Names that mean the same people in this story share one canonical name."""
    names = list(names if names is not None else _raw_cast(story, scenes))
    mapping = {}
    story_order = [person for person in story_people(story) if person not in _ROLE_NAMES]
    for group in _SAME_CAST:
        present = [name for name in names if name in group]
        if not present:
            continue
        ordered = [name for name in story_order if name in group]
        canonical = ordered[0] if ordered else present[0]
        for name in group:
            mapping[name] = canonical
    return mapping


def map_cast_name(name: str, mapping: dict | None) -> str:
    """A later name such as daughters becomes the story name that already has the look."""
    plain = " ".join(str(name or "").split())
    if not plain:
        return ""
    mapped = (mapping or {}).get(plain.lower())
    return mapped or plain


def map_rows(rows: list, mapping: dict | None) -> list:
    """Each On this line row uses the mapped story name."""
    mapped = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        item = dict(row)
        item["who"] = map_cast_name(item.get("who") or "", mapping) or item.get("who") or "Person"
        mapped.append(item)
    return mapped


def age_phrase(story: str, scenes: list | None = None) -> str:
    """The age the story gave the children, kept for every later name of those children."""
    text = " ".join(
        [str(story or "")]
        + [str((scene or {}).get("text") or "") for scene in (scenes or [])]
    ).lower()
    pair = re.search(rf"\b({_AGE_TOKEN})\s*(?:and|to|-)\s*({_AGE_TOKEN})\b", text)
    if pair:
        first = _AGE_WORDS.get(pair.group(1), pair.group(1))
        second = _AGE_WORDS.get(pair.group(2), pair.group(2))
        return f"{first} and {second}"
    single = re.search(rf"\b(?:aged|age|at)\s+({_AGE_TOKEN})\b", text)
    if single:
        return _AGE_WORDS.get(single.group(1), single.group(1))
    return ""


def story_cast(story: str, scenes: list) -> list:
    """The people of this story: named in the story, then named on the lines, with shared names joined."""
    names = _raw_cast(story, scenes)
    mapping = cast_aliases(story, scenes, names)
    canonical = []
    for person in names:
        mapped = map_cast_name(person, mapping)
        if mapped and mapped not in canonical:
            canonical.append(mapped)
    return canonical


def _look_for(name: str, planned: list, mapping: dict | None = None, ages: str = "") -> str:
    """A drawn look stays only when it names this character and adds no new person."""
    wanted = " ".join(str(name or "").split()).lower()
    aliases = {wanted}
    for alias, canonical in (mapping or {}).items():
        if canonical == wanted or alias == wanted:
            aliases.add(alias)
            aliases.add(canonical)
    look = ""
    for item in planned or []:
        if not isinstance(item, dict):
            continue
        named = " ".join(str(item.get("name") or item.get("characterId") or "").split()).lower()
        if named not in aliases and map_cast_name(named, mapping).lower() not in aliases:
            continue
        found = " ".join(str(item.get("look") or item.get("visualDescription") or "").split())[:180]
        if found and wanted in found.lower():
            look = found
            break
        if found:
            look = f"{name}: {found}"
            break
    if not look:
        kind = "person" if _living(name) else "thing"
        look = f"{name}: the same {kind} in every scene of this story, drawn so it can be recognized again."
    if ages and any(alias in _SAME_CAST[0] or alias in _SAME_CAST[1] for alias in aliases):
        if ages not in look.lower():
            look = f"{look} Age: {ages}."
    return look


_REJECT_SCENE_NAMES = _ROLE_NAMES | {
    "us", "we", "they", "them", "it", "somebody", "someone", "anyone",
    "five", "lost", "sits", "open", "thing", "things", "something", "nothing",
}


def character_bible(story: str, scenes: list, planned: list | None = None) -> list:
    """One drawn look per story character (honoring planned cast first, then story_cast)."""
    mapping = cast_aliases(story, scenes)
    ages = age_phrase(story, scenes)
    ordered_names = []
    for item in planned or []:
        if not isinstance(item, dict):
            continue
        raw_name = " ".join(str(item.get("name") or "").split())
        if not raw_name or raw_name.lower() in _REJECT_SCENE_NAMES:
            continue
        canonical = map_cast_name(raw_name, mapping)
        if canonical and canonical.lower() not in {n.lower() for n in ordered_names}:
            ordered_names.append(canonical)
    for name in story_cast(story, scenes):
        if name and name.lower() not in {n.lower() for n in ordered_names}:
            ordered_names.append(name)
    bible = []
    for index, name in enumerate(ordered_names[:10]):
        bible.append({
            "characterId": f"cast_{index}_{name.replace(' ', '_')}",
            "name": name,
            "visualDescription": _look_for(name, planned or [], mapping, ages),
            "anchorImagePath": "",
            "anchorImageUrl": "",
        })
    return bible


def bible_line(bible: list) -> str:
    """The cast sentence sent with every still and every move."""
    parts = []
    for item in bible or []:
        if not isinstance(item, dict):
            continue
        look = " ".join(str(item.get("visualDescription") or item.get("name") or "").split())
        if look:
            parts.append(look)
    return " ".join(parts)


def overlay_kind(still: str = "", move: str = "") -> str:
    """A placed overlay is a graphic, an animation, or both."""
    has_still = bool(str(still or "").strip())
    has_move = bool(str(move or "").strip())
    if has_still and has_move:
        return "graphic_and_animation"
    if has_move:
        return "animation"
    if has_still:
        return "graphic"
    return ""


def _continues_line(previous_text: str, text: str) -> bool:
    """The next line continues the people already named."""
    if previous_text.rstrip().endswith(","):
        return True
    low = (text or "").strip().lower()
    return low.startswith("and ") or low.startswith("make sure")


def _story_name(role: str, story: str, named: list) -> str:
    """A generic role becomes the story character who can take that place."""
    living = [person for person in named if _living(person)]
    if role not in _ROLE_NAMES:
        return role
    if role == "person walking in":
        walk_words = {"walk", "walks", "walking", "enter", "enters", "entering"}
        for sentence in re.split(r"[.]", story or ""):
            plain = sentence.replace("person walking in", " ")
            if not set(_tokens(plain)) & walk_words:
                continue
            for person in people_in_line(sentence):
                if _living(person):
                    return person
            if living:
                return living[0]
        return living[0] if living else "you"
    if role in {"everyone", "everyone in the room"}:
        if "family" in living:
            return "family"
        return living[0] if living else "you"
    if role in {"person seated", "you"}:
        for person in living:
            if person in {"parent", "parents", "mother", "father"}:
                return person
        if living:
            return living[-1] if role == "person seated" and len(living) > 1 else living[0]
        return "you"
    return role


def _scene_planned_chars(raw: str, planned_names: set, mapping: dict) -> list:
    """Preserve scene characters that match the story's planned cast; reject generic or abstract fillers."""
    if not planned_names:
        return []
    found = []
    for part in _parts(raw):
        low = part.lower()
        if low in _REJECT_SCENE_NAMES or low.isdigit() or len(low) < 2:
            continue
        mapped = map_cast_name(part, mapping)
        mapped_low = mapped.lower()
        if mapped_low in planned_names or any(mapped_low in p or p in mapped_low for p in planned_names):
            if mapped not in found:
                found.append(mapped)
    return found[:3]


def follow_story(story: str, scenes: list, name: str = "characters", planned_cast: list | None = None) -> list:
    """Each shown line uses its mapped story characters (preserving planned cast alignment)."""
    named = story_cast(story, scenes)
    mapping = cast_aliases(story, scenes)
    planned_names = set()
    planned_order = []
    for item in planned_cast or []:
        if not isinstance(item, dict):
            continue
        raw_name = " ".join(str(item.get("name") or "").split())
        if not raw_name or raw_name.lower() in _REJECT_SCENE_NAMES:
            continue
        mapped = map_cast_name(raw_name, mapping)
        if mapped and mapped.lower() not in planned_names:
            planned_names.add(mapped.lower())
            planned_order.append(mapped)
    for person in planned_order:
        if person not in named:
            named.append(person)
    previous = []
    previous_text = ""
    carry_text = ""
    cast = []
    inks = {}
    for scene in scenes or []:
        text = scene.get("text") or ""
        shown = bool(scene.get("show")) and str(scene.get("kind") or "") != "speaker"
        own = people_in_line(text)
        own_living = [person for person in own if _living(person)]
        own_roles = [person for person in own if person in _ROLE_NAMES]
        own_objects = [person for person in own if person not in _ROLE_NAMES and person not in own_living]
        continues = bool(previous) and (
            (carry_text.rstrip().endswith(",") and previous_text == carry_text)
            or (text or "").strip().lower().startswith(("and ", "make sure"))
        )
        if not shown:
            if not scene.get("show"):
                scene["rows"] = []
            kept = []
            for person in own_living or own:
                mapped = map_cast_name(_story_name(person, story, named), mapping)
                if mapped and mapped not in kept and mapped not in _ROLE_NAMES:
                    kept.append(mapped)
            if kept:
                previous = kept[:4]
                previous_text = text
                carry_text = text
            continue
        planned_here = _scene_planned_chars(str(scene.get(name) or ""), planned_names, mapping)
        if planned_here and not (own_living and not any(p.lower() in planned_names for p in planned_here)):
            chosen = list(planned_here)
            for person in own_living:
                mapped = map_cast_name(person, mapping)
                if mapped and mapped.lower() not in {c.lower() for c in chosen} and len(chosen) < 3:
                    chosen.append(mapped)
        else:
            if own_living and not continues:
                roles = own_living + own_roles + own_objects
            elif continues and previous:
                roles = list(previous)
                for person in own_living + own_roles + own_objects:
                    if person not in roles:
                        roles.append(person)
            elif own_living:
                roles = own_living + own_roles + own_objects
            elif own:
                roles = list(own)
                if previous and not own_living:
                    for person in previous:
                        if person not in roles:
                            roles.append(person)
            elif previous:
                roles = list(previous)
            else:
                roles = list((planned_order or named)[:2])
            chosen = []
            for role in roles:
                person = _story_name(role, story, named)
                if person in _ROLE_NAMES:
                    person = _story_name(person, story, named)
                person = map_cast_name(person, mapping)
                if person and person not in chosen and (person == "you" or person not in _ROLE_NAMES):
                    chosen.append(person)
            if len(chosen) > 1 and "you" in chosen:
                chosen = [person for person in chosen if person != "you"]
            if not chosen and (planned_order or named):
                chosen = list((planned_order or named)[:2])
                for person in own_objects:
                    if person not in chosen:
                        chosen.append(person)
        if chosen:
            scene[name] = " and ".join(chosen[:4])
            previous = chosen[:4]
            previous_text = text
            carry_text = text
        else:
            scene[name] = ""
            scene["rows"] = []
            scene["show"] = False
            if "kind" in scene:
                scene["kind"] = "speaker"
            if not continues:
                previous = []
                previous_text = text
                carry_text = ""
            continue
        rows = map_rows(scene_rows(scene.get(name) or "", scene.get("action") or "", scene.get("motion") or "", text), mapping)
        for row in rows:
            who = row.get("who") or ""
            if who and who not in inks:
                inks[who] = INKS[len(inks) % len(INKS)]
            if who in inks:
                row["ink"] = inks[who]
        scene["rows"] = rows
        for person in chosen:
            if person not in cast:
                cast.append(person)
    return cast[:6]


def mapped_from_line(subject: str, action: str, spoken: str, story: str) -> bool:
    """A scene is mapped when its people and action come from this line or this story."""
    from app.services.look_training import grounded

    reference = " ".join(part for part in (spoken, story) if part)
    if grounded({"subject": subject, "action": action}, reference):
        return True
    allowed = set(people_in_line(spoken)) | set(story_people(story))
    parts = _parts(subject)
    if not parts or not all(part in allowed for part in parts):
        return False
    if not action:
        return True
    return grounded({"subject": "room", "action": action}, spoken) or grounded({"subject": subject, "action": action}, reference)


def scene_rows(characters: str, action: str, motion: str, spoken: str) -> list:
    """Infer one row per person from the summary and the spoken line."""
    whos = _parts(characters)[:4]
    actions = _parts(action)
    clauses = [part for part in _parts(spoken) if _is_beat(part)]
    if not clauses:
        clauses = [part for part in actions if _is_beat(part)]
    if not clauses and not whos:
        return []
    if not whos:
        return []
    seated_who = _seated_who(whos, spoken)
    spoken_low = (spoken or "").lower()
    rows = []
    if not clauses:
        for idx, who in enumerate(whos[:4]):
            sit = who == seated_who and "get up" not in spoken_low
            act = actions[idx] if idx < len(actions) else (actions[0] if idx == 0 and actions else "")
            if sit:
                does = "Sit"
                move = "Sit"
            elif act:
                does = _clip(act, 140)
                move = _move_for(does)
            else:
                does = "Hold"
                move = "Hold"
            rows.append({
                "who": who,
                "does": does,
                "move": move,
                "when": _when(act, act, spoken) if act else _clip(spoken, 80),
                "ink": "",
            })
        _apply_motion(rows, motion)
        _paint(rows)
        return rows
    for clause in clauses:
        if len(rows) >= 4:
            break
        does = _match_action(clause, actions) if clause else (actions[len(rows)] if len(rows) < len(actions) else "")
        who = _pick_who(clause or does, whos, seated_who)
        move = _move_for(clause or does)
        rows.append({
            "who": who,
            "does": _clip(does or clause or "Hold", 140),
            "move": move,
            "when": _when(clause, does, spoken),
            "ink": "",
        })
    used = {row["who"] for row in rows}
    unused = [who for who in whos if who not in used]
    unused.sort(key=lambda who: 0 if not _place(who) else 2 if "room" in _tokens(who) else 1)
    for who in unused:
        if len(rows) >= 4:
            break
        sit = who == seated_who and "get up" not in spoken_low
        rows.append({
            "who": who,
            "does": "Sit" if sit else "Hold",
            "move": "Sit" if sit else "Hold",
            "when": rows[0]["when"] if rows else _clip(spoken, 80),
            "ink": "",
        })
        used.add(who)
    _apply_motion(rows, motion)
    _paint(rows)
    return rows


def clean_rows(raw) -> list:
    """Keep an editor's rows. Empty people are dropped. At most four remain."""
    rows = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        who = _clip(item.get("who"), 80)
        does = _clip(item.get("does"), 140)
        move = _clip(item.get("move"), 80)
        when = _clip(item.get("when"), 80)
        if not (who or does or move or when):
            continue
        rows.append({
            "who": who or "Person",
            "does": does or "Hold",
            "move": move or "Hold",
            "when": when,
            "ink": item.get("ink") if item.get("ink") in INKS else "",
        })
        if len(rows) == 4:
            break
    _paint(rows)
    return rows


def animation_brief(rows, card: dict | None = None) -> str:
    """The sentence sent for the animation. One clause per person, then the card."""
    parts = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        who = row.get("who") or "Person"
        ink = row.get("ink") or ""
        named = f"{who}, {ink}" if ink else who
        does = row.get("does") or "Hold"
        move = row.get("move") or "Hold"
        when = row.get("when") or ""
        parts.append(f"{named}: {does}. Move: {move}. When “{when}”.")
    text = " ".join(parts)
    if text and isinstance(card, dict) and card.get("enter"):
        scale = card.get("scale") or [1, 1.06]
        start = scale[0] if len(scale) > 0 else 1
        end = scale[1] if len(scale) > 1 else start
        text += f" Card: {card.get('enter')}, then {card.get('during')}, scale {start} to {end}."
    return text
