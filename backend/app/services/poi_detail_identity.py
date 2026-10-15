"""Conservative identity matching for read-only provider detail enrichment."""


def select_poi_detail_candidate(
    candidates: list[dict], *, name: str, canonical_place_id: str | None,
) -> dict | None:
    """Never let proximity or a substring substitute for place identity."""
    if canonical_place_id is not None:
        matches = [
            candidate for candidate in candidates
            if candidate.get("provider_place_id") == canonical_place_id
        ]
    else:
        matches = [
            candidate for candidate in candidates
            if isinstance(candidate.get("name"), str)
            and candidate["name"].strip() == name.strip()
        ]
    return matches[0] if len(matches) == 1 else None
