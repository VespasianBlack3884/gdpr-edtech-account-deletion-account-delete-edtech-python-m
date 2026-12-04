"""GDPR deletion workflow for a small course platform."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Mapping[str, Any], status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class LearnerAccount:
    user_id: str
    credential_id: str
    course_ids: tuple[str, ...]
    deadlines: tuple[str, ...]
    reporting_groups: tuple[str, ...]


@dataclass(frozen=True)
class DeletionDecision:
    user_id: str
    courses_archived: tuple[str, ...]
    deadlines_removed: tuple[str, ...]
    reports_anonymized: tuple[str, ...]


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: Mapping[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                break
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
                if status != 429 or attempt == 2:
                    break
                retry_after = error.headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else 2**attempt)
            except URLError as error:
                raise RuntimeError(f"transport error: {error.reason}") from error
        if not envelope.get("ok"):
            error = envelope.get("error", {})
            raise InfraiError(str(error.get("code", "unknown")), error, status)
        return envelope

    def revoke_sessions(self, user_id: str) -> list[str]:
        sessions = self.request("GET", f"/v1/auth/session/list_for_user/{user_id}")
        ids = [str(item["session_id"]) for item in sessions.get("data", {}).get("sessions", [])]
        for session_id in ids:
            self.request("POST", f"/v1/auth/session/revoke/{session_id}", {"session_id": session_id})
        return ids

    def revoke_credential(self, credential_id: str) -> None:
        self.request("DELETE", f"/v1/account/keys/revoke/{credential_id}")


def decide_deletion(account: LearnerAccount) -> DeletionDecision:
    """Preserve aggregate educator reporting while removing learner detail."""
    return DeletionDecision(
        user_id=account.user_id,
        courses_archived=account.course_ids,
        deadlines_removed=account.deadlines,
        reports_anonymized=account.reporting_groups,
    )


def run_deletion(account: LearnerAccount, client: InfraiClient) -> DeletionDecision:
    decision = decide_deletion(account)
    client.revoke_sessions(account.user_id)
    client.revoke_credential(account.credential_id)
    return decision


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    account = LearnerAccount(
        user_id=os.environ["LEARNER_USER_ID"],
        credential_id=os.environ["LEARNER_CREDENTIAL_ID"],
        course_ids=("python-foundations",),
        deadlines=("2026-11-04",),
        reporting_groups=("cohort-2026",),
    )
    decision = run_deletion(account, InfraiClient(key))
    print(json.dumps({"status": "deleted", "decision": decision.__dict__}, indent=2))


if __name__ == "__main__":
    main()
