import unittest

from check_run_log import analyze


class AuditTests(unittest.TestCase):
    def log(self, status='DEADLINE_RETURNED', home=True, completion='completed'):
        import json
        result = json.dumps(dict(app='wiki', steps=[], status=status, home_verified=home), indent=2)
        result = result.replace('  "steps": [],', '  "steps": [],\nSamplingItem(sampleStamp=2, x=0)')
        return ('config.appOrder=wiki\n[app-actions][wiki] starting: bash runner\n' + result +
                f'\n[app-actions][wiki] {completion}\n' +
                'LaunchApplicationItem(amStartAppName=wiki, amStartStatus=ok, x=0)\n')

    def test_interleaved_sampling_and_deadline_return_are_success(self):
        rows, _, failed = analyze(self.log(), 1, 1, 0)
        self.assertFalse(failed)
        self.assertTrue(rows[0]['ok'])

    def test_failed_action_is_detected_even_when_gradle_succeeds(self):
        rows, report, failed = analyze(self.log('HOME_FAILED', False, 'failed with exit code 1'), 1, 1, 0)
        self.assertTrue(failed)
        self.assertFalse(rows[0]['ok'])
        self.assertIn('HOME_FAILED', report)

    def test_stderr_completion_inside_json_does_not_hide_failure(self):
        text = self.log('HOME_FAILED', False, 'failed with exit code 1')
        text = text.replace('  "steps": [],', '  "steps": [],\n[app-actions][wiki] failed with exit code 1')
        rows, _, failed = analyze(text, 1, 1, 0)
        self.assertTrue(failed)
        self.assertEqual(rows[0]['status'], 'HOME_FAILED')

    def test_partial_run_and_missing_results_are_not_success(self):
        text = 'config.appOrder=wiki\n[app-actions][wiki] starting: bash runner\n'
        rows, report, failed = analyze(text, 3, 1, 130)
        self.assertTrue(failed)
        self.assertEqual(rows[0]['status'], 'MISSING_RESULT')
        self.assertIn('130', report)

    def test_reboot_warning_does_not_alone_invalidate_finished_run(self):
        _, report, failed = analyze('[adb] root command failed (exit=255): reboot\n' + self.log(), 1, 1, 0)
        self.assertFalse(failed)
        self.assertIn('exit=255', report)


if __name__ == '__main__':
    unittest.main()
