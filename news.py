import requests
from bs4 import BeautifulSoup as bs

resp = requests.get("https://tradingeconomics.com/calendar")

if resp.status_code == 200:
    soup = bs(resp.content, "html.parser")
    table = soup.find("table", {"id": "calendar"})
    rows = table.find_all("tr")

    for row in rows[1:]:
        cols = row.find_all("td")
        if len(cols) >= 5:
            time = cols[0].text.strip()
            country = cols[1].text.strip()
            event = cols[2].text.strip()
            actual = cols[3].text.strip()
            forecast = cols[4].text.strip()

            print(f"Time: {time}, Country: {country}, Event: {event}, Actual: {actual}, Forecast: {forecast}")
else:
    print(f"Failed to retrieve data. Status code: {resp.status_code}")
    