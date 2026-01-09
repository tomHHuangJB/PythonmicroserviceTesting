import json
from pathlib import Path

from jsonschema import validate


def validate_schema(payload: dict, schema_path: str) -> None:
    # Load a JSON schema file and validate an API response.
    schema = json.loads(Path(schema_path).read_text())
    validate(instance=payload, schema=schema)
