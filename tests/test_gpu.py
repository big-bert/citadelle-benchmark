"""Offline regression tests. No provider, network or Blender installation required."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from harness import build_site, hf_blender, run_model


class SandboxTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.box = MagicMock(id="job-id")
        self.box.__enter__.return_value = self.box
        self.api = MagicMock()
        self.api.create.return_value = self.box
        api = patch.object(hf_blender, "sandbox_api", return_value=self.api)
        api.start()
        self.addCleanup(api.stop)

    def test_preview_never_allocates(self):
        for args in [["--smoke"], ["citadelle", "haiku-5-5"], ["tap-tap", "hy4", "--dry-run"]]:
            with patch.object(sys, "argv", ["run_model.py", *args]), contextlib.redirect_stdout(io.StringIO()) as log:
                run_model.main()
            self.assertIn("Preview only", log.getvalue())
        self.api.create.assert_not_called()

    def test_setup_failure_releases_job(self):
        self.box.run.return_value.stdout = "No devices"
        with self.assertRaisesRegex(RuntimeError, "GPU probe"):
            with hf_blender.gpu_session("l4x1", self.root):
                self.fail("Agent should never start")
        self.box.__exit__.assert_called_once()

    def test_smoke_check_uses_remote_command_in_temporary_directory(self):
        self.box.run.return_value.stdout = 'CITADELLE_GPU {"blender":"5.3.0","devices":["GPU"]}'
        self.box.files.stat.return_value.size = 128

        def fake_export(cmd, cwd, **kwargs):
            self.assertTrue(Path(cmd[0]).is_absolute())
            self.assertIn("job-id", Path(cmd[0]).read_text())
            self.assertEqual([p.name for p in cwd.iterdir()], ["build.py"])
            (cwd / "scene.glb").write_bytes(b"glTF")

        with patch.object(subprocess, "run", side_effect=fake_export) as export:
            hf_blender.smoke_test("l4x1")
        export.assert_called_once()
        self.box.__exit__.assert_called_once()

    def test_setup_and_shutdown(self):
        self.box.run.return_value.stdout = 'CITADELLE_GPU {"blender":"5.3.0","devices":["NVIDIA L4"]}'
        self.box.files.stat.return_value.size = 128
        with hf_blender.gpu_session("l4x1", self.root) as (info, folder):
            self.assertEqual(info["devices"], ["NVIDIA L4"])
            self.assertFalse(self.api.create.call_args.kwargs["forward_hf_token"])
            self.assertEqual(self.api.create.call_args.kwargs["flavor"], "l4x1")
            shim = Path(folder) / "blender"
            self.assertTrue(os.access(shim, os.X_OK))
            self.assertIn("job-id", shim.read_text())
            self.assertNotIn("HF_TOKEN", shim.read_text())
        self.assertFalse(shim.exists())
        self.box.__exit__.assert_called_once()

    def test_round_trip_even_after_blender_error(self):
        (self.root / "build.py").write_text("print('build')")
        (self.root / ".env").write_text("hidden")
        (self.root / "link").symlink_to(self.root / ".env")
        self.box.run.side_effect = [
            SimpleNamespace(stdout='{"old.png":"obsolete"}'),
            SimpleNamespace(exit_code=3),
            SimpleNamespace(stdout='{"images/view.png":"changed"}'),
        ]
        self.box.files.download.side_effect = lambda name, path: path.write_bytes(b"render")
        with patch.object(Path, "cwd", return_value=self.root):
            status = hf_blender.invoke(self.box, self.root, ["-b", "-P", str(self.root / "build.py")])
        self.assertEqual(status, 3)
        self.box.files.delete.assert_called_once_with("/work/old.png")
        self.box.files.upload.assert_called_once_with(self.root / "build.py", "/work/build.py")
        command = self.box.run.call_args_list[1].args[0]
        self.assertEqual(command, [hf_blender.BLENDER, "-b", "-P", "/work/build.py", "--", "--cycles-device", "CUDA"])
        self.assertEqual((self.root / "images/view.png").read_bytes(), b"render")

    def test_output_must_stay_inside_workdir(self):
        (self.root / "outside").symlink_to(self.root.parent)
        for file in ("../outside", "/tmp/file", "outside/file", "foo/.env"):
            with self.assertRaises(ValueError):
                hf_blender.checked_path(self.root, file)

    def test_failed_agent_never_creates_a_result(self):
        shutil.copy(run_model.ROOT / "PROMPT-citadelle.md", self.root)
        cli = self.root / "claude"
        cli.write_text("#!/bin/sh\nexit 9\n")
        cli.chmod(0o700)
        self.box.run.return_value.stdout = 'CITADELLE_GPU {"blender":"5.3.0","devices":["GPU"]}'
        self.box.files.stat.return_value.size = 128
        with patch.multiple(run_model, ROOT=self.root, WORK_ROOT=self.root / "work"), \
                patch.dict(os.environ, PATH=str(self.root)), \
                patch.object(sys, "argv", ["run_model.py", "citadelle", "haiku-5-5", "--launch"]), \
                self.assertRaisesRegex(SystemExit, "exit 9"):
            run_model.main()
        self.assertFalse((self.root / "runs").exists())
        self.box.__exit__.assert_called_once()


class SiteTests(unittest.TestCase):
    def test_staged_subpath_and_public_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("web", "harness", "spec"):
                shutil.copytree(build_site.ROOT / name, root / name,
                                ignore=shutil.ignore_patterns("runs", "data", "__pycache__"))
            for name in ("PROMPT-citadelle.md", "PROMPT-tap-tap.md", "deploy.sh"):
                shutil.copy(build_site.ROOT / name, root)
            folder = root / "runs/citadelle/haiku-5-5"
            folder.mkdir(parents=True)
            (folder / "meta.json").write_text('{"compute":{"devices":["GPU"],"blender":"5.3.0"}}')
            (folder / ".env").write_text("private")
            (folder / "render.png").symlink_to(folder / ".env")
            (folder / "index.html").write_text("model")
            subprocess.run(["bash", "deploy.sh", "--stage"], cwd=root, check=True)
            site = root / "dist/citadellebenchmark"
            self.assertIn('rel="canonical" href="https://haiti.la/citadellebenchmark/"', (site / "index.html").read_text())
            data = json.loads((site / "data/benchmark-data.json").read_text())
            runs = [m["run"] for s in data["subjects"] for m in s["models"] if m["run"]]
            self.assertEqual(len(runs), 1)
            run = runs[0]
            self.assertEqual(run["status"], "incomplete")
            self.assertEqual(run["compute"]["devices"], ["GPU"])
            self.assertEqual({f.name for f in (site / run["folder"]).iterdir()}, {"index.html"})
            self.assertEqual((site / run["page"]).read_text(), "model")
