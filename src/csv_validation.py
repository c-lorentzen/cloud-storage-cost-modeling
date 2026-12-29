""" Shared validation for the pricing and business scenario CSV files. """

import csv
from decimal import Decimal, InvalidOperation
from models import validate_number


def parse_number(text, field, decimal_format, positive):
    """ Convert one field without losing precision in its MySQL column. """

    if decimal_format is None:
        value = int(text)
        validate_number(value, field, positive=positive)
        if value > 4294967295:
            raise ValueError("Exceeds INT UNSIGNED.")
    else:
        value = Decimal(text)
        validate_number(value, field, positive=positive)
        precision, scale = decimal_format
        increment = Decimal(1).scaleb(-scale)
        if value >= 10 ** (precision - scale) or value != value.quantize(increment):
            raise ValueError(f"Expected DECIMAL({precision},{scale}).")

    return value


def read_records(path, fields, expected_names, decimal_fields, positive_fields=()):
    """ Parse the required named records and reject values MySQL would round. """

    records = []
    name_field = fields[0]
    seen = set()

    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)

        try:
            # Require the complete header and one row per expected name
            if reader.fieldnames != fields:
                raise ValueError(f"{path.name} expected columns {', '.join(fields)}")

            for row in reader:
                location = f"{path.name} line {reader.line_num}"
                if None in row or None in row.values():
                    raise ValueError(f"{location} expected {len(fields)} columns.")

                name = row[name_field]
                if name not in expected_names:
                    raise ValueError(f"{location} unexpected {name_field} {name!r}.")
                if name in seen:
                    raise ValueError(f"{location} duplicate {name_field} {name!r}.")
                seen.add(name)

                # Convert numeric fields and preserve the input table precision
                for field in fields[1:]:
                    try:
                        row[field] = parse_number(
                            row[field], field, decimal_fields.get(field),
                            field in positive_fields
                        )
                    except (ValueError, InvalidOperation) as error:
                        raise ValueError(f"{location} invalid {field} ({error})") from error

                records.append(row)

        except csv.Error as error:
            raise ValueError(f"{path.name} line {reader.line_num} {error}") from error

    # Report missing rows by name
    missing = expected_names - seen
    if missing:
        raise ValueError(f"{path.name} missing {name_field} {', '.join(sorted(missing))}.")

    return records
