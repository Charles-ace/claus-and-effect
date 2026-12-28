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


def test_ordinal_may_and_spoken_question_mark():
    r1 = verify_proposal(
        "I'll fix the roof for $450 by the 5th of May.",
        {"task_quote": "fix the roof", "price_quote": "$450", "deadline_quote": "5th of May", "prompt_injection_detected": False},
    )
    assert r1["verdict"] == "SUSTAINED", r1

    r2 = verify_proposal(
        "I'll fix the roof for $450 no later than January 8th.",
        {"task_quote": "fix the roof", "price_quote": "$450", "deadline_quote": "no later than January 8th", "prompt_injection_detected": False},
    )
    assert r2["verdict"] == "SUSTAINED", r2

    r3 = verify_proposal(
        "I will fix the roof for $450 by Friday?",
        {"task_quote": "fix the roof", "price_quote": "$450", "deadline_quote": "Friday", "prompt_injection_detected": False},
    )
    assert r3["verdict"] == "OBJECTION", r3
    assert "a question mark" in r3["spoken_script"], r3["spoken_script"]

    r4 = verify_proposal(
        "I may fix the roof for $450 by May 5.",
        {"task_quote": "fix the roof", "price_quote": "$450", "deadline_quote": "May 5", "prompt_injection_detected": False},
    )
    assert r4["verdict"] == "OBJECTION", r4
    assert r4["hedge_negation_hits"] == ["may"], r4["hedge_negation_hits"]


if __name__ == "__main__":
    test_trap_a_maybe_and_vague_deadline()
    test_trap_b_negated_payment()
    test_valid_deal_sustained()
    test_no_later_than_and_may_date_sustained()
    test_contraction_and_question_objection()
    test_ordinal_may_and_spoken_question_mark()
    print("ALL_VERIFIER_UNIT_TESTS_PASS")
