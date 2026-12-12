# Delivery

The bot behind the card drop on my profile.

There are two ways to get a card:

- **Open a [Pull a card](https://github.com/FathiGhanem/FathiGhanem/issues/new?template=pull-a-card.md) issue.** The bot replies with your card within a minute and closes the issue.
- **Follow me.** GitHub has no event for follows, so the bot checks once an hour and your card shows up on the wall.

[`deliver-cards.yml`](../.github/workflows/deliver-cards.yml) runs `deliver.py` on a GitHub-hosted runner, on new issues and every hour. `deliver.py` rolls your rarity from your account id, renders your card, commits it to the [`cards`](https://github.com/FathiGhanem/FathiGhanem/tree/cards) branch and rebuilds the wall. Unfollowing later does not take the card back.

It reads only logins, ids and account types. Issue titles are matched against a pattern; bodies are never read.

Odds: common 55%, rare 30%, epic 12%, legendary 3%. The roll is fixed per account, so there are no rerolls.

<p align="center">
<img src="samples/common.svg" width="49%" alt="Sample common card"> <img src="samples/rare.svg" width="49%" alt="Sample rare card">
<img src="samples/epic.svg" width="49%" alt="Sample epic card"> <img src="samples/legendary.svg" width="49%" alt="Sample legendary card">
</p>

| File | What it does |
| --- | --- |
| `card.py` | The animated card, pure SVG + CSS so it plays inside GitHub's `<img>`. Also rebuilds `assets/card.svg`. |
| `qr.py` | A small QR code encoder. |
| `wall.py` | The card drop image in the README. |
| `deliver.py` | The bot. |

Standard library only. Tests: `python -m unittest discover -s delivery`. Samples: `python delivery/card.py --samples delivery/samples`.
