import importlib.util
import pathlib
import unittest

SCRIPT_PATH = pathlib.Path(__file__).with_name('auto-merge-dependabot.py')
SPEC = importlib.util.spec_from_file_location('auto_merge_dependabot', SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
auto_merge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(auto_merge)


class AutoMergeDependabotTests(unittest.TestCase):
    def _base_pr(self, **overrides):
        pr = {
            'number': 10,
            'title': 'chore(deps): bump dependencies',
            'author': {'login': 'dependabot', 'is_bot': True},
            'labels': [{'name': 'dependencies'}],
            'files': [{'path': 'requirements.txt'}],
            'isDraft': False,
            'mergeable': 'MERGEABLE',
            'statusCheckRollup': [
                {'name': 'Test (ubuntu-latest - Python 3.12)', 'status': 'COMPLETED', 'conclusion': 'SUCCESS'},
                {'name': 'Test (windows-latest - Python 3.12)', 'status': 'COMPLETED', 'conclusion': 'SUCCESS'},
            ],
        }
        pr.update(overrides)
        return pr

    def test_requires_all_matrix_checks_to_pass(self) -> None:
        required = ['Test (ubuntu-latest - Python 3.12)', 'Test (windows-latest - Python 3.12)']
        self.assertEqual(auto_merge.evaluate_pr(self._base_pr(), required), 'MERGE')

        missing_win = self._base_pr(statusCheckRollup=[
            {'name': 'Test (ubuntu-latest - Python 3.12)', 'status': 'COMPLETED', 'conclusion': 'SUCCESS'},
        ])
        self.assertEqual(auto_merge.evaluate_pr(missing_win, required), 'SKIP_CHECKS')

    def test_detects_runtime_file_changes(self) -> None:
        runtime = {'requirements.txt', 'pyproject.toml'}
        self.assertTrue(auto_merge.touches_runtime_files(self._base_pr(), runtime))
        actions_only = self._base_pr(files=[{'path': '.github/workflows/ci.yml'}])
        self.assertFalse(auto_merge.touches_runtime_files(actions_only, runtime))

    def test_detects_security_pr(self) -> None:
        sec_pr = self._base_pr(labels=[{'name': 'security'}])
        self.assertTrue(auto_merge.is_security_pr(sec_pr))
        self.assertFalse(auto_merge.is_security_pr(self._base_pr()))


if __name__ == '__main__':
    unittest.main()
