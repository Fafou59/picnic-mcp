"""French pack sizes, the leftover limit and the organic filter."""

import unittest

from picnic_mcp import finder


def product(name, size, price):
    return {"id": name + size, "name": name, "unit_quantity": size, "price_cents": price}


class FrenchSizes(unittest.TestCase):
    def test_sizes(self):
        for text, expected in {
            "60 cl": (600, "ml", False),
            "3 x 20 cl": (600, "ml", False),
            "1,5 L": (1500, "ml", False),
            "1 Kg": (1000, "g", False),
            "2x 130 g": (260, "g", False),
            "6 pièces": (6, "piece", False),
            "12 rouleaux": (12, "piece", False),
            "3 bulbes": (3, "piece", False),
            "1 pièce 220-300 g/pc.": (260, "g", True),
            "2 pièce 12-14 cm/pc": (2, "piece", False),
            "Env. 150 g/pièce": (150, "g", True),
        }.items():
            amount, unit, approximate = finder.parse_pack(text)
            self.assertAlmostEqual(amount, expected[0], msg=text)
            self.assertEqual((unit, approximate), expected[1:], text)

    def test_a_piece_with_a_weight_covers_both_kinds_of_amount(self):
        avocado = [product("Avocat", "1 pièce 220-300 g/pc.", 199)]
        self.assertEqual(finder.find(avocado, "avocat", amount=2)["best"]["total_cents"], 398)
        self.assertEqual(finder.find(avocado, "avocat", amount="500 g")["best"]["packs"], 2)

    def test_amounts(self):
        self.assertEqual(finder.parse_amount("20 cl"), (200, "ml"))
        self.assertEqual(finder.parse_amount("2 pièces"), (2, "piece"))


class LeftoverLimit(unittest.TestCase):
    CHICKPEAS = [product("pois chiches", "530 g", 129), product("pois chiches", "265 g", 69)]

    def pick(self, amount, percent=50, products=None):
        return finder.find(products or self.CHICKPEAS, "pois chiches", "best_value", amount, max_leftover_percent=percent)

    def test_without_a_limit_the_unit_price_wins(self):
        self.assertEqual(self.pick("250 g", None)["best"]["pack_size"], "530 g")

    def test_the_limit_picks_the_lowest_total_within_it(self):
        out = self.pick("250 g")
        self.assertEqual(out["best"]["pack_size"], "265 g")
        self.assertEqual(out["alternatives"][0]["pack_size"], "530 g")
        self.assertTrue(out["notes"])

    def test_exactly_at_the_limit_is_allowed(self):
        self.assertEqual(self.pick("100 g", products=[product("pois chiches", "150 g", 50), product("pois chiches", "100 g", 40)])["best"]["pack_size"], "150 g")

    def test_when_every_pack_is_too_big_the_lowest_total_wins(self):
        out = self.pick("50 g")
        self.assertEqual(out["best"]["pack_size"], "265 g")
        self.assertIn("no pack", out["notes"][0])

    def test_a_smaller_pack_never_costs_more_than_the_first_choice(self):
        products = [product("pois chiches", "1 Kg", 129), product("pois chiches", "2 x 200 g", 189)]
        self.assertEqual(self.pick("400 g", products=products)["best"]["pack_size"], "1 Kg")


class AvoidOrganic(unittest.TestCase):
    def test_organic_is_left_out_unless_alone(self):
        bio, plain = product("crème bio", "25 cl", 100), product("crème", "25 cl", 150)
        self.assertEqual(finder.find([bio, plain], "crème", avoid_organic=True)["best"]["name"], "crème")
        alone = finder.find([bio], "crème", avoid_organic=True)
        self.assertEqual(alone["best"]["name"], "crème bio")
        self.assertIn("only organic products found", alone["notes"])


if __name__ == "__main__":
    unittest.main()
