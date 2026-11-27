"""Acceptance tests for the course, integrated model and deploy transaction."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from experiments.vertical_slice import run
from labs.run import load_cases, run_fixture
from scripts.deploy_mod import MOD, contents, layout, operate

class CurriculumTests(unittest.TestCase):
    def test_authored_fixture_expectations(self):
        cases = load_cases()
        self.assertEqual(len(cases),101)
        for lesson,fixture in cases.items():
            with self.subTest(lesson=lesson):
                result = run_fixture(fixture)
                self.assertEqual({field:result[field] for field in fixture["expect"]},fixture["expect"])

    def test_two_exclusive_mission_endings(self):
        output = run()
        story = output["mission"]
        self.assertEqual(output["drill"]["terminal"],"won")
        self.assertIn("keepers-ending",story["deliver"]["flags"])
        self.assertNotIn("guild-ending",story["deliver"]["flags"])
        self.assertIn("guild-ending",story["reroute"]["flags"])
        self.assertNotIn("keepers-ending",story["reroute"]["flags"])
        self.assertEqual(story["reroute"]["accepted"].count("reroute"),1)
        self.assertEqual(output["sight"]["reason"],"occluded")
        self.assertEqual(output["route"]["cost"],6)
        self.assertEqual(output["queue"]["next"],"follow-route")
        self.assertEqual(output["contact"]["unique_hits"],["dummy"])
        self.assertEqual(output["stamina"]["actions"],2)

class DeploymentTests(unittest.TestCase):
    def test_preview_copy_backup_and_preserve_modified_existing_file(self):
        with tempfile.TemporaryDirectory(prefix="White Rim ") as folder, contextlib.redirect_stdout(io.StringIO()):
            user = Path(folder)/"User Data"
            root,target = layout(user,None)
            self.assertFalse(root.exists())
            self.assertIsNone(operate(user))
            self.assertFalse(root.exists())
            self.assertEqual(operate(user,apply=True),target)
            self.assertEqual(contents(target),contents(MOD))
            self.assertEqual(operate(user,apply=True),target)
            (target/"marker.txt").write_text("locally edited",encoding="utf-8")
            with self.assertRaises(FileExistsError):
                operate(user,apply=True)
            before = contents(target)
            backup = operate(user,action="backup",apply=True)
            self.assertEqual(contents(backup),before)
            self.assertEqual(contents(target),before)
            self.assertFalse(backup.is_relative_to(target.parent))

    def test_never_target_commercial_install(self):
        with tempfile.TemporaryDirectory(prefix="White Rim install ") as folder:
            game = Path(folder)
            with self.assertRaises(ValueError):
                layout(game/"Data/UserData",game)
            (game/"Overgrowth.exe").touch()
            with self.assertRaises(ValueError):
                layout(game,None)

if __name__=="__main__":
    unittest.main()
