"""Render candidate comparisons from a claim review receipt."""

import json
import re
from typing import Any


def markdown_code(value: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", value)), default=0)
    fence = "`" * max(1, longest + 1)
    padding = " " if value.startswith(("`", " ")) or value.endswith(("`", " ")) else ""
    return f"{fence}{padding}{value}{padding}{fence}"


def render_candidate_reconciliation(comparison: dict[str, Any]) -> list[str]:
    preview = comparison["preview"]
    lines = [
        f"  - Candidate comparison for {markdown_code(comparison['profile_id'])} / "
        f"{markdown_code(comparison['field'])}: {markdown_code(comparison['status'])}",
        f"    - Source independence: {markdown_code(comparison['source_independence'])}"
        f" | Identity review: {markdown_code(comparison['identity_review_status'])}",
        f"    - Reconciliation preview: {markdown_code(preview['path'])}"
        f" | SHA-256 {markdown_code(preview['sha256'])}",
    ]
    for observation in comparison["observations"]:
        item = observation["item"]
        lines += [
            f"    - Claim {markdown_code(item['claim_id'])} | Value {markdown_code(item['candidate']['value'])}"
            f" | Source {markdown_code(item['source_id'])}"
            f" | SourceDocument {markdown_code(item['source_document_id'])}",
            f"      - Method: {markdown_code(item['extraction_method'])}"
            f" | Confidence: {markdown_code(str(item['confidence']))}"
            f" | Review status: {markdown_code(item['review_status'])}",
        ]
        evidence = item["evidence_span"] or item["context"]
        if evidence:
            lines.append(f"      - Evidence: {markdown_code(' '.join(evidence.splitlines()))}")
        if "bibliographic_citation" in item:
            for passage in item["bibliographic_citation"]["passages"]:
                locator = json.dumps(passage["locator"], ensure_ascii=False, sort_keys=True)
                lines.append(f"      - Bibliographic locator: {markdown_code(locator)}")
    return lines
