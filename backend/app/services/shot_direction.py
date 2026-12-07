"""One shot decision, shared by the story and the overlay.

The spoken line stays as said. A line with nothing to show stays on the speaker.
A line with a thing gets one subject. The next line keeps that card only when
it shows the same thing. A hook or a number may wind up for a few frames.
A path curves only when something in the line travels.
"""
from __future__ import annotations

import re

_WORD = re.compile(r"[a-z0-9']+")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
_STOP = {
    "this", "that", "with", "from", "your", "have", "been", "they", "them", "their",
    "into", "about", "when", "there", "what", "just", "only", "very", "really", "here",
    "some", "more", "than", "then", "will", "would", "could", "should", "while", "where",
    "which", "after", "before", "again", "please", "maybe", "still", "even", "does",
    "dont", "didn't", "you're", "youre", "we're", "were", "that's", "thats", "it's",
}
# Feelings and setups. These are not a list of things the painter may draw.
_NOT_A_PICTURE = {
    "welcome", "hello", "wonderful", "finally", "luck", "okay", "want", "rule", "rules",
    "number", "little", "controversial", "regardless", "promise", "favorite", "almost",
    "guarantee", "suggestion", "occasion", "everyone", "together", "perfect", "stories",
    "background", "chance", "visit", "share", "something", "waiting", "invitation",
    "coming", "established", "early", "sacred", "minutes", "things", "start", "special",
    "because", "home", "house", "please", "compliment", "take", "save", "percent",
}
_TRAVEL = {
    "walk", "walks", "walking", "open", "opens", "opening", "leave", "leaves", "enter",
    "enters", "send", "sends", "offer", "offers", "greet", "greets", "come", "comes",
    "move", "moves", "run", "runs", "goes", "going",
}


def _words(text: str) -> list:
    return [word.replace("'", "") for word in _WORD.findall((text or "").lower())]


def picture_words(text: str) -> list:
    found = []
    for word in _words(text):
        if len(word) < 4 or word in _STOP or word in _NOT_A_PICTURE or word in _TRAVEL:
            continue
        if word not in found:
            found.append(word)
    return found


def direct_line(row: dict, previous_subject: str = "") -> dict:
    """Decide the shot for one spoken line. The text is not rewritten."""
    text = str(row.get("text") or "")
    pictures = picture_words(text)
    number = _NUMBER.search(text)
    subject = pictures[0] if pictures else (number.group(0) if number else "")
    extra = pictures[1] if len(pictures) > 1 else ""
    draw = bool(subject)
    stem = subject[:5]
    previous = (previous_subject or "")[:5]
    cut = "match" if draw and stem and stem == previous else ("cut" if draw else "speaker")
    travel = any(word in _TRAVEL for word in _words(text))
    hook = row.get("intent") == "hook" or "specific_number" in (row.get("viral") or [])
    return {
        "draw": draw,
        "subject": subject,
        "extra": extra,
        "cut": cut,
        "anticipation": bool(draw and (hook or number)),
        "arc": bool(draw and travel),
    }


def direct_lines(rows: list) -> list:
    """Write the same shot decision onto each story line."""
    previous = ""
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        decision = direct_line(row, previous)
        row.update(decision)
        if decision["draw"] and decision["subject"]:
            previous = decision["subject"]
    return rows
