"""Fetch per-country visitor counts from Flag Counter and save them to visitors/visitors.json.

Run by .github/workflows/update-visitors.yml on a schedule.
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

COUNTER = "NKZc"
BASE = f"https://s05.flagcounter.com/countries/{COUNTER}/"
OUT = "visitors/visitors.json"

ROW = re.compile(
    r'expand_country\("([a-z]{2})"\).*?<u>([^<]+)</u></a></font></td>'
    r'<td width=1%><font face=arial size=2>([\d,]+)</font>',
    re.S,
)
TOTAL = re.compile(r"Countries \d+ - \d+ of ([\d,]+)")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (visitor-globe updater)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def main():
    countries = {}
    total = None
    page = 1
    while True:
        html = get(BASE if page == 1 else f"{BASE}{page}/")
        if total is None:
            m = TOTAL.search(html)
            total = int(m.group(1).replace(",", "")) if m else 0
        new = 0
        for code, name, count in ROW.findall(html):
            code = code.upper()
            if code not in countries:
                countries[code] = {"name": name.strip(), "visitors": int(count.replace(",", ""))}
                new += 1
        if new == 0 or len(countries) >= total or page >= 20:
            break
        page += 1

    if total and not countries:
        sys.exit("Flag Counter page format changed: found 0 countries but total is %d" % total)

    try:
        old = json.load(open(OUT))
    except (OSError, ValueError):
        old = {}
    if old.get("countries") == countries:
        print("No change")
        return
    data = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "countries": countries}
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"Saved {len(countries)} countries")


if __name__ == "__main__":
    main()
