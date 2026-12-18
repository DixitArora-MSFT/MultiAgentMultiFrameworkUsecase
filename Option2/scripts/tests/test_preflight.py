"""Exercise the offline hook in an isolated, repository-local fixture."""

import os
from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[3]


@unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required")
class PreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = ROOT / ".validation" / "preflight-tests"
        cls.scripts = cls.fixture / "scripts"
        cls.scripts.mkdir(parents=True, exist_ok=True)
        cls.script = cls.scripts / "preflight.ps1"
        shutil.copyfile(ROOT / "Option2" / "scripts" / "preflight.ps1", cls.script)
        cls.voices = cls.fixture / "Lab" / "src" / "tts-server" / "voice_samples"
        cls.voices.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        (cls.fixture / "azure.yaml").unlink(missing_ok=True)
        cls.script.unlink()
        cls.scripts.rmdir()
        for voice in ("host-female", "guest-male"):
            (cls.voices / f"{voice}.wav").unlink(missing_ok=True)
        for directory in (cls.voices, cls.voices.parent, cls.voices.parents[1], cls.voices.parents[2]):
            directory.rmdir()
        cls.fixture.rmdir()

    def run_hook(self, *, gpu_service=False, voices=True, **settings):
        (self.fixture / "azure.yaml").write_text(
            "services:\n" + ("  tts-server:\n" if gpu_service else "  # tts-server:\n"),
            encoding="utf-8",
        )
        for voice in ("host-female", "guest-male"):
            path = self.voices / f"{voice}.wav"
            if voices:
                path.write_bytes(b"offline-fixture")
            else:
                path.unlink(missing_ok=True)
        env = os.environ.copy()
        for key in (
            "CONTENT_FACTORY_MODE", "AZURE_BASE_NAME",
            "AZURE_OPENAI_MODEL_CAPACITY", "AZURE_OPENAI_TTS_MODEL_CAPACITY",
        ):
            env.pop(key, None)
        env.update(settings)
        return subprocess.run(
            ["pwsh", "-NoProfile", "-File", str(self.script)],
            env=env, capture_output=True, text=True, timeout=30,
        )

    def test_unset_mode_uses_lab(self):
        result = self.run_hook()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("mode: lab", result.stdout)

    def test_invalid_mode_fails(self):
        for mode in ("invalid", "LAB"):
            with self.subTest(mode=mode):
                result = self.run_hook(CONTENT_FACTORY_MODE=mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("must be 'lab' or 'full'", result.stderr)

    def test_full_requires_service(self):
        result = self.run_hook(CONTENT_FACTORY_MODE="full")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("uncommenting", result.stderr)

    def test_lab_rejects_enabled_gpu_service(self):
        result = self.run_hook(gpu_service=True)
        self.assertNotEqual(result.returncode, 0)

    def test_full_with_service_passes(self):
        result = self.run_hook(gpu_service=True, CONTENT_FACTORY_MODE="full")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_full_requires_voice_samples(self):
        result = self.run_hook(gpu_service=True, voices=False, CONTENT_FACTORY_MODE="full")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("voice sample", result.stderr)

    def test_invalid_capacities_fail(self):
        for key in ("AZURE_OPENAI_MODEL_CAPACITY", "AZURE_OPENAI_TTS_MODEL_CAPACITY"):
            for value in ("0", "-1", "1.5", "not-a-number"):
                with self.subTest(key=key, value=value):
                    result = self.run_hook(**{key: value})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("positive integer", result.stderr)

    def test_valid_capacity_and_base_pass(self):
        result = self.run_hook(AZURE_OPENAI_MODEL_CAPACITY="2", AZURE_BASE_NAME="demo123")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_base_fails(self):
        result = self.run_hook(AZURE_BASE_NAME="Invalid-Base")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("lowercase", result.stderr)


if __name__ == "__main__":
    unittest.main()
