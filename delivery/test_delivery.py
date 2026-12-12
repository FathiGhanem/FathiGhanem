import datetime as dt
import json
import os
import tempfile
import unittest
import xml.dom.minidom

import card
import deliver
import qr
import wall


class QrTest(unittest.TestCase):
    def test_reed_solomon_matches_the_spec_example(self):
        data = [32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17]
        self.assertEqual(qr.rs_remainder(data, 10), [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])

    def test_format_bits(self):
        self.assertEqual(format(qr.format_bits("M", 0), "015b"), "101010000010010")
        self.assertEqual(format(qr.format_bits("L", 0), "015b"), "111011111000100")

    def test_store_url_fits_version_2(self):
        m = qr.encode(card.STORE_URL, "Q")
        self.assertEqual(len(m), 25)
        for r, c in ((0, 0), (0, 24), (24, 0)):  # finder pattern corners are dark
            self.assertTrue(m[r][c])
        self.assertTrue(m[25 - 8][8])  # the dark module


class CardTest(unittest.TestCase):
    def test_ean13_check_digit(self):
        self.assertEqual(card.ean13("625000000001")[0], "6250000000010")
        self.assertEqual(card.ean13("625000000002")[0], "6250000000027")

    def test_owner_code_colours(self):
        runs = dict((t, c) for t, c in card.tokens("if paid { deliver(code) }") if t.strip())
        self.assertEqual(runs["if"], card.PURPLE)
        self.assertEqual(runs["deliver"], card.CYAN)
        self.assertEqual(runs["code"], card.AMBER)
        self.assertEqual(runs["paid"], card.TEXT)

    def test_roll_is_fixed_per_account_and_odds_are_sane(self):
        self.assertEqual(card.roll(583231), card.roll(583231))
        counts = {r: 0 for r in card.RARITIES}
        for uid in range(20000):
            counts[card.roll(uid)[0]] += 1
        self.assertTrue(400 <= counts["LEGENDARY"] <= 800, counts)
        self.assertTrue(10000 <= counts["COMMON"] <= 12000, counts)

    def test_every_code_line_fits_the_panel(self):
        for code in card.CODES:
            size = min(31.0, (card.PW - 40) / (0.6 * len(code)))
            self.assertGreaterEqual(size, 24, code)

    def test_cards_are_valid_svg(self):
        xml.dom.minidom.parseString(card.render(card.owner_card()))
        for i, rarity in enumerate(card.RARITIES):
            c = card.visitor_card("some-user-" + str(i), 1000 + i, 2 + i, issued=dt.date(2026, 12, 12))
            c.rarity = rarity
            xml.dom.minidom.parseString(card.render(c))


class DeliverTest(unittest.TestCase):
    def issue(self, number, login, uid, kind="User", labels=("pull-card",)):
        return {"number": number, "title": "x", "labels": [{"name": n} for n in labels],
                "user": {"login": login, "id": uid, "type": kind}}

    def test_one_card_per_account_numbers_and_wall(self):
        with tempfile.TemporaryDirectory() as out:
            today = dt.date(2026, 12, 12)
            no_avatar = lambda uid, size: b""  # noqa: E731
            replies, new = deliver.issue_cards(out, [self.issue(3, "octocat", 583231)], today, no_avatar)
            self.assertEqual([e["no"] for e in new], [2])
            self.assertIn("Delivered, @octocat", replies[0][1])
            self.assertTrue(os.path.exists(os.path.join(out, "cards/002-octocat.svg")))

            replies, new = deliver.issue_cards(out, [self.issue(4, "octocat", 583231),
                                                     self.issue(5, "torvalds", 1024025),
                                                     self.issue(6, "some-bot", 1, kind="Bot"),
                                                     self.issue(7, "bad login!", 2)], today, no_avatar)
            self.assertEqual([e["no"] for e in new], [3])
            bodies = dict(replies)
            self.assertIn("already have card No. 002", bodies[4])
            self.assertEqual(bodies[6], deliver.NOT_A_PERSON)
            self.assertEqual(bodies[7], deliver.NOT_A_PERSON)

            with open(os.path.join(out, "cards.json"), encoding="utf-8") as fh:
                reg = json.load(fh)
            self.assertEqual([c["login"] for c in reg["cards"]], ["octocat", "torvalds"])
            xml.dom.minidom.parse(os.path.join(out, "wall.svg"))

    def test_followers_get_cards_without_replies(self):
        with tempfile.TemporaryDirectory() as out:
            today = dt.date(2026, 12, 12)
            no_avatar = lambda uid, size: b""  # noqa: E731
            user = lambda login, uid, kind="User": {"login": login, "id": uid, "type": kind}  # noqa: E731
            follows = [user("octocat", 583231), user("torvalds", 1024025), user("a-bot", 9, "Bot")]
            replies, new = deliver.issue_cards(out, [self.issue(3, "octocat", 583231)], today, no_avatar, follows)
            self.assertEqual([(e["login"], e["no"]) for e in new], [("octocat", 2), ("torvalds", 3)])
            self.assertEqual([n for n, _ in replies], [3])
            self.assertEqual(new[0]["issue"], 3)
            self.assertEqual(new[1]["via"], "follow")

            replies, new = deliver.issue_cards(out, [], today, no_avatar, follows)
            self.assertEqual((replies, new), ([], []))

    def test_title_match_only_counts_pull_issues(self):
        self.assertTrue(deliver.TITLE.search("🎴 Pull my card"))
        self.assertFalse(deliver.TITLE.search("Typo in README"))

    def test_empty_wall(self):
        xml.dom.minidom.parseString(wall.render_wall([], {}))


if __name__ == "__main__":
    unittest.main()
