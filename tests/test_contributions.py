"""Public-calendar parsing, failure recovery, and generated SVG checks."""
import contextlib
from copy import deepcopy
from datetime import date, timedelta
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import github_contributions as contributions
import build_site as site


class ContributionTests(unittest.TestCase):
    def sample(self):
        start = date(2025, 9, 7)
        return {
            "username": contributions.USERNAME,
            "source": contributions.SOURCE,
            "updated_at": "2026-09-06T16:14:06+00:00",
            "days": [{"date": (start + timedelta(days=i)).isoformat(), "count": 0, "level": 0}
                     for i in range(365)],
        }

    def test_public_html_tooltips_are_matched_to_cells(self):
        parser = contributions.CalendarParser()
        parser.feed('''<td class="ContributionCalendar-day" id="day-2" data-date="2026-09-06" data-level="4"></td>
<td class="ContributionCalendar-day" id="day-1" data-date="2026-09-05" data-level="0"></td>
<td class="ContributionCalendar-day"></td>
<tool-tip for="day-1">No contributions on September 5th.</tool-tip>
<tool-tip for="day-2">1,234 contributions on September 6th.</tool-tip>''')
        self.assertEqual(parser.days(), [
            {"date": "2026-09-05", "level": 0, "count": 0},
            {"date": "2026-09-06", "level": 4, "count": 1234},
        ])

    def test_missing_count_is_not_invented_as_zero(self):
        parser = contributions.CalendarParser()
        parser.feed('<td class="ContributionCalendar-day" id="day" data-date="2026-09-06" data-level="0"></td>')
        with self.assertRaises(ValueError):
            parser.days()

    def test_incomplete_or_invalid_data_is_rejected(self):
        snapshot = self.sample()
        self.assertEqual(contributions.validate_snapshot(snapshot), snapshot)
        invalid_cases = []
        missing = deepcopy(snapshot)
        missing["days"].pop(100)
        invalid_cases.append(missing)
        wrong_level = deepcopy(snapshot)
        wrong_level["days"][0]["level"] = 4
        invalid_cases.append(wrong_level)
        empty = deepcopy(snapshot)
        empty["days"] = []
        invalid_cases.append(empty)
        wrong_source = deepcopy(snapshot)
        wrong_source["source"] = "https://example.com"
        invalid_cases.append(wrong_source)
        for invalid in invalid_cases:
            with self.assertRaises(ValueError):
                contributions.validate_snapshot(invalid)

    def test_snapshot_serialization_round_trip(self):
        sample = self.sample()
        self.assertEqual(json.loads(contributions.snapshot_json(sample)), sample)

    def test_network_failure_keeps_cached_data_unchanged(self):
        with tempfile.TemporaryDirectory(prefix="berry-calendar-test-") as directory:
            path = Path(directory) / "calendar.json"
            original = contributions.snapshot_json(self.sample())
            path.write_text(original, encoding="utf-8")
            with patch.object(contributions, "SNAPSHOT_PATH", path), \
                 patch.object(contributions, "fetch_snapshot", side_effect=OSError("GitHub unavailable")), \
                 patch.object(sys, "argv", ["github_contributions.py"]), \
                 contextlib.redirect_stderr(io.StringIO()) as warnings:
                contributions.main()
            self.assertEqual(path.read_text(encoding="utf-8"), original)
            self.assertIn("retaining snapshot", warnings.getvalue())

    def test_svg_contains_real_dates_levels_and_accessible_summary(self):
        snapshot = contributions.load_snapshot()
        total = sum(day["count"] for day in snapshot["days"])
        for locale in site.LOCALE_CODES:
            result = site.render_contributions(locale)
            t = site.T[locale]["github"]["heatmap"]
            self.assertEqual(result.count('class="github-activity__day"'), len(snapshot["days"]))
            self.assertIn(t["summary"].format(total=f"{total:,}"), result)
            self.assertIn(t["heading"], result)
            self.assertIn('role="img" aria-labelledby="github-chart-title github-chart-desc"', result)
            self.assertIn('tabindex="0" role="region"', result)
            for day in snapshot["days"]:
                self.assertIn(f'data-date="{day["date"]}" data-level="{day["level"]}" data-count="{day["count"]}"', result)
            self.assertNotIn("<iframe", result)
            self.assertNotIn("<img", result)
            points = re.findall(r'data-date="([\d-]+)" data-level="\d" data-count="\d+" x="(\d+)" y="(\d+)"', result)
            self.assertEqual(len(points), len(snapshot["days"]))
            for iso_date, x, y in points:
                weekday = (date.fromisoformat(iso_date).weekday() + 1) % 7
                self.assertEqual(int(y), site.HEAT_Y0 + weekday * site.HEAT_PITCH)
                self.assertGreaterEqual(int(x), site.HEAT_X0)
            self.assertIn(f'x="{site.HEAT_X0}" y="{site.HEAT_Y0}" width="{site.HEAT_CELL}" height="{site.HEAT_CELL}"', result)
            self.assertNotIn('rx="', result)
            self.assertIn('data-heatmap data-day-template="', result)
            self.assertIn('class="github-activity__tooltip"', result)
            self.assertEqual(result.count('data-month="'), 13)
            self.assertIn(f'data-month="0" data-total="{total}"', result)
            months = result.count('data-month="') - 1
            self.assertEqual(months, 12)
            self.assertIn(t["keys"], result)
            self.assertIn(site.esc(t["allYear"]), result)
            payload = json.loads(re.search(r'id="heatmap-data">(.*?)</script>', result, re.S).group(1))
            peak = max(snapshot["days"], key=lambda d: d["count"])
            self.assertEqual(payload["peak"], {"date": peak["date"], "count": peak["count"]})
            self.assertEqual(payload["activeDays"], sum(1 for d in snapshot["days"] if d["count"] > 0))
            self.assertEqual(payload["total"], total)
            self.assertEqual(payload["peakLabel"], site.T[locale]["github"]["peakValue"].format(date=peak["date"], count=peak["count"]))


if __name__ == "__main__":
    unittest.main()
