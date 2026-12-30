"""Find course pages that no longer exist. Run from backend: python -m tools.check_links

It waits one second between pages, so it takes about 15 minutes. Dead links go to data/dead_links.json.
Then run python -m tools.import_kaggle to remove these courses.
"""

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"


def is_dead(url):
    """True only when the site clearly says the page is gone. A timeout or a refusal proves nothing."""
    request = urllib.request.Request(url, headers={"User-Agent": "edugen-link-check"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return "/learn/" in url and "/learn/" not in response.url  # sent to a general page
    except urllib.error.HTTPError as error:
        return error.code in (404, 410)
    except OSError:
        return False


def main():
    urls = [course["url"] for course in json.loads((DATA / "courses.json").read_text(encoding="utf-8"))]
    path = DATA / "dead_links.json"
    dead = set(json.loads(path.read_text(encoding="utf-8"))) if path.exists() else set()
    for number, url in enumerate(urls, 1):
        if is_dead(url):
            dead.add(url)
            print("dead:", url, flush=True)
            path.write_text(json.dumps(sorted(dead), indent=1) + "\n", encoding="utf-8")
        if number % 50 == 0:
            print(f"{number} of {len(urls)} checked", flush=True)
        time.sleep(1)
    print(f"{len(dead)} dead links in total")


if __name__ == "__main__":
    main()
