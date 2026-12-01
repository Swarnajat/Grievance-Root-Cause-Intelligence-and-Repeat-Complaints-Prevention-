"""AI pipeline unit & evaluation tests: PII redaction, multilingual NLP, duplicates, root-cause explainability."""

from __future__ import annotations

from app.ai.nlp_engine import MultilingualNLPEngine
from app.ai.pii_redactor import PIIRedactor
from app.ai.root_cause import ExplainableRootCauseEngine


def test_pii_redactor_scrubs_phone_aadhaar_email_name_address():
    redactor = PIIRedactor()
    sample = (
        "My name is Rajesh Sharma, H.No. 42-B, phone +91 9876543210, "
        "Aadhaar 1234 5678 9012, email rajesh@example.com. Water supply stopped."
    )
    res = redactor.redact(sample)
    assert "9876543210" not in res.redacted_text
    assert "1234 5678 9012" not in res.redacted_text
    assert "rajesh@example.com" not in res.redacted_text
    assert "Rajesh Sharma" not in res.redacted_text
    assert "42-B" not in res.redacted_text
    assert res.redacted_count >= 4


def test_pii_redactor_handles_hindi_names_and_houses():
    redactor = PIIRedactor()
    sample = "मेरा नाम सुरेश पाटीदार मकान नंबर 18 वार्ड 4 में नल जल पानी बंद है 9826012345"
    res = redactor.redact(sample)
    assert "सुरेश पाटीदार" not in res.redacted_text
    assert "9826012345" not in res.redacted_text
    assert res.redacted_count >= 2


def test_multilingual_language_detection_and_classification():
    nlp = MultilingualNLPEngine()
    assert nlp.detect_language("ग्राम बिलकिसगंज में पिछले 5 दिनों से पीने का पानी नहीं आ रहा है।") == "hi"
    assert nlp.detect_language("Bilquisganj mein nal jal paani nahi aa raha hai") == "hinglish"
    assert nlp.detect_language("Irregular drinking water supply in village under scheme.") == "en"

    cats = [
        ("cat-water", "Drinking Water", ["water", "pump", "tap"], ["पानी", "नल", "मोटर"]),
        ("cat-power", "Electricity", ["electricity", "voltage", "transformer"], ["बिजली", "वोल्टेज"]),
        ("cat-pds", "Public Distribution System", ["ration", "pds", "biometric"], ["राशन", "अनाज"]),
    ]
    eval_cases = [
        ("ग्राम में नल से पानी नहीं आ रहा और मोटर खराब है", "cat-water"),
        ("Frequent voltage drop and transformer trip in evening", "cat-power"),
        ("ई-पॉस मशीन में बायोमेट्रिक से राशन नहीं मिला", "cat-pds"),
        ("Tap water supply irregular for 4 days", "cat-water"),
    ]
    correct = sum(1 for text, expected in eval_cases if nlp.classify_category(text, cats)[0] == expected)
    assert correct == len(eval_cases)


def test_near_duplicate_and_false_positive_separation():
    nlp = MultilingualNLPEngine()
    texts = [
        "Irregular drinking water supply in Bilquisganj under NAL-JAL-SEHORE-04; pump motor fault.",
        "Irregular drinking water supply in Bilquisganj under NAL-JAL-SEHORE-04; pump motor fault!",
        "Widow pension DBT payment pending due to Aadhaar KYC mismatch at bank branch.",
    ]
    matches = nlp.find_near_duplicates(texts, threshold=0.78)
    pairs = {(m.source_index, m.target_index) for m in matches}
    assert (0, 1) in pairs
    # Unrelated pension text must NOT falsely match water complaint
    assert (0, 2) not in pairs
    assert (1, 2) not in pairs


def test_root_cause_engine_outputs_supporting_contradictory_and_missing_evidence():
    engine = ExplainableRootCauseEngine()
    drafts = engine.generate_for_cluster(
        department_code="PHE",
        district_name="Sehore",
        block_summary="Sehore & Ichhawar",
        scheme_code="NAL-JAL-SEHORE-04",
        grievance_count=420,
        repeat_count=238,
        unique_locality_count=12,
        time_window_days=60,
        sample_texts=["पंप मोटर खराब है", "pump fault no water"],
        reopened_ratio=0.22,
    )
    assert len(drafts) == 3
    for d in drafts:
        assert len(d.supporting_evidence) >= 1
        assert len(d.contradictory_evidence) >= 1
        assert len(d.missing_evidence) >= 1
        assert len(d.suggested_verification_steps) >= 2
        assert 0.0 < d.confidence_score <= 1.0
