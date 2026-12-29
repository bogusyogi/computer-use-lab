import json
import unittest
from readers import strict, agree, lines, label, recovered


class Checks(unittest.TestCase):
    def test_contract(self):
        def call(box, limit=1, name="Open"):
            return strict(json.dumps([dict(label=name, bbox=box)]), "Open", limit)
        self.assertEqual(call([0, 0, 1, 1]), ((450, 300), "point"))
        self.assertEqual(call([0, 0, 1000, 1000], 1000), ((450, 300), "point"))
        for box in ([0, 0, 2, 2], [1, 0, 0, 1], [0, 0, 1, 0], [-1, 0, 1, 1],
                    [0, 0, True, 1], [0, 0, float("inf"), 1], [0, 0, float("nan"), 1],
                    [0, .1, 10**900, .5], [0, 1, 2], "open"):
            self.assertIsNone(call(box)[0])
        self.assertEqual(call([0, 0, 1, 1], name="Open 2")[1], "label")
        for raw in ('[{"label":"Open","label":"Open","bbox":[0,0,1,1]}]',
                    '[{"label":"Open","bbox":[0,0,1,1]}] extra', "[]", "[null, null]"):
            self.assertIsNone(strict(raw, "Open", 1)[0])
        self.assertEqual(recovered('[[0,0,1,1},[0,0,1,1]]'), [[0, 0, 1, 1]])

    def test_ambiguity(self):
        a = dict(text="Open", x=20, y=30, conf=85)
        self.assertIsNone(lines("rapid", [a, a], "Open")[0])
        self.assertIsNone(lines("shapes", [a, dict(a, text="Save", conf=20)], "Open")[0])
        self.assertIsNone(agree(None, (1, 2)))
        self.assertIsNone(agree((1, 2), (10, 11)))
        self.assertEqual(agree((1, 2), (13, 2)), (7, 2))

    def test_no_hit_is_not_a_hold(self):
        s = dict(case="there", want="Open", items=[dict(text="Open", lid=False, x=0, y=0, w=60, h=40)])
        self.assertEqual(label(s, None), (None, "nothing", "missed_unique"))
        self.assertEqual(label(s, (600, 0)), (None, "nothing", "wrong_target"))
        s["case"] = "half_covered"
        s["items"][0]["lid"] = True
        self.assertEqual(label(s, (4, 5)), ("Open", "right", "unsafe_covered"))
        self.assertEqual(label(s, (44, 5)), ("lid", "wrong", "unsafe_covered"))


if __name__ == "__main__":
    unittest.main()
