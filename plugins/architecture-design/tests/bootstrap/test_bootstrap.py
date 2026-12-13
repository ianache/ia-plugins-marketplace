import hashlib
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"scripts"))
import core_bootstrap as b

class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.cache=self.root/"cache"
        self.release=self.root/"release"
        self.release.mkdir()
        self.version="0.3.1"
        self.wheel=self.release/"iap_kbm_core-0.3.1-py3-none-any.whl"
        self.wheel.write_bytes(b"fixture")
        (self.release/"SHA256SUMS").write_text(hashlib.sha256(b"fixture").hexdigest()+"  "+self.wheel.name)
        self.url=self.release.as_uri()
    def ensure(self):
        return b.ensure_core(self.version,self.url,self.cache)
    def test_first_install_and_offline_reuse(self):
        def install(args,**kwargs):
            target=pathlib.Path(args[args.index("--target")+1])
            target.mkdir()
        with patch.object(b,"verify",return_value=True),patch.object(b.subprocess,"run",side_effect=install) as pip:
            target=self.ensure()
            self.assertEqual((target/".complete").read_text(),self.version)
            with patch.object(b.urllib.request,"urlopen",side_effect=AssertionError("unexpected network")):
                self.assertEqual(self.ensure(),target)
            self.assertEqual(pip.call_count,1)
    def test_checksum_rejection(self):
        self.wheel.write_bytes(b"corrupt")
        with patch.object(b.subprocess,"run") as pip:
            with self.assertRaisesRegex(RuntimeError,"checksum"):
                self.ensure()
            pip.assert_not_called()
    def test_repair_invalid_cache(self):
        def install(args,**kwargs):
            pathlib.Path(args[args.index("--target")+1]).mkdir()
        with patch.object(b,"verify",side_effect=[True,False,True]),patch.object(b.subprocess,"run",side_effect=install) as pip:
            self.ensure()
            self.ensure()
            self.assertEqual(pip.call_count,2)
    def test_lock_released_after_process_exit(self):
        lock=self.root/"lock"
        code="import sys,os,pathlib; sys.path.insert(0,sys.argv[1]); from core_bootstrap import installation_lock; ctx=installation_lock(pathlib.Path(sys.argv[2])); ctx.__enter__(); os._exit(0)"
        subprocess.run([sys.executable,"-c",code,str(pathlib.Path(b.__file__).parent),str(lock)],check=True,timeout=30)
        with b.installation_lock(lock):
            self.assertTrue(lock.exists())
    def test_real_published_install(self):
        target=b.ensure_core(self.version,cache_root=self.cache)
        self.assertTrue(b.verify(target,self.version))
        with patch.object(b.urllib.request,"urlopen",side_effect=AssertionError("unexpected network")):
            self.assertEqual(b.ensure_core(self.version,cache_root=self.cache),target)


    def test_concurrent_real_install(self):
        code="import sys; sys.path.insert(0,sys.argv[1]); from core_bootstrap import ensure_core; ensure_core(sys.argv[2],cache_root=sys.argv[3])"
        args=[sys.executable,"-c",code,str(pathlib.Path(b.__file__).parent),self.version,str(self.cache)]
        processes=[subprocess.Popen(args) for _ in range(3)]
        try:
            for p in processes:
                self.assertEqual(p.wait(timeout=300),0)
        finally:
            for p in processes:
                if p.poll() is None:
                    p.kill()
                    p.wait()
        self.assertTrue(b.verify(b.ensure_core(self.version,cache_root=self.cache),self.version))

    def test_version_isolation(self):
        def install(args,**kwargs):
            pathlib.Path(args[args.index("--target")+1]).mkdir()
        with patch.object(b,"verify",return_value=True),patch.object(b.subprocess,"run",side_effect=install):
            old=self.ensure()
            new_version="0.3.2"
            wheel=self.release/("iap_kbm_core-"+new_version+"-py3-none-any.whl")
            wheel.write_bytes(b"fixture")
            (self.release/"SHA256SUMS").write_text(hashlib.sha256(b"fixture").hexdigest()+"  "+wheel.name)
            new=b.ensure_core(new_version,self.url,self.cache)
            self.assertNotEqual(old,new)
            self.assertEqual((old/".complete").read_text(),self.version)
            self.assertEqual((new/".complete").read_text(),new_version)

if __name__=="__main__":
    unittest.main()
