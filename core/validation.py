"""Input validation for job submissions (shared by the web form and the JSON API)."""
import re

# field -> (required, max length)
FIELDS = {
    "title": (True, 200),
    "company": (False, 200),
    "company_profile": (False, 10000),
    "description": (True, 20000),
    "requirements": (False, 10000),
    "benefits": (False, 10000),
}
MIN_DESCRIPTION_CHARS = 20
MIN_DESCRIPTION_WORDS = 3
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def validate_job(payload):
    """Validate and clean a submission.

    Returns (clean_dict, errors_dict). `errors` maps field -> message and is empty when valid.
    """
    if not isinstance(payload, dict):
        return {}, {"_": "Request body must be a JSON object."}

    clean, errors = {}, {}
    for field, (required, max_len) in FIELDS.items():
        value = payload.get(field)
        if value is None:
            value = ""
        if not isinstance(value, str):
            errors[field] = f"'{field}' must be text."
            continue
        value = _CONTROL.sub("", value).strip()
        if required and not value:
            errors[field] = f"'{field}' is required."
        elif len(value) > max_len:
            errors[field] = f"'{field}' is too long (max {max_len} characters)."
        clean[field] = value

    desc = clean.get("description", "")
    if desc and "description" not in errors:
        words = re.findall(r"[A-Za-z]{2,}", desc)
        if len(desc) < MIN_DESCRIPTION_CHARS or len(words) < MIN_DESCRIPTION_WORDS:
            errors["description"] = (f"'description' must be meaningful text (at least "
                                     f"{MIN_DESCRIPTION_CHARS} characters and {MIN_DESCRIPTION_WORDS} words).")
    return clean, errors
