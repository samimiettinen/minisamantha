"""Review Finnish spellings separately. Do not retain, learn or log any audio or names."""
import difflib
import json
import re
import unicodedata
from collections import Counter


def norm(text):
    return unicodedata.normalize("NFC", text).casefold()


def validate(data):
    def name(text):
        return (text == unicodedata.normalize("NFC", text.strip())
                and re.fullmatch(r"[\wÄÖÅäöå][\w .’'–-]{0,62}", text)
                and "_" not in text and any(c.isalpha() for c in text))

    terms, rules = data["terms"], data["rules"]
    if (type(data["revision"]) is not int or data["revision"] < 1
            or not isinstance(terms, list) or not isinstance(rules, list)
            or len(terms) > 180 or len(json.dumps(data, ensure_ascii=False)) > 11000
            or not all(name(t) for t in terms) or len(set(map(norm, terms))) != len(terms)):
        raise ValueError("Invalid glossary")
    keys = set(map(norm, terms))
    for rule in rules:
        a, b = rule["from"], rule["to"]
        if (not name(a) or not name(b) or norm(a) in keys
                or rule["status"] not in ("approved", "review")):
            raise ValueError("Invalid or conflicting correction")
        keys.add(norm(a))
    if any(norm(r["to"]) in keys - set(map(norm, terms)) for r in rules):
        raise ValueError("Chained correction")
    return data


def review(raw, data):
    validate(data)
    lookup = {norm(r["from"]): r for r in data["rules"]}
    choices = sorted((r["from"] for r in data["rules"]), key=len, reverse=True)
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, choices)) + r")(?!\w)", re.I) if choices else None
    known = {norm(t): t for t in data["terms"]}
    for term in data["terms"]:
        for part in term.split():
            if len(part) >= 4 and part[0].isupper():
                known.setdefault(norm(part), part)
    hits, editorial, proposals = [], [], Counter()
    for seg in raw["segments"]:
        text = unicodedata.normalize("NFC", seg["text"])

        def apply(match):
            rule = lookup.get(norm(match[0]))
            if rule is None:
                return match[0]
            status = rule["status"]
            if re.match(r"[.][A-Za-zÄÖÅäöå]", text[match.end():]):
                status = "review"
            hits.append(dict(start=seg["start"], end=seg["end"], heard=match[0],
                             suggestion=rule["to"], status=status))
            return rule["to"] if status == "approved" else match[0]

        revised = pattern.sub(apply, text) if pattern else text
        editorial.append(dict(start=seg["start"], end=seg["end"], text=revised))
        for token in re.findall(r"(?<!\w)[^\W\d_]{4,36}(?!\w)", text):
            key = norm(token)
            if not token[0].isupper() or key in known or key in lookup:
                continue
            near = difflib.get_close_matches(key, known, n=1, cutoff=.80)
            if near:
                proposals[token, known[near[0]]] += 1
    return dict(revision=data["revision"], segments=editorial, changes=hits,
                candidates=[dict(heard=a, suggestion=b, count=n)
                            for (a, b), n in proposals.most_common(12)])
