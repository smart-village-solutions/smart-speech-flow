"""Check the gateway's v2 fixtures against Studio's published examples and schemas."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "studio_v2"
CONTRACTS = {
    "installation-content": ("installation.json",),
    "recording-directory": (),
    "runtime-configuration": ("runtime-smart-city-labor.json", "runtime-tenant-kassel.json"),
}


def main() -> int:
    """Compare publisher examples byte for byte and report fixture schema violations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studio_docs", type=Path)
    args = parser.parse_args()
    schemas = {
        contract: json.loads(
            (args.studio_docs / f"ssf-{contract}-v2.schema.json").read_text(encoding="utf-8")
        )
        for contract in CONTRACTS
    }
    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in schemas.values()
    )

    failures = []
    for contract, fixture_names in CONTRACTS.items():
        example = FIXTURES / f"studio-{contract}.example.json"
        current = args.studio_docs / f"ssf-{contract}-v2.example.json"
        if current.read_bytes() != example.read_bytes():
            failures.append(f"{example.name} differs from Studio's {current.name}")
        schema = schemas[contract]
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(
            schema, registry=registry, format_checker=Draft202012Validator.FORMAT_CHECKER
        )
        for fixture in (example, *(FIXTURES / name for name in fixture_names)):
            for error in validator.iter_errors(json.loads(fixture.read_text(encoding="utf-8"))):
                failures.append(f"{fixture.name} {error.json_path}: {error.validator}")

    for failure in failures:
        print(failure)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
