from datetime import datetime, timezone

import boto3
import pytest
from botocore.stub import Stubber

from tests.utils.aws_validation import assert_prefix_contains, assert_s3_object_present


@pytest.mark.unit
@pytest.mark.aws
def test_s3_head_object_validation():
    s3 = boto3.client("s3", region_name="us-east-1")

    with Stubber(s3) as stub:
        stub.add_response(
            "head_object",
            {
                "ContentLength": 10,
                "ContentType": "text/csv",
                "ETag": "\"etag\"",
                "LastModified": datetime.now(timezone.utc),
                "Metadata": {"source": "etl"},
            },
            {"Bucket": "b", "Key": "k"},
        )

        resp = assert_s3_object_present(s3, "b", "k", min_size=1)
        assert resp["Metadata"]["source"] == "etl"


@pytest.mark.unit
@pytest.mark.aws
def test_s3_prefix_contains_key():
    s3 = boto3.client("s3", region_name="us-east-1")

    with Stubber(s3) as stub:
        stub.add_response(
            "list_objects_v2",
            {
                "IsTruncated": False,
                "KeyCount": 1,
                "MaxKeys": 1000,
                "Name": "b",
                "Prefix": "daily/2024-01-01/",
                "Contents": [{"Key": "daily/2024-01-01/report.csv"}],
            },
            {"Bucket": "b", "Prefix": "daily/2024-01-01/"},
        )

        assert_prefix_contains(
            s3,
            "b",
            "daily/2024-01-01/",
            "daily/2024-01-01/report.csv",
        )
