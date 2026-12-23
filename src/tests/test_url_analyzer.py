from src.url_analyzer import analyze_text_urls, extract_urls


def test_extract_urls_cleans_punctuation():
    text = "Apply here: https://bit.ly/abc123, or check www.example.com/jobs."
    assert extract_urls(text) == ["https://bit.ly/abc123", "https://www.example.com/jobs"]


def test_trusted_academic_domain_low_risk():
    res = analyze_text_urls("Placement form: https://placement.college.ac.in/form")
    assert len(res) == 1
    assert res[0]["is_trusted"] is True
    assert res[0]["risk_delta"] < 0


def test_typosquat_domain_flagged():
    res = analyze_text_urls("HR mail: https://amaz0n-careers.example/apply")
    assert len(res) == 1
    assert res[0]["typosquat_hits"] == ["amazon"]
    assert res[0]["risk_delta"] > 0
