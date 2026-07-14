from datetime import date

import pandas as pd

from news import (has_high_impact_news_for_date, load_news_events,
                  parse_news_rows_from_html, save_news_events)


def test_parse_news_rows_from_html_filters_high_impact():
    html = """
    <html><body>
      <table>
        <tr><th>Time</th><th>Currency</th><th>Event</th><th>Impact</th><th>Actual</th></tr>
        <tr><td>01:00</td><td>USD</td><td>Non Farm Payrolls</td><td>High</td><td>123</td></tr>
        <tr><td>02:00</td><td>EUR</td><td>Retail Sales</td><td>Medium</td><td>456</td></tr>
      </table>
    </body></html>
    """

    rows = parse_news_rows_from_html(html)

    assert len(rows) == 1
    assert rows[0]["event"] == "Non Farm Payrolls"
    assert rows[0]["impact"] == "High"


def test_save_and_load_news_events(tmp_path):
    output_path = tmp_path / "high_impact_news.csv"
    events = [{"time": "01:00", "currency": "USD", "event": "NFP", "impact": "High"}]

    save_news_events(events, output_path=output_path)
    loaded = load_news_events(output_path)

    assert output_path.exists()
    assert loaded.iloc[0]["event"] == "NFP"


def test_has_high_impact_news_for_date_checks_today():
    news_df = pd.DataFrame(
        [{"date": "2026-07-08", "event": "NFP", "impact": "High"}]
    )

    assert has_high_impact_news_for_date(news_df, current_date=date(2026, 7, 8))
    assert not has_high_impact_news_for_date(news_df, current_date=date(2026, 7, 9))
