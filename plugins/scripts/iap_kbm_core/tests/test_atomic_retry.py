"""Un reemplazo bloqueado un instante (Windows) se reintenta; un bloqueo permanente sigue fallando."""
import tempfile, unittest
from pathlib import Path
from unittest import mock

from iap_kbm_core import recovery


class AtomicRetryTests(unittest.TestCase):
    def test_transient_lock_is_retried_until_it_succeeds(self):
        real = recovery.os.replace
        calls = {"n": 0}

        def flaky(src, dst):
            calls["n"] += 1
            if calls["n"] < 3:
                raise PermissionError(32, "in use")
            return real(src, dst)

        with tempfile.TemporaryDirectory() as d, mock.patch.object(recovery.os, "name", "nt"), \
                mock.patch.object(recovery.os, "replace", flaky), mock.patch.object(recovery.time, "sleep"):
            target = Path(d) / "run.yaml"
            recovery.atomic_bytes(target, b"ok")
            self.assertEqual(calls["n"], 3)
            self.assertEqual(target.read_bytes(), b"ok")

    def test_permanent_lock_still_raises(self):
        with mock.patch.object(recovery.os, "name", "nt"), \
                mock.patch.object(recovery.os, "replace", side_effect=PermissionError(32, "in use")), \
                mock.patch.object(recovery.time, "sleep"):
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(PermissionError):
                    recovery.atomic_bytes(Path(d) / "run.yaml", b"x")


if __name__ == "__main__":
    unittest.main()
