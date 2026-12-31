"""Request text size is a route/context concern, not an arbitrary Router ceiling."""
import pytest

from desktop_router.worker import plan


@pytest.mark.parametrize('criterion', [
    {'expected': 'answer ' * 1400},
    {'csv_row': ['cell' * 2100]},
    {'deliverable': 'text'},
])
def test_long_objective_and_acceptance_are_preserved(criterion):
    objective = 'requested detail ' * 700
    tasks, _ = plan({'tasks': [dict(id='work', objective=objective, **criterion)]}, 'run')
    assert tasks[0].objective == objective
    expected = next(iter(criterion.values()))
    assert tasks[0].acceptance_criteria[0].expected_result == expected
