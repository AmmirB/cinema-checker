import json
import os
import sys

import requests
from bs4 import BeautifulSoup

URL = "https://princecharlescinema.com/whats-on/"
# The site sits behind Cloudflare, which serves a bot challenge (403) to a bare
# "Mozilla/5.0" user agent. A full set of browser headers gets a normal page.
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}
DATA_FILE = "film_log.json"
PUSHOVER_LIMIT = 1024  # Pushover rejects messages longer than this


def get_current_films():
    response = requests.get(URL, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    titles = [a.get_text(strip=True) for a in soup.select("a.liveeventtitle")]
    # Keep order, drop duplicates
    return list(dict.fromkeys(titles))


def load_previous_films():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r") as f:
        return json.load(f)


def save_films(films):
    with open(DATA_FILE, "w") as f:
        json.dump(films, f, indent=2)


def send_push_notification(message, title="🎬 New Films at PCC"):
    user_key = os.getenv("PUSHOVER_USER_KEY")
    app_token = os.getenv("PUSHOVER_APP_TOKEN")
    if not user_key or not app_token:
        print("Pushover keys not set. Skipping notification.")
        return True

    response = requests.post("https://api.pushover.net/1/messages.json", data={
        "token": app_token,
        "user": user_key,
        "message": message,
        "title": title,
        "priority": 0,
    }, timeout=30)

    if response.status_code != 200:
        print("Failed to send push notification:", response.text)
        return False
    print("✅ Push notification sent!")
    return True


def chunk_lines(header, lines, limit=PUSHOVER_LIMIT):
    """Split a list of lines into messages that each fit under Pushover's limit."""
    messages, current = [], header
    for line in lines:
        candidate = current + "\n" + line
        if len(candidate) > limit and current != header:
            messages.append(current)
            current = header + " (cont.)\n" + line
        else:
            current = candidate
    messages.append(current)
    return messages


def fail(reason):
    """Shout about a broken check instead of exiting quietly with a green tick."""
    print(f"❌ {reason}")
    send_push_notification(f"The Prince Charles checker failed:\n{reason}"[:PUSHOVER_LIMIT],
                           title="⚠️ PCC checker broken")
    sys.exit(1)


if __name__ == "__main__":
    try:
        current_films = get_current_films()
    except requests.RequestException as e:
        fail(f"Couldn't fetch the What's On page: {e}")

    if not current_films:
        fail("Fetched the page but found no films. The page layout may have changed.")

    previous_films = load_previous_films()

    print("🎬 Currently Showing:")
    for title in current_films:
        print("•", title)

    new_films = [film for film in current_films if film not in previous_films]
    if new_films:
        print("\n🆕 New Films Detected:")
        for title in new_films:
            print("✨", title)

        messages = chunk_lines("New films listed at Prince Charles Cinema:",
                               [f"• {film}" for film in new_films])
        results = [send_push_notification(m) for m in messages]
        if not all(results):
            # Don't save, so the same films are retried tomorrow instead of being lost
            fail("Pushover rejected the notification; film log left unchanged so it retries.")
    else:
        print("\nNo new films since last check.")

    save_films(current_films)
