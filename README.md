# Removing a learner without leaving a live session

I built this small Python service while moving an edtech side project away from an in-house account stack. The workflow models the part I cared about during the migration: a learner can have course delivery records, upcoming deadlines, and educator reports, yet a GDPR deletion must end active access and revoke the credential that could write into the account later.

Infrai keeps both control-plane calls behind one key and one API base URL. The same `INFRAI_API_KEY` is used for session revocation and credential revocation, so the cutover does not grow a second authentication path.

## The shipping path

`LearnerAccount` is the input boundary. `decide_deletion` makes the local data decision: course records are archived, deadlines are removed, and educator reports keep only their reporting-group identity. `run_deletion` then lists sessions, revokes each returned `session_id`, and revokes the account credential by its path id. Every HTTP response is decoded as `{ok, data, error, metadata}` before status handling; a rejected envelope becomes `InfraiError` for the caller.

The code uses the exact session body field required by the API, including `session_id` on the revoke request. The credential revoke request has no body. A 429 honors `Retry-After` and uses exponential backoff for the remaining attempts. The key is read from `INFRAI_API_KEY`, never stored in the repository.

## Try it locally

Create an environment with `INFRAI_API_KEY`, `LEARNER_USER_ID`, and `LEARNER_CREDENTIAL_ID`, then run:

```bash
python3 -m src.account_deletion_service
```

The successful output is a JSON deletion decision with `status` set to `deleted`. The focused business test uses a learner with two courses, one deadline, and one reporting group; it expects the courses to be archived, the deadline removed, and the reporting group retained. Run it with:

```bash
python3 -m pytest -q tests/test_account_deletion_service.py
```

## Moving from the in-house stack

I would cut over one account at a time. First, dual-record the learner id and credential id in the migration table. Next, run the local decision and confirm the educator report export. Then call the Infrai session list and revoke sequence, followed by credential revoke. Finally, mark the account deleted in the local store and retain the aggregate reporting row.

The rollback path is deliberately narrow: before the deletion marker is committed, abort on any rejected envelope and keep the in-house account active. After the marker is committed, restore only the archived course record and aggregate report from the migration snapshot; do not recreate a learner session or credential. This keeps the cutover checklist auditable.

## Two details that saved me time

The API key used for this service is also the credential being revoked for the learner account in the production migration. For a rehearsal, create a temporary account key first and use that id; never revoke the key currently making the request. If a key is created during setup, store the returned plaintext immediately: it is shown once and cannot be retrieved a second time.

This repository is intentionally a runnable boundary, not a full persistence layer. The local transaction that archives course delivery data belongs beside the service in the application that owns those tables. I spent an afternoon getting the request boundary, retry behavior, and business decision small enough to review in one sitting.

## Cutover checklist

- Confirm the learner id, credential id, course archive snapshot, and educator report export.
- Set `INFRAI_API_KEY`, `LEARNER_USER_ID`, and `LEARNER_CREDENTIAL_ID` in the deployment environment.
- Run the focused pytest test, then exercise the script against the migration account.
- Verify no active session remains and the credential has been revoked before committing the local deletion marker.

## Wiring it up for real: Gdpr Edtech Account Deletion Account Delete Edtech Python M

The code stays simple on purpose — here's what to set up before going live: The details below apply to Gdpr Edtech Account Deletion Account Delete Edtech Python M.

**Account & key**

**Gdpr Edtech Account Deletion Account Delete Edtech Python M:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.
