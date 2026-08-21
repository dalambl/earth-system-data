from pathlib import Path

from climate_outlook.cfsv2 import _is_month_start, _issue_month


def test_cfsv2_issue_month_uses_the_latest_initialization() -> None:
    assert _issue_month("20260723 - 20260801") == "2026-08"
    assert _issue_month("Aug. 2-11 2026") == "2026-08"
    assert _issue_month("20260802") == "2026-08"


def test_cfsv2_retains_only_windows_ending_on_the_month_start() -> None:
    assert _is_month_start("20260723 - 20260801")
    assert _is_month_start("20260801")
    assert not _is_month_start("20260725 - 20260803")
    assert not _is_month_start("20260805")


def test_dashboard_explains_forecast_controls() -> None:
    dashboard = (Path(__file__).parents[1] / "src/climate_outlook/static/app.js").read_text()
    styles = (Path(__file__).parents[1] / "src/climate_outlook/static/style.css").read_text()

    assert "Choose the quantity being forecast" in dashboard
    assert "Select the forecast release year and month." in dashboard
    assert "The calendar month the forecast describes" in dashboard
    assert "Awaiting provider publication" not in dashboard
    assert (
        "const displayedSources = catalog.sources.filter((source) => artifactBySource.has(source.id));"
        in dashboard
    )
    assert "catalog.sources.filter((source) => artifactBySource.has(source.id))" in dashboard
    assert "map-card unavailable" not in dashboard
    assert ".subnav > a, .subnav > span" in styles
