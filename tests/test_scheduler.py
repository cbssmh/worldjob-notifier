import pytest

import scheduler


def run(monkeypatch, failing=()):
    sites = [{"name": "First"}, {"name": "Second"}]
    processed, pings = [], []

    def process(site):
        processed.append(site["name"])
        if site["name"] in failing:
            raise RuntimeError("source unavailable")
        return {"status": "unchanged", "site": site["name"], "new_count": 0}

    monkeypatch.setattr(scheduler, "load_sites", lambda: sites)
    monkeypatch.setattr(scheduler, "process_site", process)
    monkeypatch.setattr(scheduler, "report_success", lambda: pings.append(1))
    scheduler.check_sites()
    return processed, pings


@pytest.mark.parametrize("failing, ping_count", [((), 1), (("First",), 0)])
def test_failure_is_isolated_and_blocks_success_signal(monkeypatch, failing, ping_count):
    processed, pings = run(monkeypatch, failing)
    assert processed == ["First", "Second"]
    assert len(pings) == ping_count


def test_sites_file_path_does_not_depend_on_cwd(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert scheduler.load_sites()[0]["name"] == "WorldJob Notice"
