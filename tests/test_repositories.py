import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import github_repositories as repos


def sample(i):
    return {"name": str(i), "html_url": f"{repos.PROFILE}/{i}",
            "private": False, "archived": False, "fork": i == 0}


class RepositoryTests(unittest.TestCase):
    def test_combines_pages_and_keeps_fork_flags(self):
        pages = [[sample(i) for i in range(100)], [sample(100)]]
        with patch.object(repos, "fetch_page", side_effect=pages) as fetch:
            rows = repos.fetch_repositories()
        self.assertEqual(len(rows), 101)
        self.assertTrue(rows[0]["isFork"])
        self.assertEqual(rows[-1]["url"], f"{repos.PROFILE}/100")
        fetch.assert_called_with(2)

    def test_invalid_results_are_rejected(self):
        for rows in ([], [sample("AI-Studio")], [sample("Berry-AI-Studio")], [sample(1), sample(1)], [dict(sample(0), private=True)],
                     [dict(sample(0), html_url="https://example.com/")]):
            with patch.object(repos, "fetch_page", return_value=rows):
                with self.assertRaises(ValueError):
                    repos.fetch_repositories()

    def test_failure_on_second_page_preserves_previous_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            previous = repos.SNAPSHOT_PATH.read_bytes()
            path.write_bytes(previous)
            pages = [[sample(i) for i in range(100)], TimeoutError()]
            with patch.object(repos, "SNAPSHOT_PATH", path), \
                    patch.object(repos, "fetch_page", side_effect=pages), \
                    contextlib.redirect_stderr(io.StringIO()) as warnings:
                repos.main()
            self.assertIn("::warning::", warnings.getvalue())
            self.assertEqual(path.read_bytes(), previous)
