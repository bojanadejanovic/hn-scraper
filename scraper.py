from dotenv import load_dotenv
import os
import csv
import json
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

load_dotenv(dotenv_path=".env.local")  # 👈 explicitly load your file

# === Config from env ===
MAILGUN_DOMAIN = os.environ["MAILGUN_DOMAIN"]
MAILGUN_API_KEY = os.environ["MAILGUN_API_KEY"]
EMAIL_RECIPIENT = os.environ["EMAIL_RECIPIENT"]
TOP_N = int(os.environ.get("TOP_N", 20))
EMAIL_SENDER = f"HN Daily <mailgun@{MAILGUN_DOMAIN}>"

# === Scrape Hacker News ===
BASE_URL = "https://news.ycombinator.com/?p="
ITEMS = []

for page in range(1, 20):  # Pages 1 to 10
    print(f"Scraping page {page}...")
    res = requests.get(BASE_URL + str(page))
    soup = BeautifulSoup(res.text, 'html.parser')

    stories = soup.select(".athing")
    subtexts = soup.select(".athing + tr")

    for story, subtext in zip(stories, subtexts):
        title_tag = story.select_one(".titleline a")
        if not title_tag:
            continue  # Skip malformed rows

        title = title_tag.get_text(strip=True)
        link = title_tag['href']
        score_tag = subtext.select_one(".score")
        score = int(score_tag.get_text().split()[0]) if score_tag else 0

        ITEMS.append({
            "title": title,
            "link": link,
            "score": score
        })



# === Sort and prepare email content ===
sorted_items = sorted(ITEMS, key=lambda x: x["score"], reverse=True)


if not sorted_items:
    raise RuntimeError("No stories found, skipping digest publication")

date = datetime.now(timezone.utc).date().isoformat()
docs = Path("docs")
csv_path = docs / "data" / f"hn-digest-{date}.csv"
index_path = docs / "digest.json"
history = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
entry = {"date": date, "csv": csv_path.relative_to(docs).as_posix()}
digests = [entry] + [item for item in history if item["date"] != date]

csv_path.parent.mkdir(parents=True, exist_ok=True)
with csv_path.open("w", encoding="utf-8", newline="") as output:
    writer = csv.DictWriter(output, fieldnames=["title", "link", "score"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted_items)

index_path.write_text(json.dumps(digests, indent=2) + "\n", encoding="utf-8")
print(f"Archived {len(sorted_items)} stories in {csv_path}")

# === Create HTML and text body for email ===
html_body = "<html><body>"
html_body += "<h2>🔥 Hacker News Weekly Digest</h2><ol>"

for item in sorted_items[:TOP_N]:
    html_body += f"<li><strong>{item['score']} pts</strong> - <a href='{item['link']}'>{item['title']}</a></li>"

html_body += "</ol></body></html>"

text_body = "\n\n".join(
    [f"{item['title']} ({item['score']} points)\n{item['link']}" for item in sorted_items[:TOP_N]]
)



# === Send email using Mailgun ===
print("Sending email...")
response = requests.post(
    f"https://api.mailgun.net/v3/{MAILGUN_DOMAIN}/messages",
    auth=("api", MAILGUN_API_KEY),
    data={
        "from": EMAIL_SENDER,
        "to": EMAIL_RECIPIENT,
        "subject": "🔥 Hacker News Weekly Digest",
        "text": text_body, # fallback for text-only email clients
        "html": html_body
    }
)

# === Log ===
if response.status_code == 200:
    print("✉️ Email sent successfully!")
else:
    print("❌ Failed to send email.")
    print("Status Code:", response.status_code)
    print("Response:", response.text)
