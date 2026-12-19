import importlib.util
import pathlib
import unittest

SCRIPT_PATH = pathlib.Path(__file__).with_name('bump-pyproject-version.py')
SPEC = importlib.util.spec_from_file_location('bump_pyproject_version', SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
bump_ver = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bump_ver)


class BumpPyprojectVersionTests(unittest.TestCase):
    def test_updates_only_project_version_in_pyproject_toml(self) -> None:
        sample = (
            '[build-system]\n'
            'requires = ["setuptools>=61.0"]\n\n'
            '[project]\n'
            'name = "openrgb-flowers-blooming"\n'
            'version = "1.0.0"\n'
        )
        updated = bump_ver.update_pyproject_version(sample, '1.0.1.0')
        self.assertIn('version = "1.0.1.0"', updated)
        self.assertIn('name = "openrgb-flowers-blooming"', updated)

    def test_cve_triggers_patch_bump(self) -> None:
        self.assertEqual(bump_ver.determine_bump(['chore(deps): fix CVE-2026-9999 in pillow']), 'PATCH')
        self.assertEqual(bump_ver.compute_next_version([1, 0, 0, 0], 'PATCH'), '1.0.1.0')


if __name__ == '__main__':
    unittest.main()
