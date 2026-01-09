import boto3
import pytest
from botocore.stub import Stubber

from app.etl_export import export_report


@pytest.mark.unit
@pytest.mark.aws
def test_export_report_puts_csv():
    s3 = boto3.client("s3", region_name="us-east-1")

    rows = [
        {"account_id": 1, "amount": 100},
        {"account_id": 2, "amount": 200},
    ]

    expected_body = b"account_id,amount\r\n1,100\r\n2,200\r\n"

    with Stubber(s3) as stub:
        stub.add_response(
            "put_object",
            {"ETag": "etag"},
            {"Bucket": "b", "Key": "daily/report.csv", "Body": expected_body},
        )

        export_report(rows, "b", "daily/report.csv", s3)
