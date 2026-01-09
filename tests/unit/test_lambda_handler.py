from dataclasses import dataclass

import boto3
import pytest
from botocore.stub import Stubber

from app.aws_handlers import process_event


@dataclass
class InMemoryDedup:
    seen: set

    def is_processed(self, request_id: str) -> bool:
        return request_id in self.seen

    def mark_processed(self, request_id: str) -> None:
        self.seen.add(request_id)


@pytest.mark.unit
@pytest.mark.aws
def test_lambda_handler_writes_once():
    s3 = boto3.client("s3", region_name="us-east-1")
    dedup = InMemoryDedup(seen=set())
    event = {"request_id": "r1", "bucket": "b", "key": "k", "body": "ok"}

    with Stubber(s3) as stub:
        stub.add_response(
            "put_object",
            {"ETag": "etag"},
            {"Bucket": "b", "Key": "k", "Body": b"ok"},
        )

        resp = process_event(event, s3, dedup)
        assert resp["statusCode"] == 200
        assert resp["body"] == "ok"

    resp_dupe = process_event(event, s3, dedup)
    assert resp_dupe["statusCode"] == 200
    assert resp_dupe["body"] == "duplicate"
