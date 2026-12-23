"""python3 -m unittest test_calendars (depuis ce dossier). Aucun accès réseau."""
import copy, datetime, pathlib, unittest

import calendars as tool

BUNDLE = pathlib.Path(__file__).resolve().parent / "site/calendars.json"


def school(name, start, end, places=(), groups=(), comment=None):
    item = {"name": [{"language": "EN", "text": name}], "startDate": start, "endDate": end,
            "subdivisions": [{"code": place} for place in places], "groups": [{"code": group} for group in groups]}
    if comment:
        item["comment"] = [{"language": "DE", "text": comment}]
    return item


def region(**changes):
    value = {"code": "CH-XX", "source": "official", "names": {l: "X" for l in tool.LANGUAGES}, "local": [], "missing": [], "indicative": False,
             "periods": [["autumn", "2026-10-10", "2026-10-25"], ["christmas", "2026-12-24", "2027-01-10"],
                         ["summer", "2027-07-03", "2027-08-22"]],
             "days": [[f"2027-0{month}-01", "x", 0] for month in range(1, 8)]}
    return {**value, **changes}


def bundle(*regions):
    return {"schema": tool.SCHEMA, "sources": [{"id": "official"}], "names": {"x": {}}, "regions": list(regions), "postcodes": []}


class Sources(unittest.TestCase):
    def test_afternoon_only_and_country_without_list(self):
        rows = [{"region": "IS", "date": "2027-12-24", "name": "christmas_eve", "part": "pm"},
                {"region": "IS", "date": "2027-12-25", "name": "christmas", "part": ""}]
        names = {"Christmas": "christmas", "Christmas Eve": "christmas_eve"}
        self.assertEqual(tool.manual_days(rows, ["IS"], names), [["2027-12-24", "christmas_eve", 1], ["2027-12-25", "christmas", 0]])
        self.assertEqual(tool.manual_days(rows, [], names), [])

    def test_manual_days_of_an_island_count_for_part_of_the_region(self):
        rows = [{"region": "ES", "date": "2027-01-01", "name": "new_year"}, {"region": "ES-CN", "date": "2027-03-25", "name": "Jueves Santo"},
                {"region": "ES-CN-TENERIFE", "date": "2027-02-02", "name": "Fiesta insular"}, {"region": "ES-AN", "date": "2027-03-01", "name": "x"}]
        names = {"Jueves Santo": "maundy_thursday", "Fiesta insular": "island_es", "New Year's Day": "new_year"}
        self.assertEqual(tool.manual_days(rows, ["ES", "ES-CN"], names), [
            ["2027-01-01", "new_year", 0], ["2027-02-02", "island_es", 2], ["2027-03-25", "maundy_thursday", 0]])

    def test_french_return_day_is_not_a_holiday(self):
        rows = [{"zones": "Zone A", "population": "-", "description": "Vacances de Noël",
                 "start_date": "2026-12-18T23:00:00+00:00", "end_date": "2027-01-03T23:00:00+00:00"},
                {"zones": "Zone A", "population": "-", "description": "Pont de l'Ascension",
                 "start_date": "2027-05-06T22:00:00+00:00", "end_date": "2027-05-06T22:00:00+00:00"},
                {"zones": "Zone A", "population": "Enseignants", "description": "Vacances d'Été",
                 "start_date": "2027-07-02T22:00:00+00:00", "end_date": "2027-08-30T22:00:00+00:00"},
                {"zones": "Zone A", "population": "-", "description": "Début des Vacances d'Été",
                 "start_date": "2028-07-03T22:00:00+00:00", "end_date": "2028-07-03T22:00:00+00:00"}]
        self.assertEqual(tool.french_periods(rows, "Zone A"), [
            ("christmas", "2026-12-19", "2027-01-03"), ("ascension", "2027-05-07", "2027-05-07")])

    def test_only_compulsory_school_and_the_right_variant(self):
        rows = [school("Summer holidays", "2027-07-05", "2027-08-14", ["DE-MV"], ["DE-MV-ABS"]),
                school("Summer holidays", "2027-07-12", "2027-08-28", ["DE-MV"], ["DE-MV-BBS"])]
        self.assertEqual(tool.open_periods(rows, "DE-MV"), [("summer", "2027-07-05", "2027-08-14")])
        rows = [school("Autumn Holidays", "2027-10-11", "2027-10-23", ["DE-SH"]),
                school("Autumn Holidays", "2027-10-04", "2027-10-23", ["DE-SH"], comment="Inseln Sylt"),
                school("Easter Holidays", "2027-03-30", "2027-04-10", ["DE-SH"])]
        self.assertEqual(len(tool.open_periods(rows, "DE-SH")), 2)
        self.assertEqual(tool.open_periods(rows, "DE-SH;variant=Inseln"), [
            ("autumn", "2027-10-04", "2027-10-23"), ("easter", "2027-03-30", "2027-04-10")])

    def test_unknown_name_stops_everything(self):
        with self.assertRaises(tool.Invalid):
            tool.kind_of("Mystery")

    def test_public_day_of_a_part_of_the_region(self):
        rows = [dict(school("Corpus Christi", "2027-05-27", "2027-05-27", places), type="Public", temporalScope="FullDay")
                for places in (["CH-AG-BG"], ["CH-LU"])]
        names = {"Corpus Christi": "corpus_christi"}
        self.assertEqual(tool.public_days(rows, ["CH-AG"], names, "CH", {}), [["2027-05-27", "corpus_christi", 2]])
        self.assertEqual(tool.public_days(rows, ["CH-LU"], names, "CH", {}), [["2027-05-27", "corpus_christi", 0]])

    def test_correction_moves_the_day(self):
        rows = [dict(school("Fast Monday", "2026-09-20", "2026-09-20", ["CH-VD"]), type="Public", temporalScope="FullDay")]
        fixed = {("CH", "Fast Monday", "2026-09-20"): "2026-09-21"}
        self.assertEqual(tool.public_days(rows, ["CH-VD"], {"Fast Monday": "m"}, "CH", fixed), [["2026-09-21", "m", 0]])


class Checks(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(tool.check(bundle(region())), [])

    def test_missing_summer_is_refused_unless_declared(self):
        periods = region()["periods"][:2]
        self.assertTrue(tool.check(bundle(region(periods=periods))))
        self.assertEqual(tool.check(bundle(region(periods=periods, missing=["summer"]))), [])

    def test_other_hemisphere_and_orthodox_christmas(self):
        # Chili : année de mars à décembre, pas de Noël ni d'été au milieu de l'année.
        chile = region(code="CL-VS", periods=[["winter", "2027-07-05", "2027-07-16"]])
        self.assertEqual(tool.check(bundle(chile)), [])
        self.assertTrue(tool.check(bundle(region(code="CL-VS", periods=[]))))
        bogota = region(code="CO-DC", periods=[["christmas", "2027-11-29", "2028-01-10"]])
        self.assertEqual(tool.check(bundle(bogota)), [])
        serbia = region(code="RS", periods=[["christmas", "2026-12-31", "2027-01-15"], ["summer", "2027-06-14", "2027-08-31"]])
        self.assertEqual(tool.check(bundle(serbia)), [])
        early = region(code="RS", periods=[["christmas", "2026-12-20", "2027-01-05"], ["summer", "2027-06-14", "2027-08-31"]])
        self.assertTrue(tool.check(bundle(early)))
        self.assertTrue(tool.check(bundle(region(source="nowhere"))))

    def test_overlap_length_and_christmas(self):
        base = region()["periods"]
        for wrong in (["spring", "2027-07-01", "2027-07-10"], ["spring", "2027-04-10", "2027-04-01"],
                      ["christmas", "2027-03-01", "2027-03-10"]):
            periods = sorted(base + [wrong], key=lambda p: p[1])
            self.assertTrue(tool.check(bundle(region(periods=periods))), wrong)

    def test_source_that_empties_is_refused(self):
        today, old = datetime.date(2026, 9, 1), bundle(region())
        self.assertEqual(tool.regressions(old, copy.deepcopy(old), today), [])
        self.assertTrue(tool.regressions(old, bundle(region(periods=[])), today))
        self.assertTrue(tool.regressions(old, bundle(), today))

    def test_published_file(self):
        data = tool.json.loads(BUNDLE.read_text(encoding="utf-8"))
        self.assertEqual(tool.check(data), [])
        self.assertEqual(tool.text(data), BUNDLE.read_text(encoding="utf-8"))
        self.assertEqual({region["code"][:2] for region in data["regions"]}, set(tool.COUNTRIES + tool.MANUAL_COUNTRIES))

    def test_postcode_ranges(self):
        self.assertEqual(tool.ranges({"1000": {"A"}, "1005": {"A"}, "1006": {"B", "A"}}),
                         [["1000", "1005", ["A"]], ["1006", "1006", ["A", "B"]]])


if __name__ == "__main__":
    unittest.main()
