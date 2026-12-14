from analysis.checks import run_basic_checks


def test_basic_checks_pass():
    results = run_basic_checks("configs/machine.yaml")
    assert results, "expected checks"
    assert all(r.ok for r in results), [r for r in results if not r.ok]
