import csv
from io import StringIO
from typing import Iterable


def export_report(rows: Iterable[dict], bucket: str, key: str, s3_client) -> None:
    buffer = StringIO()
    rows = list(rows)
    if not rows:
        return

    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

    s3_client.put_object(Bucket=bucket, Key=key, Body=buffer.getvalue().encode("utf-8"))
