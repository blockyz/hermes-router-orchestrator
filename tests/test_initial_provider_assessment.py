"""Static documentary assessment never learns from execution reports."""
from scripts.initial_provider_assessment import assess


def test_partial_documentation_is_scored_without_invented_quality():
    result = assess('UnoRouter', {'RPM': '~1 (per model, per user)',
                                 'Models': '14 models', 'Context': 'Up to 1,000,000'})
    assert result['documentation_coverage_score'] == 60
    assert result['agentic_rate_screen'] == 'BELOW_MINIMUM'
    assert result['quality_score'] is None
    assert result['automatic_update'] is False
    assert result['dispatch_enabled'] is False


def test_retired_provider_remains_excluded_despite_high_rate():
    result = assess('PiRouter', {'RPM': '200 (Free Pool)', 'Models': 'rotating'})
    assert result['designation'] == 'RETIRED_EXCLUDED'
    assert result['agentic_rate_screen'] == 'EXCLUDED'
