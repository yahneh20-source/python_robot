import re
import requests

url = 'https://tradingeconomics.com/calendar'
r = requests.get(url, headers={'User-Agent':'Mozilla/5.0'}, timeout=30)
print('status', r.status_code)
text = r.text
print('len', len(text))
for token in ['calendar', 'eventid', 'impact', 'data', 'json', 'tradingeconomics', 'api']:
    print(token, text.lower().find(token.lower()))

for match in re.finditer(r'https?://[^"\'\s<>]+', text):
    candidate = match.group(0)
    if any(k in candidate.lower() for k in ['api', 'calendar', 'tradingeconomics', 'cloudfront', 'cdn']):
        print(candidate)

for match in re.finditer(r'"([^"]*calendar[^"]*)"', text, re.I):
    print('quoted calendar', match.group(1))
