import unittest

from . import columbia_years as m


class Grades(unittest.TestCase):
    def test_counts(self):
        rows = list(m.rows())
        self.assertEqual(len(rows), 18)
        self.assertEqual(len(list(m.progress_rows())), 18)
        self.assertEqual(len({(r["program"], r["year_label"]) for r in rows}), 18)
        self.assertEqual([r["reported_total"] for r in rows if r["year_label"] == "2023"],
                         [151, 205, 38])
        self.assertTrue(all(r["first_year"] is None for r in rows))
        self.assertEqual([r["key"] for r in rows if r["semester"]], ["bme"])

    def test_parser(self):
        table = m.read(m.FILE)["tables"]["eee"]
        lines = [" | 2018 | 2019 | 2020 | 2021 | 2022 | 2023",
                 "--- | --- | --- | --- | --- | --- | ---"]
        for field in (*m.LEVELS, "total"):
            lines.append(field.upper() + "S | " + " | ".join(map(str, table[field])))
        sample = "\n".join(lines)
        self.assertEqual(m.parse_index(sample), table)
        for corrupt in (sample.replace("2018", "2019"), sample.replace("12", "TBD"),
                        sample.replace("JUNIORS", "GRADUATES"), sample+"\n"+sample):
            with self.assertRaises(ValueError):
                m.parse_index(corrupt)

    def test_balanced_but_changed(self):
        tables = m.read(m.FILE)["tables"]
        tables["me"]["junior"][0] -= 1
        tables["me"]["senior"][0] += 1
        with self.assertRaisesRegex(ValueError, "independent transcription"):
            m.validate(m.make(tables))
