"""Exercise only local JSON persistence; never imports scheduler launch code."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import call, patch

ROOT = Path(__file__).resolve().parent
SOURCE = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else ROOT / "io.after.py"
spec = importlib.util.spec_from_file_location("state_io_under_test", SOURCE)
state_io = importlib.util.module_from_spec(spec)
spec.loader.exec_module(state_io)
native_replace = state_io.os.replace


def denied():
    error = PermissionError(13, "transient access denied")
    error.winerror = 5
    return error


class AtomicReplaceTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = ROOT / self._testMethodName
        self.sandbox.mkdir(exist_ok=True)
        self.path = self.sandbox / "state.json"
        self.tmp = self.path.with_suffix(".json.tmp")
        self.path.write_text('{"old": true}', encoding="utf-8")

    def tearDown(self):
        self.path.unlink(missing_ok=True)
        self.tmp.unlink(missing_ok=True)
        self.sandbox.rmdir()

    def test_transient_denials_then_success_use_same_temporary_file(self):
        attempts = []

        def replace(src, dst):
            attempts.append((src, dst))
            self.assertEqual(json.loads(src.read_text()), {"new": True})
            self.assertEqual(json.loads(dst.read_text()), {"old": True})
            if len(attempts) < 3:
                raise denied()
            native_replace(src, dst)

        with patch.object(state_io.os, "replace", side_effect=replace), patch.object(state_io.time, "sleep") as sleep:
            state_io.atomic_write_json(self.path, {"new": True})
        self.assertEqual(attempts, [(self.tmp, self.path)] * 3)
        self.assertEqual(sleep.call_args_list, [call(0.2)] * 2)
        self.assertEqual(json.loads(self.path.read_text()), {"new": True})
        self.assertFalse(self.tmp.exists())

    def test_exhaustion_is_bounded_and_preserves_error_and_files(self):
        error = denied()
        with patch.object(state_io.os, "replace", side_effect=error) as replace, patch.object(state_io.time, "sleep") as sleep:
            with self.assertRaises(PermissionError) as caught:
                state_io.atomic_write_json(self.path, {"new": True})
        self.assertIs(caught.exception, error)
        self.assertEqual(replace.call_args_list, [call(self.tmp, self.path)] * 9)
        self.assertEqual(sleep.call_args_list, [call(0.2)] * 8)
        self.assertEqual(json.loads(self.path.read_text()), {"old": True})
        self.assertEqual(json.loads(self.tmp.read_text()), {"new": True})

    def test_other_errors_propagate_immediately(self):
        sharing_error = OSError("sharing violation")
        sharing_error.winerror = 32
        for error in (PermissionError(13, "not Windows error 5"), sharing_error, RuntimeError("unexpected")):
            with self.subTest(error=repr(error)):
                with patch.object(state_io.os, "replace", side_effect=error) as replace, patch.object(state_io.time, "sleep") as sleep:
                    with self.assertRaises(type(error)) as caught:
                        state_io.atomic_write_json(self.path, {"new": True})
                self.assertIs(caught.exception, error)
                replace.assert_called_once_with(self.tmp, self.path)
                sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
