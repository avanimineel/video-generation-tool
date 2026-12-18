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


def story_people(story: str) -> list:
    """The people named in the story, in the order the story names them."""
    people = []
    for token in _tokens(story):
        if len(token) < 4 or token in _STORY_SKIP or token in people:
            continue
        people.append(token)
        if len(people) == 4:
            break
    return people


def follow_story(story: str, scenes: list, name: str = "characters") -> list:
    """Every pictured line uses the people in this story. The speaker stays empty."""
    people = story_people(story)
    if not people:
        for scene in scenes or []:
            if scene.get("show") and str(scene.get("kind") or "picture") in {"", "picture"}:
                people = _parts(scene.get(name) or "")[:4]
                break
    ink_of = {who: INKS[index % len(INKS)] for index, who in enumerate(people)}
    for scene in scenes or []:
        pictured = bool(scene.get("show")) and str(scene.get("kind") or "picture") in {"", "picture"}
        if not pictured:
            if not scene.get("show"):
                scene["rows"] = []
            continue
        if people:
            scene[name] = " and ".join(people)
        rows = scene_rows(scene.get(name) or "", scene.get("action") or "", scene.get("motion") or "", scene.get("text") or "")
        for row in rows:
            who = next((person for person in people if person.lower() == str(row.get("who") or "").lower()), "")
            if who:
                row["who"] = who
                row["ink"] = ink_of[who]
        scene["rows"] = rows
    return people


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
