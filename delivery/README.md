# Delivery

The bot behind the card drop on my profile.

1. You open a [Pull a card](https://github.com/FathiGhanem/FathiGhanem/issues/new?template=pull-a-card.md) issue.
2. [`deliver-cards.yml`](../.github/workflows/deliver-cards.yml) runs `deliver.py` on a GitHub-hosted runner.
3. `deliver.py` rolls your rarity from your account id, renders your card, commits it to the [`cards`](https://github.com/FathiGhanem/FathiGhanem/tree/cards) branch, rebuilds the wall, replies with your card and closes the issue.

It reads only the issue author's login and id. Titles and bodies are never used.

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
