import datetime
from Src.policy_rules import resolve_rules, parse_date
from Src.loader import load_policy

# Minimal mockup of clauses for fast testing
mock_clauses = [
    {"id": "§6.4.1", "text": "the first **$120 per month** of household earnings"},
    {"id": "§4.3.2", "text": "within **10 calendar days**"},
    {"id": "§9.1.4", "text": "within the **30 calendar days**"},
    {"id": "§6.6.1", "text": "A household is not eligible where countable income exceeds the applicable threshold."},
    {"id": "§10.5.2", "text": "by 20 per cent for a period"},
    {"id": "§10.5.3", "text": "A sanction must not be imposed where"}
]


def test_date_parsing():
    assert parse_date("2026-03-05") == datetime.date(2026, 3, 5)
    assert parse_date("05-03-2026") == datetime.date(2026, 3, 5)
    assert parse_date(datetime.date(2026, 3, 5)) == datetime.date(2026, 3, 5)
    assert parse_date(None) is None


def test_pre_amendment_determination():
    # Determination on 15 Feb 2026 (Before 1 March 2026)
    resolved, notes = resolve_rules(mock_clauses, determination_date="2026-02-15")
    
    # Check baseline disregard remains $120
    c_disregard = next(c for c in resolved if c["id"] == "§6.4.1")
    assert "$120" in c_disregard["text"]
    assert "$175" not in c_disregard["text"]
    
    # Check baseline sanction remains 20%
    c_sanction = next(c for c in resolved if c["id"] == "§10.5.2")
    assert "20 per cent" in c_sanction["text"]
    assert "15 per cent" not in c_sanction["text"]
    
    # §10.5.3A should NOT be inserted
    assert not any(c["id"] == "§10.5.3A" for c in resolved)


def test_post_amendment_determination():
    # Determination on 5 March 2026 (On/after 1 March 2026)
    resolved, notes = resolve_rules(mock_clauses, determination_date="2026-03-05")
    
    # Check disregard becomes $175
    c_disregard = next(c for c in resolved if c["id"] == "§6.4.1")
    assert "$175" in c_disregard["text"]
    assert "$120" not in c_disregard["text"]
    assert c_disregard["amended"] is True
    
    # Check sanction becomes 15%
    c_sanction = next(c for c in resolved if c["id"] == "§10.5.2")
    assert "15 per cent" in c_sanction["text"]
    assert "20 per cent" not in c_sanction["text"]
    assert c_sanction["amended"] is True
    
    # §10.5.3A should be inserted
    assert any(c["id"] == "§10.5.3A" for c in resolved)
    c_new = next(c for c in resolved if c["id"] == "§10.5.3A")
    assert "increased the award" in c_new["text"]


def test_pre_amendment_change_event():
    # Event occurred on 20 Feb 2026 (Before 1 March 2026)
    resolved, notes = resolve_rules(mock_clauses, event_date="2026-02-20", determination_date="2026-03-05")
    
    # §4.3.2 reporting period should stay 10 days
    c_432 = next(c for c in resolved if c["id"] == "§4.3.2")
    assert "10 calendar days" in c_432["text"]
    assert "14 calendar days" not in c_432["text"]
    
    # §9.1.4 reporting period should stay 30 days
    c_914 = next(c for c in resolved if c["id"] == "§9.1.4")
    assert "30 calendar days" in c_914["text"]
    assert "14 calendar days" not in c_914["text"]


def test_post_amendment_change_event():
    # Event occurred on 5 March 2026 (On/after 1 March 2026)
    resolved, notes = resolve_rules(mock_clauses, event_date="2026-03-05", determination_date="2026-03-10")
    
    # §4.3.2 reporting period should become 14 days
    c_432 = next(c for c in resolved if c["id"] == "§4.3.2")
    assert "14 calendar days" in c_432["text"]
    assert "10 calendar days" not in c_432["text"]
    assert c_432["amended"] is True
    
    # §9.1.4 reporting period should become 14 days
    c_914 = next(c for c in resolved if c["id"] == "§9.1.4")
    assert "14 calendar days" in c_914["text"]
    assert "30 calendar days" not in c_914["text"]
    assert c_914["amended"] is True


def test_spanning_claim_period():
    # Claim spans from 20 Feb 2026 to 10 March 2026
    resolved, notes = resolve_rules(mock_clauses, claim_start="2026-02-20", claim_end="2026-03-10")
    
    # Both disregard and threshold should have transitional flag
    c_disregard = next(c for c in resolved if c["id"] == "§6.4.1")
    assert c_disregard["transitional"] is True
    assert "apportioned" in c_disregard["text"]
    
    c_threshold = next(c for c in resolved if c["id"] == "§6.6.1")
    assert c_threshold["transitional"] is True
    assert "Spanning Claim Apportionment" in c_threshold["text"]
