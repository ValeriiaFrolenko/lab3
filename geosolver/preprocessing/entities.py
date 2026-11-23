from geosolver.preprocessing.rules import Rules


def fix_homoglyphs(text: str, rules: Rules) -> str:
    """Replace Cyrillic look-alike capitals with Latin ones inside point and segment names.
    Multi-letter capitals are always converted; a single letter only after a context word."""
    mapping = rules.homoglyphs
    text = rules.homoglyph_multi.sub(lambda match: "".join(mapping.get(c, c) for c in match.group()), text)
    return rules.homoglyph_single.sub(lambda match: match.group("context") + mapping[match.group("letter")], text)


def extract_entities(text: str, rules: Rules) -> tuple:
    """Replace every point, segment and angle name with a placeholder. The same name gets the same placeholder."""
    placeholders = {}

    def replace(match):
        name = match.group()
        if name not in placeholders:
            placeholders[name] = rules.placeholder_format.format(index=len(placeholders) + 1)
        return placeholders[name]

    text = rules.entity_pattern.sub(replace, text)
    return text, {placeholder: name for name, placeholder in placeholders.items()}