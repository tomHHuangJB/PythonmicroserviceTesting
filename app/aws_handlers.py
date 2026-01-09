from typing import Protocol


class DedupStore(Protocol):
    def is_processed(self, request_id: str) -> bool:
        ...

    def mark_processed(self, request_id: str) -> None:
        ...


def process_event(event: dict, s3_client, dedup_store: DedupStore) -> dict:
    request_id = event.get("request_id")
    bucket = event.get("bucket")
    key = event.get("key")
    body = event.get("body", "")

    if not request_id or not bucket or not key:
        return {"statusCode": 400, "body": "missing fields"}

    if dedup_store.is_processed(request_id):
        return {"statusCode": 200, "body": "duplicate"}

    s3_client.put_object(Bucket=bucket, Key=key, Body=body.encode("utf-8"))
    dedup_store.mark_processed(request_id)
    return {"statusCode": 200, "body": "ok"}
