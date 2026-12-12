import unittest

from harness_lab.build_logs import LOG, diagnose


class LogTest(unittest.TestCase):
    def test_ignore_recovered_and_unrelated_jobs(self):
        roots, gaps = diagnose(LOG)
        self.assertEqual(gaps, [])
        self.assertEqual(len(roots), 1)
        path, event = roots[0]
        self.assertEqual(path, ("publish", "package", "schema"))
        self.assertEqual((event.line, event.message), (3, "duplicate field order_id"))
        self.assertEqual(diagnose(LOG, "cache"), ([], []))

    def test_missing_and_circular_dependencies(self):
        self.assertEqual(diagnose("publish ERROR schema failed"), ([], [("publish", "schema")]))
        self.assertEqual(diagnose("publish ERROR publish failed"), ([], [("publish", "publish")]))

    def test_independent_upstream_failures(self):
        roots, gaps = diagnose(LOG.replace("assets OK", "assets ERROR"))
        self.assertEqual(gaps, [])
        self.assertEqual([path[-1] for path, _ in roots], ["schema", "assets"])

    def test_unknown_status(self):
        with self.assertRaises(ValueError):
            diagnose("publish MAYBE - unknown")
