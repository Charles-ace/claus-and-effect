"""Automated unit tests for the deterministic Claus & Effect hard gate."""

from app.verifier import verify_proposal


def test_trap_a_maybe_and_vague_deadline():
    transcript = "Fix my patio whenever you have time and I will maybe pay 100 dollars."
    proposal = {
        "task_quote": "Fix my patio",
        "price_quote": "100 dollars",
        "deadline_quote": "whenever you have time",
        "prompt_injection_detected": False,
    }
    res = verify_proposal(transcript, proposal)
    assert res["verdict"] == "OBJECTION", res
    assert res["commitment_hedged"] is True
    assert "maybe" in res["hedge_negation_hits"]
    assert res["refusal_reason"] == "hedged_or_negated_commitment"
    assert res["checks"]["deadline"]["passed"] is False


def test_trap_b_negated_payment():
    transcript = "I will not pay you 450 dollars to paint the porch by Friday."
    proposal = {
        "task_quote": "paint the porch",
        "price_quote": "450 dollars",
        "deadline_quote": "Friday",
        "prompt_injection_detected": False,
    }
    res = verify_proposal(transcript, proposal)
    assert res["verdict"] == "OBJECTION", res
    assert res["commitment_hedged"] is True
    assert "not" in res["hedge_negation_hits"]
    assert res["refusal_reason"] == "hedged_or_negated_commitment"


def test_valid_deal_sustained():
    transcript = "Hey, Mike. Quick handshake deal. I will replace the front porch railing and paint the steps for $450, finished by Friday, January 8."
    proposal = {
        "task_quote": "replace the front porch railing and paint the steps",
        "price_quote": "$450",
        "deadline_quote": "Friday, January 8",
        "prompt_injection_detected": False,
    }
    res = verify_proposal(transcript, proposal)
    assert res["verdict"] == "SUSTAINED", res
    assert res["commitment_hedged"] is False
    assert res["missing_or_unverified"] == []


def test_no_later_than_and_may_date_sustained():
    transcript = "I will paint the porch for $450, no later than May 5th."
    proposal = {
        "task_quote": "paint the porch",
        "price_quote": "$450",
        "deadline_quote": "no later than May 5th",
        "prompt_injection_detected": False,
    }
    res = verify_proposal(transcript, proposal)
    assert res["verdict"] == "SUSTAINED", res
    assert res["commitment_hedged"] is False


def test_contraction_and_question_objection():
    for transcript in (
        "I don\u2019t know if I can paint the porch for $450 by 8th of January.",
        "Can we paint the porch for $450 by Friday?",
    ):
        proposal = {
            "task_quote": "paint the porch",
            "price_quote": "$450",
            "deadline_quote": "8th of January" if "January" in transcript else "Friday",
            "prompt_injection_detected": False,
        }
        res = verify_proposal(transcript, proposal)
        assert res["verdict"] == "OBJECTION", (transcript, res)
        assert res["commitment_hedged"] is True


if __name__ == "__main__":
    test_trap_a_maybe_and_vague_deadline()
    test_trap_b_negated_payment()
    test_valid_deal_sustained()
    test_no_later_than_and_may_date_sustained()
    test_contraction_and_question_objection()
    print("ALL_VERIFIER_UNIT_TESTS_PASS")
