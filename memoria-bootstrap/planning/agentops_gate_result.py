"""Validate the result contract returned by the trusted base checker."""


def classify_result(payload, exit_code, base_sha):
    """Return PASS or REVIEW_REQUIRED; reject every malformed or inconsistent result."""
    if not isinstance(payload, dict):
        raise ValueError("checker result must be a JSON object")
    if type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
        raise ValueError("unsupported checker result schema")
    if "error" in payload:
        raise ValueError("trusted checker reported a technical error")
    if payload.get("local") != "base_compared" or payload.get("base") != base_sha:
        raise ValueError("checker result does not match the requested base comparison")
    paths = payload.get("review_required")
    if not isinstance(paths, list) or any(not isinstance(path, str) or not path for path in paths):
        raise ValueError("review_required must be a list of non-empty paths")
    if len(paths) != len(set(paths)):
        raise ValueError("review_required contains duplicate paths")
    expected_exit = 2 if paths else 0
    if type(exit_code) is not int or exit_code != expected_exit:
        raise ValueError("checker exit code is inconsistent with review_required")
    return "REVIEW_REQUIRED" if paths else "PASS"