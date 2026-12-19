"""One row per person on a spoken line.

Characters, action, and motion stay the summary. Each row says who does what,
how that person moves, and which spoken words time it.
"""
from __future__ import annotations

import re

INKS = ("slate", "mustard", "burnt orange")

_MOVES = (
    ({"leave", "leaves", "leaving", "goodbye"}, "Drift out"),
    ({"walk", "walks", "walking", "enter", "enters", "entering", "come", "comes", "coming", "open", "opens", "opening", "run", "runs"}, "Rise, then a slow push"),
    ({"greet", "greets", "greeting", "sit", "sits", "sitting", "offer", "offers", "offering", "hold"}, "Hold"),
)
_BEATS = set().union(*(_words for _words, _move in _MOVES))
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


def _is_beat(text: str) -> bool:
    return bool(set(_tokens(text)) & _BEATS)


def _move_for(text: str) -> str:
    tokens = set(_tokens(text))
    for words, move in _MOVES:
        if tokens & words:
            return move
    return "Hold"


def _moving(who: str) -> bool:
    tokens = _tokens(who)
    return any(token.startswith("mov") or token in {"walk", "walking", "enter", "entering", "leave", "leaving"} for token in tokens)


def _seated(who: str) -> bool:
    return bool(set(_tokens(who)) & {"sit", "sits", "sitting", "seat", "seated", "room"})


def _pick_who(clause: str, whos: list) -> str:
    if not whos:
        return "Person"
    tokens = set(_tokens(clause))
    if tokens & {"leave", "leaves", "leaving", "walk", "walks", "walking", "enter", "enters", "entering", "come", "comes", "open", "opens", "run", "runs"}:
        for who in whos:
            if _moving(who):
                return who
        return whos[0]
    if tokens & {"greet", "greets", "greeting", "sit", "sits", "sitting", "offer", "offers", "seat", "seated"}:
        for who in whos:
            if _seated(who):
                return who
        return whos[1] if len(whos) > 1 else whos[0]
    return whos[0]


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


def _apply_motion(rows: list, motion: str) -> None:
    moves = _move_parts(motion)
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
    "guest", "student", "elder", "elders", "mentor", "mentors", "classmate", "teacher",
    "family", "cousin", "sister", "mother", "father", "toddler", "toddlers", "person",
    "boy", "woman", "man", "friend",
)
_ROLE_NAMES = {"person walking in", "everyone", "everyone in the room", "person seated", "you"}


def people_in_line(spoken: str) -> list:
    """The people this spoken line is about. A word from another line is left out."""
    text = " ".join(str(spoken or "").split())
    low = text.lower()
    tokens = set(_tokens(text))
    people = []

    def add(name: str) -> None:
        if name and name not in people and len(people) < 4:
            people.append(name)

    named_here = [word for word in _NAMED_PEOPLE if word in tokens]
    walking = "person walking in" in low or tokens & {"walk", "walks", "walking", "enter", "enters", "entering"} or "comes into" in low or "come into" in low
    if walking and not named_here:
        add("person walking in")
    if "elder" in tokens or "elders" in tokens:
        add("elder")
    if "everyone in the room" in low or "everyone" in tokens:
        add("everyone in the room" if "room" in tokens or "everyone in the room" in low else "everyone")
    if "person seated" in low or (("your seat" in low or "seated" in tokens) and "person walking in" not in people):
        add("person seated")
    for word in _NAMED_PEOPLE:
        if word in tokens:
            add(word)
    if "you" in tokens and not people:
        add("you")
    return people


def story_people(story: str) -> list:
    """The people named in the story, in the order the story names them."""
    return people_in_line(story)


def _story_name(role: str, story: str, named: list) -> str:
    """A story name replaces the person walking in only when the story says that person walks."""
    if role != "person walking in":
        return role
    tokens = set(_tokens(story))
    if not tokens & {"walk", "walks", "walking", "enter", "enters", "entering"}:
        return role
    for person in named:
        if person not in _ROLE_NAMES:
            return person
    return role


def follow_story(story: str, scenes: list, name: str = "characters") -> list:
    """Each pictured line keeps its own people and action. The same people continue on the next line."""
    named = story_people(story)
    previous = []
    previous_text = ""
    cast = []
    inks = {}
    for scene in scenes or []:
        pictured = bool(scene.get("show")) and str(scene.get("kind") or "picture") in {"", "picture"}
        if not pictured:
            if not scene.get("show"):
                scene["rows"] = []
            continue
        text = scene.get("text") or ""
        own = people_in_line(text)
        specific = [person for person in own if person not in _ROLE_NAMES]
        story_continues = bool(previous) and any(person not in _ROLE_NAMES for person in previous)
        if specific:
            roles = list(own)
        elif own and previous and previous_text.rstrip().endswith(","):
            roles = list(previous)
            for person in own:
                if person.startswith("everyone") and not any(item.startswith("everyone") for item in roles):
                    roles.append(person)
        elif own == ["person seated"] and story_continues:
            roles = list(previous)
        elif own == ["you"] and not _is_beat(text):
            roles = []
        elif own:
            roles = list(own)
        elif previous and previous_text.rstrip().endswith(","):
            roles = list(previous)
        else:
            roles = []
        chosen = []
        for role in roles:
            person = _story_name(role, story, named)
            if person and person not in chosen:
                chosen.append(person)
        if chosen:
            scene[name] = " and ".join(chosen)
            previous = chosen
            previous_text = text
        elif not previous_text.rstrip().endswith(","):
            previous = []
            previous_text = text
        rows = scene_rows(scene.get(name) or "", scene.get("action") or "", scene.get("motion") or "", text)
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
    return cast[:4]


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
        clauses = list(actions)
    if not clauses and not whos:
        return []
    if not clauses:
        clauses = [""] * len(whos)
    if not whos:
        whos = ["Person"]
    rows = []
    for clause in clauses:
        if len(rows) >= 4:
            break
        does = _match_action(clause, actions) if clause else (actions[len(rows)] if len(rows) < len(actions) else "")
        rows.append({
            "who": _pick_who(clause or does, whos),
            "does": _clip(does or clause or "Hold", 140),
            "move": _move_for(clause or does),
            "when": _when(clause, does, spoken),
            "ink": "",
        })
    used = {row["who"] for row in rows}
    for who in whos:
        if len(rows) >= 4 or who in used:
            continue
        rows.append({
            "who": who,
            "does": "Hold",
            "move": "Hold",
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
