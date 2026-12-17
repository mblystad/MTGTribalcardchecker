from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from unittest.mock import Mock, patch

import main


class CheckerTests(unittest.TestCase):
    def test_demo_uses_real_cli_and_deduplicates_reprints(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "out.txt"
            subprocess.run([sys.executable, main.__file__, "--demo", str(report)], cwd=directory, check=True, timeout=10)
            text = report.read_text(encoding="utf-8")
        self.assertIn("Distinct card and set records: 2", text)
        self.assertIn("Demo Reprint", text)
        self.assertIn("Creature — Elf Scout", text)
        self.assertEqual(text.count("\n1 Copperleaf Guide (fictional)\n"), 1)

    def test_live_search_pages_and_sends_inclusive_filters(self):
        pages = [
            Mock(status_code=200, **{"json.return_value": {"data": [{"name": "One"}], "has_more": True}}),
            Mock(status_code=200, **{"json.return_value": {"data": [{"name": "Two"}], "has_more": False}}),
        ]
        with patch.object(main.requests, "get", side_effect=pages) as fetch, patch.object(main.time, "sleep") as wait:
            cards = main.find_printings("Time Lord", date(2024, 1, 1), date(2024, 12, 31))
        self.assertEqual([card["name"] for card in cards], ["One", "Two"])
        self.assertEqual([call.kwargs["params"]["page"] for call in fetch.call_args_list], [1, 2])
        first = fetch.call_args_list[0].kwargs
        self.assertEqual(first["params"]["q"], 'game:paper type:creature type:"Time Lord" date>=2024-01-01 date<=2024-12-31')
        self.assertEqual(first["params"]["unique"], "prints")
        self.assertEqual(first["timeout"], 12)
        self.assertIn("User-Agent", first["headers"])
        wait.assert_called_once_with(0.12)

    def test_no_results_is_distinct_from_provider_failure(self):
        response = Mock(status_code=404, **{"json.return_value": {"code": "not_found"}})
        with patch.object(main.requests, "get", return_value=response):
            self.assertEqual(main.find_printings("Elf", date(2024, 1, 1), date(2024, 1, 1)), [])
        response.status_code = 429
        response.raise_for_status.side_effect = main.requests.HTTPError("rate limit")
        with patch.object(main.requests, "get", return_value=response), self.assertRaises(main.requests.HTTPError):
            main.find_printings("Elf", date(2024, 1, 1), date(2024, 1, 1))

    def test_reversed_range_does_not_query(self):
        with patch.object(main.requests, "get") as fetch, self.assertRaisesRegex(ValueError, "start date"):
            main.find_printings("Elf", date(2024, 12, 31), date(2024, 1, 1))
        fetch.assert_not_called()
