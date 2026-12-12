"""The delivery bot. Runs in GitHub Actions when someone opens a "Pull a card" issue.

For every open pull issue it issues a card to the author (one per account),
commits it to the `cards` branch, then replies with the card and closes the
issue. It reads only the author's login and id; issue titles and bodies are
never used.

    python delivery/deliver.py --out <checkout of the cards branch>
    python delivery/deliver.py --out <dir> --dry-run issues.json   # no network, no git
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request

from card import RARITIES, image_mime, render, visitor_card
from wall import render_wall

LABEL = "pull-card"
TITLE = re.compile(r"pull\s+(my|a)\s+card", re.I)
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
MAX_PER_RUN = 25
REPO = os.environ.get("GITHUB_REPOSITORY", "FathiGhanem/FathiGhanem")
OWNER = REPO.split("/")[0]
BRANCH = "cards"


def api(method, path, body=None):
    req = urllib.request.Request(
        f"https://api.github.com{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                 "User-Agent": "fgg-card-bot"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
    return json.loads(raw) if raw else None


def open_pull_issues():
    issues = api("GET", f"/repos/{REPO}/issues?state=open&per_page=100&sort=created&direction=asc") or []
    return [i for i in issues if "pull_request" not in i and
            (any(lb["name"] == LABEL for lb in i.get("labels", [])) or TITLE.search(i.get("title") or ""))]


def fetch_avatar(user_id, size):
    url = f"https://avatars.githubusercontent.com/u/{int(user_id)}?s={size}&v=4"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "fgg-card-bot"}), timeout=15) as resp:
            data = resp.read(400_000)
    except OSError:
        return b""
    return data if image_mime(data) else b""


def raw_url(path):
    return f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{path}"


def card_img(entry, width):
    return (f'<a href="https://github.com/{OWNER}"><img src="{raw_url(entry["file"])}" width="{width}" '
            f'alt="FGG card No. {entry["no"]:03d} issued to @{entry["login"]}"></a>')


def delivered_reply(entry):
    odds = RARITIES[entry["rarity"]][3]
    return f"""{card_img(entry, 560)}

**Delivered, @{entry["login"]}.** Card No. {entry["no"]:03d} · {entry["rarity"]} ({odds}% of accounts get this one)

Watch it: the card flips, the coin scratches the panel and your line of code shows up. Rarity is tied to your account, so this card is yours for good.

Put it on your own profile:

```html
{card_img(entry, 400)}
```

<sub>Issued by the delivery bot of [fggstore.com](https://fggstore.com) · [how it works](https://github.com/{REPO}/tree/main/delivery)</sub>
"""


def again_reply(entry):
    return f"""@{entry["login"]}, you already have card No. {entry["no"]:03d}: one per account. Here it is again.

{card_img(entry, 560)}
"""


NOT_A_PERSON = "Cards go to people only, so this one stays in the deck."


def load_registry(out):
    path = os.path.join(out, "cards.json")
    if not os.path.exists(path):
        return {"cards": []}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_avatars(out, cards):
    avatars = {}
    for c in cards:
        path = os.path.join(out, c.get("thumb", ""))
        if c.get("thumb") and os.path.exists(path):
            with open(path, "rb") as fh:
                avatars[c["id"]] = fh.read()
    return avatars


def write(out, rel, data):
    path = os.path.join(out, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    with open(path, mode, **({} if mode == "wb" else {"encoding": "utf-8", "newline": "\n"})) as fh:
        fh.write(data)


def issue_cards(out, issues, today, get_avatar):
    """Issues cards for the given issues. Returns (replies, new entries)."""
    registry = load_registry(out)
    by_id = {c["id"]: c for c in registry["cards"]}
    replies, new = [], []
    for issue in sorted(issues, key=lambda i: i["number"])[:MAX_PER_RUN]:
        user = issue["user"]
        login, uid = user["login"], int(user["id"])
        if user.get("type") != "User" or not LOGIN.fullmatch(login):
            replies.append((issue["number"], NOT_A_PERSON))
            continue
        if uid in by_id:
            replies.append((issue["number"], again_reply(by_id[uid])))
            continue
        no = max([c["no"] for c in registry["cards"]], default=1) + 1
        card = visitor_card(login, uid, no, get_avatar(uid, 200), today)
        thumb = get_avatar(uid, 48)
        entry = {"no": no, "login": login, "id": uid, "rarity": card.rarity, "code": card.code,
                 "issued": today.isoformat(), "issue": issue["number"],
                 "file": f"cards/{no:03d}-{login.lower()}.svg"}
        write(out, entry["file"], render(card))
        if thumb:
            entry["thumb"] = f"avatars/{uid}.{'png' if image_mime(thumb) == 'image/png' else 'jpg'}"
            write(out, entry["thumb"], thumb)
        registry["cards"].append(entry)
        by_id[uid] = entry
        new.append(entry)
        replies.append((issue["number"], delivered_reply(entry)))
    if new:
        write(out, "cards.json", json.dumps(registry, indent=1) + "\n")
        write(out, "wall.svg", render_wall(registry["cards"], load_avatars(out, registry["cards"])))
    return replies, new


def git(out, *args):
    subprocess.run(["git", "-C", out, *args], check=True)


def publish(out, new):
    git(out, "add", "-A")
    msg = (f"Deliver card No. {new[0]['no']:03d} to @{new[0]['login']}" if len(new) == 1
           else f"Deliver {len(new)} cards, No. {new[0]['no']:03d} to No. {new[-1]['no']:03d}")
    git(out, "-c", "user.name=github-actions[bot]",
        "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com", "commit", "-q", "-m", msg)
    git(out, "push", "-q", "origin", f"HEAD:{BRANCH}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="checkout of the cards branch")
    ap.add_argument("--dry-run", metavar="ISSUES_JSON", help="fake issues; no network, no git")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    today = dt.datetime.now(dt.timezone.utc).date()

    if args.dry_run:
        with open(args.dry_run, encoding="utf-8") as fh:
            issues = json.load(fh)
        replies, new = issue_cards(args.out, issues, today, lambda uid, size: b"")
        for number, body in replies:
            print(f"--- reply to #{number}\n{body}")
        print(f"{len(new)} new card(s)")
        return

    issues = open_pull_issues()
    if not issues:
        print("no open pull issues")
        return
    replies, new = issue_cards(args.out, issues, today, fetch_avatar)
    if new:
        publish(args.out, new)  # the card must be live before the reply links to it
    for number, body in replies:
        api("POST", f"/repos/{REPO}/issues/{number}/comments", {"body": body})
        api("POST", f"/repos/{REPO}/issues/{number}/labels", {"labels": [LABEL]})
        api("PATCH", f"/repos/{REPO}/issues/{number}", {"state": "closed", "state_reason": "completed"})
        print(f"replied to #{number}")


if __name__ == "__main__":
    sys.exit(main())
