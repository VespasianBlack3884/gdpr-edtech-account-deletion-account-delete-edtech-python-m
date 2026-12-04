from src.account_deletion_service import LearnerAccount, decide_deletion


def test_deletion_keeps_reporting_groups_but_removes_learner_deadlines():
    account = LearnerAccount("learner-17", "key-44", ("algebra", "biology"), ("2026-10-30",), ("evening",))

    decision = decide_deletion(account)

    assert decision.user_id == "learner-17"
    assert decision.courses_archived == ("algebra", "biology")
    assert decision.deadlines_removed == ("2026-10-30",)
    assert decision.reports_anonymized == ("evening",)
