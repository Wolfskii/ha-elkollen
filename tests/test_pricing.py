"""Pricing maths, checked against the numbers on goteborgenergi.se (Dec 2026 comparison).

The package __init__ imports Home Assistant, so const.py and pricing.py are loaded directly.
"""
import importlib.util
import pathlib
import sys
import types
import unittest

PKG = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "el_kontrollen"
pkg = types.ModuleType("ge_pkg")
pkg.__path__ = [str(PKG)]
sys.modules["ge_pkg"] = pkg
for name in ("const", "pricing", "places"):
    spec = importlib.util.spec_from_file_location(f"ge_pkg.{name}", PKG / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"ge_pkg.{name}"] = mod
    spec.loader.exec_module(mod)
pricing = sys.modules["ge_pkg.pricing"]
places = sys.modules["ge_pkg.places"]

OCT_AVG = 82.05  # öre/kWh SE3 mean for October 2026, excl. VAT (what the site's estimate used)


class Pricing(unittest.TestCase):
    def test_site_estimates(self):
        o = {}
        self.assertAlmostEqual(pricing.rorligt(OCT_AVG, o), 122.13, delta=0.05)
        self.assertAlmostEqual(pricing.kvartspris(OCT_AVG, o), 116.18, delta=0.05)
        self.assertAlmostEqual(pricing.mix(OCT_AVG, o), 136.81, delta=0.05)

    def test_fixed(self):
        self.assertEqual(pricing.contract_price("fast_1y", None, None, {}), 151.50)
        self.assertEqual(pricing.contract_price("vintersakra_3m", None, None, {}), 215.63)
        self.assertEqual(pricing.contract_price("vintersakra_6m", None, None, {}), 172.63)

    def test_missing_inputs(self):
        self.assertIsNone(pricing.contract_price("kvartspris", None, 80, {}))
        self.assertIsNone(pricing.contract_price("rorligt", 80, None, {}))

    def test_overrides(self):
        self.assertAlmostEqual(pricing.rorligt(100, {"markup_rorligt": 20}), 150.0)

    def test_display(self):
        self.assertEqual(pricing.display(125.0, True, "ore"), 125.0)
        self.assertEqual(pricing.display(125.0, False, "ore"), 100.0)
        self.assertEqual(pricing.display(125.0, True, "sek"), 1.25)
        self.assertEqual(pricing.spot_display(80.0, True, "ore"), 100.0)
        self.assertIsNone(pricing.display(None, True, "ore"))


class Extras(unittest.TestCase):
    def test_grid_presets_and_tax(self):
        self.assertEqual(pricing.grid({"grid_preset": "goteborg_apartment"}), (37.5, 132.5))
        self.assertEqual(pricing.grid({"grid_preset": "goteborg_house"}), (23.0, 205.0))
        self.assertEqual(pricing.grid({"grid_preset": "none", "grid_fee_ore": 30, "grid_fee_monthly": 100}), (30.0, 100.0))
        self.assertEqual(pricing.grid_and_tax({"grid_preset": "goteborg_apartment"}), 37.5 + 45.0)

    def test_all_in(self):
        o = {"grid_preset": "goteborg_apartment", "energy_tax": 45.0}
        self.assertAlmostEqual(pricing.all_in(122.13, o), 122.13 + 82.5)
        self.assertIsNone(pricing.all_in(None, o))
        self.assertEqual(pricing.monthly_fees({"grid_preset": "goteborg_apartment", "contract_fee_monthly": 39}), {"contract": 39.0, "grid": 132.5})


class Levels(unittest.TestCase):
    def test_default_levels(self):
        lv = pricing.level
        self.assertEqual([lv(v, {}) for v in (10, 75, 76, 150, 151, 250, 251, 900)],
                         ["cheap", "cheap", "normal", "normal", "expensive", "expensive", "very_expensive", "very_expensive"])
        self.assertIsNone(lv(None, {}))

    def test_custom_levels(self):
        o = {"level_cheap": 50, "level_normal": 100, "level_expensive": 150}
        self.assertEqual([pricing.level(v, o) for v in (49, 99, 149, 151)], ["cheap", "normal", "expensive", "very_expensive"])


class Places(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = places.load_places()

    def test_all_municipalities(self):
        self.assertEqual(len(self.data), 290)
        self.assertTrue(all(p["a"] and set(p["a"]) <= {"SE1", "SE2", "SE3", "SE4"} for p in self.data))

    def test_search_ignores_case_and_accents(self):
        for q in ("Göteborg", "goteborg", "GÖTEBORG", " goteborg "):
            hits = places.search_places(self.data, q)
            self.assertEqual([(p["n"], p["a"]) for p in hits], [("Göteborg", ["SE3"])])
        self.assertEqual(places.search_places(self.data, "malmo")[0]["a"], ["SE4"])
        self.assertEqual(places.search_places(self.data, "kiruna")[0]["a"], ["SE1"])

    def test_municipality_in_two_areas(self):
        self.assertEqual(places.search_places(self.data, "Skellefteå")[0]["a"], ["SE1", "SE2"])

    def test_partial_and_empty(self):
        self.assertGreater(len(places.search_places(self.data, "mal")), 1)
        self.assertEqual(places.search_places(self.data, "qqqq"), [])
        self.assertEqual(places.search_places(self.data, "  "), [])


if __name__ == "__main__":
    unittest.main()
