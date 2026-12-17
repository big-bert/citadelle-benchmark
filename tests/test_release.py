"""Offline checks for what the public research release contains."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from release import publish


class ReleaseTests(unittest.TestCase):
    def test_public_protocol_matches_the_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            publish.build(publish.ROOT, root)
            dataset, space = root / "dataset", root / "space"
            rows = [json.loads(line) for line in (dataset / "prompts.jsonl").read_text().splitlines()]
            data = json.loads((space / "data/benchmark-data.json").read_text())
            self.assertEqual(len(rows), 2)
            for row, subject in zip(rows, data["subjects"]):
                prompt = (publish.ROOT / f"PROMPT-{subject['id']}.md").read_text().strip()
                self.assertEqual(subject["id"], row["subject"])
                self.assertEqual(row["prompt"], prompt)
                self.assertEqual(subject["prompt"], prompt)
                self.assertEqual(row["prompt_sha256"], hashlib.sha256(prompt.encode()).hexdigest())
                self.assertTrue(all(model["run"] is None for model in subject["models"]))
            with ZipFile(space / publish.ARCHIVE) as archive:
                files = set(publish.source_files(publish.ROOT))
                self.assertEqual(set(archive.namelist()), {f"{publish.SLUG}/{name}" for name in files})
                for name in files:
                    self.assertEqual(archive.read(f"{publish.SLUG}/{name}"), (root / "github" / name).read_bytes())
                    self.assertFalse(name.startswith(("traces/", ".git/", ".venv/", "dist/", "web/runs/")))
                    if name.startswith("runs/"):
                        self.assertEqual(name, "runs/.gitkeep")
            for link in (f"github.com/{publish.GITHUB}", f"huggingface.co/datasets/{publish.HUB}",
                         f"huggingface.co/spaces/{publish.HUB}"):
                self.assertIn(link, (space / "index.html").read_text())

    def test_release_refuses_private_files_and_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "release").mkdir()
            (root / "release/files.txt").write_text("README.md\n")
            file = root / "README.md"
            file.symlink_to(root / "release/files.txt")
            with self.assertRaises(ValueError):
                list(publish.source_files(root))
            file.unlink()
            file.write_text("hf_" + "a" * 36)
            with self.assertRaises(ValueError):
                list(publish.source_files(root))

    def test_site_update_only_transfers_the_index(self):
        page = publish.ROOT / "web/index.html"
        with patch.object(publish.subprocess, "run") as call, patch.object(publish, "urlopen") as fetch, \
                patch.dict(publish.os.environ, DEPLOY_SSH="testhost", DEPLOY_PATH="/srv/test"):
            fetch.return_value.__enter__.return_value.read.return_value = page.read_bytes()
            publish.update_site(page)
        self.assertEqual(call.call_args.args[0][-2:], [str(page), "testhost:/srv/test/citadellebenchmark/index.html"])
        self.assertNotIn("--delete", call.call_args.args[0])
