# hn-scraper

GitHub Actions runs the Hacker News scraper every Monday at 09:00 UTC. You can also run the Hacker News Digest workflow manually.

The scraper emails the top 20 stories through Mailgun and writes all ranked stories to `docs/data/hn-digest-YYYY-MM-DD.csv`. The workflow commits the CSV and `docs/digest.json` for the [GitHub Pages archive](https://bojanadejanovic.github.io/hn-scraper/). Rerunning on the same UTC date replaces that digest and sends another email.

## Configuration

Set `MAILGUN_DOMAIN` and `MAILGUN_API_KEY` as Actions secrets and `EMAIL_RECIPIENT` as a repository variable. Adjust `TOP_N` in the workflow to change the email length.
