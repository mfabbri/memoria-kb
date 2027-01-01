"""Bounded view of a `research run` result, for hosts with a small context.

The view is derived and read-only: checkpoints keep the complete results and the
context digest is unchanged. Every cut is declared, never silent.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

# (text window, links per page, hits per search, past actions); None means all.
_LEVELS = [(window, 20, None, None) for window in (4000, 3000, 2000, 1500, 1000, 700, 500)] + [
    (500, 10, None, None), (500, 5, None, None), (500, 5, 5, None), (500, 5, 3, 20),
    (500, 5, 1, 5), (300, 5, 1, 0),
]
_PAGE_KEYS = ("position", "page_id", "kind", "transcription_method", "confidence", "ocr_quality_status",
              "review_status")
# What a cut result still has to show: identifiers usable by `stop`, states and errors.
_REFERENCE_KEYS = {"action_id", "source_document_id", "document_id", "candidate_id", "record_id", "source_record_id", "identifier",
                   "resource_id", "resource_ref", "evidence_ref", "url", "error_type", "error_code", "blockers"}


def encode(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _window(text: str, start: int, size: int, base: int = 0) -> dict[str, Any]:
    """Cut one window of a stored text; offsets refer to the source text starting at `base`."""
    start = max(0, min(start, len(text)))
    end = min(len(text), start + size)
    return {"text": text[start:end], "char_offset": base + start,
            "next_char_offset": base + end if end < len(text) else None}


def _bounded(value: object, size: int) -> object:
    """Pass a value of unknown shape whole, or keep its references and say how much was left out."""
    length = len(encode(value))
    if length <= size * 2:
        return value
    refs: list[dict] = []

    def visit(item: object) -> None:
        if isinstance(item, dict):
            for key, child in item.items():
                if (key in _REFERENCE_KEYS or key.endswith("status")) and child not in (None, "", []) \
                        and not isinstance(child, dict) and {key: child} not in refs:
                    refs.append({key: child})
                visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)

    visit(value)
    kept = []
    for ref in refs:
        if len(encode([*kept, ref])) > size:
            break
        kept.append(ref)
    return {"omitted": True, "chars": length, "references": kept, "omitted_references": len(refs) - len(kept)}


def _file_name(path: object) -> str | None:
    """The scan's file name: it carries the page number the archival reference points to."""
    return str(path).replace("\\", "/").rsplit("/", 1)[-1] if path else None


def _where(hit: dict) -> dict[str, Any]:
    return {key: hit.get(key) for key in ("document_id", "page_id", "page_file")}


def _sources(pairs: list) -> list[dict]:
    """Say once per document where its text comes from: its ID alone does not name the source."""
    found: list[dict] = []
    for document_id, reference in pairs:
        item = {"document_id": document_id, "archival_reference": reference}
        if reference and item not in found:
            found.append(item)
    return found


def _registered(memory: object, size: int) -> object:
    """Evidence already on record for a hit: what it is and whether it was reviewed."""
    if not isinstance(memory, dict):
        return None
    view = {key: memory[key] for key in ("status", "registered", "record_count") if key in memory}
    if memory.get("records"):
        view["records"] = _bounded(memory["records"], size)
    return view


def _hit(hit: dict, size: int) -> dict[str, Any]:
    meta = hit.get("metadata") if isinstance(hit.get("metadata"), dict) else {}
    text = str(hit.get("text") or "")
    folded = text.casefold()
    found = [folded.find(str(term).casefold()) for term in hit.get("matched_terms") or []]
    first = min((position for position in found if position >= 0), default=0)
    return {"document_id": hit.get("document_id"), "page_id": hit.get("page_id"), "query": hit.get("query"),
            "page_file": _file_name(meta.get("raw_file")),
            **_window(text, first - size // 4, size), "text_chars": len(text),
            "source_id": meta.get("source_id"), "transcription_method": meta.get("transcription_method"),
            "confidence": meta.get("confidence"), "ocr_mean_confidence": meta.get("ocr_mean_confidence"),
            "ocr_quality_status": meta.get("ocr_quality_status"),
            "provenance_status": meta.get("provenance_status"), "review_status": meta.get("review_status"),
            "evidence_memory": _registered(hit.get("evidence_memory"), size)}


def _corpus_search(result: dict, size: int, max_hits: int | None) -> dict[str, Any]:
    hits, seen = [], {}
    for hit in result.get("hits") or []:
        shown = _hit(hit, size)
        # Merge only hits that differ by identity: a different method or review state stays visible.
        same = encode([hit.get("text"), *(shown[key] for key in (
            "transcription_method", "confidence", "ocr_mean_confidence", "ocr_quality_status", "review_status",
            "evidence_memory"))])
        if same in seen:
            seen[same].setdefault("same_text_in", []).append(_where(shown))
            continue
        seen[same] = shown
        hits.append(shown)
    kept = hits[:max_hits]
    view = {key: result[key] for key in ("status", "goal", "queries", "hit_count", "claim_eligible")
            if key in result}
    view["hits"] = kept
    sources = _sources([(hit.get("document_id"), (hit.get("metadata") or {}).get("archival_reference"))
                        for hit in result.get("hits") or []])
    if sources:
        view["sources"] = sources
    if len(kept) < len(hits):
        view["omitted_hits"] = [_where(where)
                                for item in hits[len(kept):]
                                for where in (item, *item.get("same_text_in", []))]
    return view


def _corpus_read(result: dict, size: int) -> dict[str, Any]:
    pages = []
    for page in result.get("pages") or []:
        text = str(page.get("text") or "")
        base, following = page.get("char_offset"), page.get("next_char_offset")
        if base is None and following is not None:
            base = following - len(text)
        if base is None:
            # A record written without its start: give no offsets; reading it again costs nothing.
            window = {"text": text[:size], "char_offset": None, "next_char_offset": None}
            if len(text) > size:
                window["cut_read_again_from_page"] = True
        else:
            window = _window(text, 0, size, base)
        if base is not None and window["next_char_offset"] is None:
            window["next_char_offset"] = page.get("next_char_offset")
        pages.append({**{key: page.get(key) for key in _PAGE_KEYS},
                      "page_file": _file_name(page.get("raw_file")), **window})
    view = {key: result[key] for key in ("status", "document_id", "document_page_count",
                                         "matching_page_count", "next_offset", "claim_eligible")
            if key in result}
    sources = _sources([(result.get("document_id"), page.get("archival_reference"))
                        for page in result.get("pages") or []])
    if sources:
        view["sources"] = sources
    return {**view, "pages": pages}


def _consultation(result: dict, size: int, max_links: int) -> dict[str, Any]:
    view = {key: value for key, value in result.items() if key not in {
        "text", "text_truncated", "links", "pdf", "receipt_directory", "char_offset", "link_offset"}}
    if "text" in result:
        text = str(result["text"])
        view.update(_window(text, result.get("char_offset") or 0, size), text_chars=len(text),
                    source_text_truncated=bool(result.get("text_truncated")))
    links, start = result.get("links") or [], result.get("link_offset") or 0
    if links:
        end = start + max_links
        view["links"] = links[start:end]
        view["next_link_offset"] = end if end < len(links) else None
        view["link_count"] = len(links)
    pdf = result.get("pdf")
    if isinstance(pdf, dict):
        # start and end are positions in the recorded text, comparable with char_offset.
        view["pdf_pages"] = [{key: item.get(key) for key in ("page", "start", "end", "page_offset", "truncated")}
                             for item in pdf.get("selected_pages") or []]
    return view


def _outcome(outcome: dict, level: tuple) -> dict[str, Any]:
    size, max_links, max_hits, _ = level
    view = {key: value for key, value in outcome.items()
            if key not in {"result", "items", "proposal_digest", "reservation_id"}}
    result, runner = outcome.get("result"), outcome.get("runner")
    if isinstance(result, dict) and runner == "local-corpus-research" and "hits" in result:
        view["result"] = _corpus_search(result, size, max_hits)
    elif isinstance(result, dict) and runner == "local-corpus-read" and "pages" in result:
        view["result"] = _corpus_read(result, size)
    elif isinstance(result, dict) and runner == "rcp-source-search":
        candidates = result.get("candidates") or []
        view["result"] = {key: value for key, value in result.items() if key not in {"receipt_directory", "url"}}
        if len(candidates) > max_links:
            view["result"].update(candidates=candidates[:max_links], omitted_candidates=len(candidates) - max_links)
    elif isinstance(result, dict) and runner == "rcp-public-consult":
        view["result"] = _consultation(result, size, max_links)
    elif result is not None:
        view["result"] = _bounded(result, size)
    if outcome.get("items") is not None:
        view["items"] = _bounded(outcome["items"], size)
    return view


def _newest(actions: list, maximum: int | None) -> tuple[list, int]:
    kept = actions
    if maximum is not None:
        # Actions come grouped by track priority, oldest first: take the newest of each track in turn.
        queues: dict[object, list] = {}
        for item in actions:
            queues.setdefault(item.get("track_id"), []).append(item)
        chosen: set[int] = set()
        while len(chosen) < min(maximum, len(actions)):
            for queue in queues.values():
                if queue and len(chosen) < maximum:
                    chosen.add(id(queue.pop()))
        kept = [item for item in actions if id(item) in chosen]
    return kept, len(actions) - len(kept)


def _actions(actions: list, maximum: int | None) -> tuple[list, int]:
    kept, omitted = _newest(actions, maximum)
    return ([{key: item[key] for key in ("action_id", "track_id", "runner", "status", "reason") if key in item}
             for item in kept], omitted)


_DETAIL_HELP = ("repeat without a response adding --recorded-profile ID to read the claims of one profile per "
                "call, and --recorded-field NAME (repeatable) for only those fields; attribution of a claim to a profile is "
               "not verified; context is the note or surrounding text "
               "recorded with the claim, not a verified quote")


def _index(recorded: dict, room: int | None = None, keep: tuple = ()) -> dict[str, Any]:
    """One line per profile, never the values. Too many profiles: shorter lines, then a declared cut."""
    rows = []
    for profile in recorded["profiles"]:
        claims = [claim for field in profile["fields"] for claim in field["claims"]]
        reviews: dict[str, int] = {}
        for claim in claims:
            for state in claim.get("review_decisions") or [claim.get("review_decision") or claim["review_status"]]:
                reviews[state] = reviews.get(state, 0) + 1
        entity = profile.get("provisional_entity")
        rows.append({"profile_id": profile["profile_id"], "claim_count": len(claims),
                     **({"provisional_entity": entity} if entity else {}),
                     "fields": [field["field"] for field in profile["fields"]],
                     "differing_fields": [f["field"] for f in profile["fields"] if f["differing_values"]],
                     "reviews": reviews})
    view = {**{key: value for key, value in recorded.items() if key != "profiles"},
            "index": rows, "detail": _DETAIL_HELP}
    if room is None or len(encode(view)) <= room:
        return view
    view["index"] = short = [{key: row[key] for key in ("profile_id", "claim_count")} for row in rows]
    view["index_reduced"] = True
    size, cut = len(encode(view)) + 40, set()
    for position in reversed(range(len(short))):
        if size <= room:
            break
        if short[position]["profile_id"] not in keep:
            size -= len(encode(short[position])) + 1
            cut.add(position)
    if cut:
        view["index"] = [row for position, row in enumerate(short) if position not in cut]
        view["omitted_index_count"] = len(cut)
    return view


def _requested(recorded: dict, profile_ids: tuple, names: tuple = (), texts: bool = True) -> list[dict]:
    """A fresh copy of the requested profiles and fields, safe to cut."""
    profiles = []
    for profile in recorded["profiles"]:
        if profile["profile_id"] not in profile_ids:
            continue
        fields = [{**field, "claims": [
            {key: value for key, value in claim.items() if texts or key not in ("quote", "context")}
            for claim in field["claims"]]}
            for field in profile["fields"] if not names or field["field"] in names]
        other = len(profile["fields"]) - len(fields)
        profiles.append({**profile, "fields": fields, **({"unrequested_field_count": other} if other else {})})
    return profiles


def _wanted(recorded: dict, profile_ids: tuple, names: tuple) -> int:
    """Size of the requested detail with every field and no quote or context, markers included."""
    detail = _requested(recorded, profile_ids, names, texts=False)
    claims = sum(len(field["claims"]) for profile in detail for field in profile["fields"])
    markers = len(',"quote_omitted":true,"context_omitted":true')
    return len(',"profiles":') + len(encode(detail)) + claims * markers


def _recorded(recorded: dict, profile_ids: tuple, names: tuple, room: int) -> dict[str, Any]:
    """Index first. Requested detail loses quotes, then contexts, then fields, all declared.

    Within quotes and contexts, fields whose values differ are cut last.
    """
    if not profile_ids:
        return _index(recorded, room)
    profiles = _requested(recorded, profile_ids, names)
    # The index stays whole only if every requested value fits beside it; otherwise it is shortened,
    # so that a larger budget never gives the requested profile less room than a smaller one.
    whole, wanted = len(encode(_index(recorded))), _wanted(recorded, profile_ids, names)
    limit = room if whole + wanted <= room else min(whole - 1, max(room - wanted, room // 2))
    view = {**_index(recorded, limit, profile_ids), "profiles": profiles}
    size = len(encode(view))
    claims = [(field["differing_values"], claim) for profile in profiles for field in profile["fields"]
              for claim in field["claims"]]
    order = [claim for _, claim in sorted(reversed(claims), key=lambda pair: pair[0])]
    for key in ("quote", "context"):
        for claim in order:
            if size <= room:
                return view
            before = len(encode(claim))
            if claim.pop(key, None) is not None:
                claim[key + "_omitted"] = True
                size += len(encode(claim)) - before
    # Fields whose values agree go first: differing versions are what the host has to compare.
    for profile in profiles:
        fields = profile["fields"]
        order = sorted(range(len(fields)), key=lambda n: (fields[n]["differing_values"], -n))
        gone: set[int] = set()
        for position in order:
            if size <= room:
                break
            gone.add(position)
            name = fields[position]["field"]
            size -= len(encode(fields[position])) - len(encode(name)) - (20 if len(gone) == 1 else 0)
            if size <= room or len(gone) == len(fields):
                profile["fields"] = [item for n, item in enumerate(fields) if n not in gone]
                profile["omitted_fields"] = [item["field"] for n, item in enumerate(fields) if n in gone]
                size = len(encode(view))
                profile["fields"] = fields
                del profile["omitted_fields"]
        if gone:
            profile["fields"] = [item for n, item in enumerate(fields) if n not in gone]
            profile["omitted_fields"] = [item["field"] for n, item in enumerate(fields) if n in gone]
    return view


def _earlier(entries: list, level: tuple) -> tuple[list, int]:
    """Newest earlier outcomes of each track, record references before links, every cut counted."""
    _, max_refs, _, maximum = level
    kept, omitted = _newest(entries, maximum)
    shown = []
    for entry in kept:
        refs = sorted(entry["refs"], key=lambda ref: ref.startswith("url:"))
        shown.append({**entry, "refs": refs[:max_refs],
                      **({"omitted_refs": len(refs) - max_refs} if len(refs) > max_refs else {})})
    return shown, omitted


def _context(context: dict, level: tuple) -> dict[str, Any]:
    view = dict(context)
    previous = view.get("previous_increment")
    if isinstance(previous, dict) and isinstance(previous.get("outcomes"), list):
        view["previous_increment"] = {**previous,
                                      "outcomes": [_outcome(item, level) for item in previous["outcomes"]]}
    if isinstance(view.get("earlier_outcomes"), list):
        view["earlier_outcomes"], omitted = _earlier(view["earlier_outcomes"], level)
        if omitted:
            view["omitted_earlier_outcomes"] = omitted
    if isinstance(view.get("actions"), list):
        view["actions"], omitted = _actions(view["actions"], level[3])
        if omitted:
            view["omitted_actions"] = omitted
    if isinstance(view.get("continuation_context"), dict):
        view["continuation_context"] = _context(view["continuation_context"], level)
    if isinstance(view.get("tracks"), list):
        view["tracks"] = [{key: value for key, value in item.items() if key != "kind"}
                          for item in view["tracks"]]
    prior = view.get("prior_knowledge")
    if isinstance(prior, dict) and isinstance(prior.get("linked_records"), list):
        records = prior["linked_records"]
        if len(encode(records)) > level[0]:
            view["prior_knowledge"] = {**prior, "linked_records": [], "omitted_linked_records": len(records)}
    payloads = view.get("action_payloads")
    if isinstance(payloads, dict) and "rcp-public-consult" in payloads:
        consult = payloads["rcp-public-consult"]
        view["action_payloads"] = {**payloads, "rcp-public-consult": {**consult, "payload": {
            **consult["payload"], "char_offset": "optional; next_char_offset of a recorded page, no cost",
            "link_offset": "optional; next_link_offset of a recorded page, no cost"}}}
    return view


def _view(result: dict, level: tuple) -> dict[str, Any]:
    view = dict(result)
    request = view.get("evaluation_request")
    if isinstance(request, dict) and isinstance(request.get("context"), dict):
        view["evaluation_request"] = {**request, "context": _context(request["context"], level)}
    if isinstance(view.get("outcomes"), list):
        view["outcomes"] = [_outcome(item, level) for item in view["outcomes"]]
        view.pop("proposal_validation", None)
    last = view.get("last_increment")
    if isinstance(last, dict):
        summary = {key: value for key, value in last.items()
                   if key not in {"outcomes", "proposal_validation", "tracks"}}
        if isinstance(last.get("tracks"), list):
            summary["tracks"] = [{"track_id": item.get("track_id"), "status": item.get("status")}
                                 for item in last["tracks"]]
        # A replayed cycle writes no checkpoint: its outcomes exist only here.
        if last.get("status") == "REPLAYED":
            summary["outcomes"] = [_outcome(item, level) for item in last.get("outcomes") or []]
        view["last_increment"] = summary
    return view


def _omitted_fields(view: dict) -> list[dict]:
    """Requested profiles that lost whole fields."""
    context = (view.get("evaluation_request") or {}).get("context") or {}
    recorded = context.get("recorded_evidence") or {}
    return [profile for profile in recorded.get("profiles", []) if profile.get("omitted_fields")]


def compact_view(result: dict, max_chars: int, profile_ids: tuple = (), names: tuple = ()) -> dict[str, Any]:
    """The view within `max_chars`; if fields are missing, also say which budget keeps them all."""
    view = _compact(result, max_chars, profile_ids, names)
    if not _omitted_fields(view):
        return view
    # Room for the number itself, then search a budget that is checked to omit nothing.
    shorter = _compact(result, max_chars - 40, profile_ids, names)
    # Near the minimum budget there is no room for the number: keep the valid view without it.
    if shorter.get("status") == "BLOCKED" or not _omitted_fields(shorter):
        return view
    view = shorter
    low, high = max_chars, max_chars * 2
    while high < 10_000_000 and _omitted_fields(_compact(result, high, profile_ids, names)):
        low, high = high, high * 2
    while high - low > 100:
        middle = (low + high) // 2
        if _omitted_fields(_compact(result, middle, profile_ids, names)):
            low = middle
        else:
            high = middle
    for profile in _omitted_fields(view):
        profile["required_chars"] = high
    if "view_sha256" in view:
        del view["view_sha256"]
        view["view_sha256"] = hashlib.sha256(encode(view).encode("utf-8")).hexdigest()
    return view


def _compact(result: dict, max_chars: int, profile_ids: tuple, names: tuple = ()) -> dict[str, Any]:
    """Return the largest view whose compact JSON fits in `max_chars`, or a BLOCKED notice."""
    request = result.get("evaluation_request")
    context = request.get("context") if isinstance(request, dict) else None
    recorded = context.get("recorded_evidence") if isinstance(context, dict) else None
    # The index, and the values the host asked for, come before long page windows.
    reserve = 0
    if isinstance(recorded, dict):
        base = len(encode(_index(recorded)))
        reserve = base + (_wanted(recorded, profile_ids, names) if profile_ids else 0)
        # Claims never ask for more than is left while every past action is still listed.
        floor = _view(result, [level for level in _LEVELS if level[3] is None][-1])
        floor["evaluation_request"]["context"]["recorded_evidence"] = None
        reserve = min(reserve, max(max_chars - len(encode(floor)) - 90, 0))
    for index, level in enumerate(_LEVELS):
        view = _view(result, level)
        if isinstance(recorded, dict):
            shown = view["evaluation_request"]["context"]
            shown["recorded_evidence"] = None
            # 90: the view digest added below, plus the `null` being replaced.
            room = max_chars - len(encode(view)) - 90
            if room < reserve and index < len(_LEVELS) - 1:
                size = max_chars + 1
                continue
            shown["recorded_evidence"] = _recorded(recorded, profile_ids, names, max(room, 0))
        view["view_sha256"] = hashlib.sha256(encode(view).encode("utf-8")).hexdigest()
        size = len(encode(view))
        if size <= max_chars:
            return view
    blocked = {"status": "BLOCKED", "blockers": ["request_budget_too_small"], "required_chars": size,
               "dispatch_allowed": False,
               "next_step": "any cycle already run is saved; repeat without a response and a larger budget"}
    blocked.update({key: result[key] for key in ("campaign_id", "context_sha256") if key in result})
    return blocked
