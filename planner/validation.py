
import json

from .errors import ValidationError


def parse_request(request):
    """Convert a JSON string into a Python dictionary."""

    try:
        data = json.loads(request)
    except (json.JSONDecodeError, TypeError):
        raise ValidationError("Invalid JSON request")

    if not isinstance(data, dict):
        raise ValidationError("Request must be a JSON object")

    return data


def require_string(data, field, max_length, required=True):
    """Validate a string field."""

    value = data.get(field)

    if value is None:
        if required:
            raise ValidationError(f"'{field}' is required")
        return None

    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a string")

    value = value.strip()

    if required and not value:
        raise ValidationError(f"'{field}' cannot be empty")

    if len(value) > max_length:
        raise ValidationError(
            f"'{field}' cannot exceed {max_length} characters"
        )

    return value


def require_id(data):
    """Validate and return a record ID."""

    return require_string(data, "id", 64)
