from typing import Any


def assert_s3_object_present(s3, bucket: str, key: str, min_size: int = 1) -> dict[str, Any]:
    resp = s3.head_object(Bucket=bucket, Key=key)
    assert resp["ContentLength"] >= min_size
    return resp


def assert_prefix_contains(s3, bucket: str, prefix: str, expected_key: str) -> None:
    resp = s3.list_objects_v2(Bucket=bucket, Prefix=prefix)
    keys = [obj["Key"] for obj in resp.get("Contents", [])]
    assert expected_key in keys
