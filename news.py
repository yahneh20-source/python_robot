import time
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd
from bs4 import BeautifulSoup

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait
except ImportError:  # pragma: no cover - optional dependency
    webdriver = None
    Options = None
    By = None
    EC = None
    WebDriverWait = None

try:
    import requests
except ImportError:  # pragma: no cover - optional dependency
    requests = None


DEFAULT_NEWS_URL = "https://tradingeconomics.com/calendar"
DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parent / "news" / "high_impact_news.csv"


def get_project_root() -> Path:
    return Path(__file__).resolve().parent


def build_driver(headless: bool = True):
    if webdriver is None or Options is None:
        raise RuntimeError("Selenium is not installed")

    chrome_options = Options()
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--no-sandbox")
    if headless:
        chrome_options.add_argument("--headless=new")

    chrome_options.add_experimental_option(
        "prefs",
        {
            "download.default_directory": str(get_project_root()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
        },
    )
    return webdriver.Chrome(options=chrome_options)


def fetch_news_page(url: str = DEFAULT_NEWS_URL, headless: bool = True) -> str:
    if requests is not None:
        try:
            response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            response.raise_for_status()
            return response.text
        except Exception as exc:
            print(f"requests fetch failed: {exc}")
            raise

    if webdriver is None or Options is None or By is None or EC is None or WebDriverWait is None:
        raise RuntimeError("Unable to fetch the news page without requests or Selenium")

    driver = build_driver(headless=headless)
    wait = WebDriverWait(driver, 30)
    try:
        driver.get(url)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))
        time.sleep(3)
        return driver.page_source
    finally:
        driver.quit()


def normalize_impact(value: Optional[str]) -> str:
    if not value:
        return ""
    cleaned = value.strip().lower()
    if "high" in cleaned:
        return "High"
    if "medium" in cleaned or "moderate" in cleaned:
        return "Medium"
    if "low" in cleaned:
        return "Low"
    return value.strip()


def parse_news_rows_from_html(html: str, impact_filter: Optional[Iterable[str]] = None) -> List[dict]:
    soup = BeautifulSoup(html, "html.parser")
    normalized_filter = {item.lower() for item in (impact_filter or ["high"])}
    events: List[dict] = []

    for row in soup.select("tr[data-event]"):
        event_text = row.select_one("a.calendar-event")
        if event_text is None:
            continue

        event_name = event_text.get_text(" ", strip=True)
        if not event_name:
            continue

        time_value = ""
        time_cell = row.select_one("span.event-0")
        if time_cell is not None:
            time_value = time_cell.get_text(" ", strip=True)

        impact_value = "Unknown"
        for cell in row.find_all("td"):
            classes = " ".join(cell.get("class", []))
            if "calendar-item-positive" in classes:
                impact_value = "High"
                break
            if "calendar-item-negative" in classes:
                impact_value = "High"
                break

        if normalized_filter and impact_value.lower() not in normalized_filter:
            continue

        actual_value = ""
        actual_cell = row.find("span", id="actual")
        if actual_cell is not None:
            actual_value = actual_cell.get_text(" ", strip=True)

        forecast_value = ""
        forecast_cell = row.find("a", id="forecast")
        if forecast_cell is not None:
            forecast_value = forecast_cell.get_text(" ", strip=True)

        previous_value = ""
        previous_cell = row.find("span", id="previous")
        if previous_cell is not None:
            previous_value = previous_cell.get_text(" ", strip=True)

        events.append(
            {
                "time": time_value,
                "currency": row.get("data-country", ""),
                "event": event_name,
                "impact": impact_value,
                "actual": actual_value,
                "forecast": forecast_value,
                "previous": previous_value,
            }
        )

    if events:
        return events

    table = soup.find("table")
    if table is None:
        return []

    rows = table.find_all("tr")
    if not rows:
        return []

    headers = []
    for header_cell in rows[0].find_all(["th", "td"]):
        headers.append(header_cell.get_text(" ", strip=True).lower())

    if not headers:
        return []

    for row in rows[1:]:
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["th", "td"])]
        if not cells:
            continue

        row_data = {}
        for index, header in enumerate(headers):
            if index < len(cells):
                row_data[header] = cells[index]

        time_value = row_data.get("time") or row_data.get("date") or row_data.get("datetime") or ""
        currency_value = row_data.get("currency") or row_data.get("country") or ""
        event_value = row_data.get("event") or row_data.get("title") or row_data.get("name") or ""
        impact_value = normalize_impact(row_data.get("impact") or row_data.get("importance") or "")
        actual_value = row_data.get("actual") or row_data.get("value") or ""
        forecast_value = row_data.get("forecast") or ""
        previous_value = row_data.get("previous") or ""

        if not event_value:
            continue

        if normalized_filter and impact_value.lower() not in normalized_filter:
            continue

        events.append(
            {
                "time": time_value,
                "currency": currency_value,
                "event": event_value,
                "impact": impact_value,
                "actual": actual_value,
                "forecast": forecast_value,
                "previous": previous_value,
            }
        )

    return events


def save_news_events(events: List[dict], output_path: Optional[Path] = None) -> Path:
    target_path = output_path or DEFAULT_OUTPUT_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)

    dataframe = pd.DataFrame(events)
    if dataframe.empty:
        dataframe = pd.DataFrame(columns=["time", "currency", "event", "impact", "actual", "forecast", "previous"])

    dataframe.to_csv(target_path, index=False)
    return target_path


def load_news_events(output_path: Optional[Path] = None) -> pd.DataFrame:
    target_path = output_path or DEFAULT_OUTPUT_PATH
    if not target_path.exists():
        return pd.DataFrame(columns=["time", "currency", "event", "impact", "actual", "forecast", "previous", "date"])

    dataframe = pd.read_csv(target_path)
    if "date" not in dataframe.columns:
        dataframe["date"] = ""
    return dataframe


def has_high_impact_news_for_date(news_df: pd.DataFrame, current_date: Optional[date] = None) -> bool:
    if news_df is None or news_df.empty:
        return False

    if current_date is None:
        current_date = date.today()

    if "date" not in news_df.columns:
        news_df = news_df.copy()
        news_df["date"] = ""

    for value in news_df.get("date", []):
        if not value:
            continue
        try:
            parsed_date = datetime.strptime(str(value), "%Y-%m-%d").date()
        except ValueError:
            continue
        if parsed_date == current_date:
            return True

    return False


def collect_high_impact_news(
    output_path: Optional[Path] = None,
    url: str = DEFAULT_NEWS_URL,
    headless: bool = True,
) -> pd.DataFrame:
    try:
        html = fetch_news_page(url=url, headless=headless)
        events = parse_news_rows_from_html(html, impact_filter=["high"])
        save_news_events(events, output_path=output_path)
        return load_news_events(output_path=output_path)
    except Exception as exc:
        print(f"Unable to collect news events: {exc}")
        return load_news_events(output_path=output_path)


if __name__ == "__main__":
    dataframe = collect_high_impact_news()
    print(dataframe.head().to_string(index=False))