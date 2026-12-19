"""Offline update tests. Never invoke real elevation or change installed files."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from omni_mouse import install_update as update

DATA = b"sample package"
DIGEST = hashlib.sha256(DATA).hexdigest()
URL = "https://github.com/lbg2002/omni-mouse-studio/releases/download/v1.2.7/omni-mouse-studio_1.2.7_all.deb"
RELEASE = dict(ok=True, has_deb=True, update_available=True, latest_version="1.2.7", sha256=DIGEST, deb_url=URL)


class AutoInstallTests(unittest.TestCase):
    def test_changed_release_is_rejected(self):
        for field, value in (("sha256", "0"*64), ("latest_version", "1.2.8"),
                             ("deb_url", "https://example.org/file.deb"), ("update_available", False)):
            with patch.object(update, "get_latest_release", return_value={**RELEASE, field:value}):
                with self.assertRaises(ValueError):
                    update.verified_release("1.2.7", DIGEST)

    def test_user_install_never_elevates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "git_soft/omni-mouse-studio"
            (root / "current").mkdir(parents=True)
            (root / "current/VERSION").write_text("1.2.7")
            with patch.object(Path, "home", return_value=Path(tmp)), \
                 patch.object(update, "get_latest_release", return_value=RELEASE), \
                 patch("urllib.request.build_opener") as opener, \
                 patch("subprocess.check_output", side_effect=["omni-mouse-studio", "1.2.7", "all"]), \
                 patch("subprocess.run", return_value=Mock(returncode=0)) as run:
                opener.return_value.open.return_value = io.BytesIO(DATA)
                update.install_release("git_soft", "1.2.7", DIGEST, Mock())
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args[0][:2], ["/bin/bash", str(root / "upgrade.sh")])

    def test_cancellation_and_corruption(self):
        for data, error, count in [(DATA, "取消授权", 1), (b"corrupt", "校验失败", 0)]:
            with patch.object(update, "get_latest_release", return_value=RELEASE), \
                 patch("urllib.request.build_opener") as opener, \
                 patch("subprocess.check_output", side_effect=["omni-mouse-studio", "1.2.7", "all"]), \
                 patch("subprocess.run", return_value=Mock(returncode=126)) as run:
                opener.return_value.open.return_value = io.BytesIO(data)
                with self.assertRaisesRegex(ValueError, error):
                    update.install_release("deb", "1.2.7", DIGEST, Mock())
                self.assertEqual(run.call_count, count)
                if count:
                    self.assertEqual(run.call_args.args[0][0], "/usr/bin/pkexec")

    def test_wrong_package_or_size(self):
        with tempfile.TemporaryDirectory() as tmp, patch("subprocess.check_output", return_value="another-package"):
            with self.assertRaisesRegex(ValueError, "不一致"):
                update.save_verified(io.BytesIO(DATA), Path(tmp)/"wrong", DIGEST, "1.2.7")
            with patch.object(update, "LIMIT", 2), self.assertRaisesRegex(ValueError, "大小"):
                update.save_verified(io.BytesIO(DATA), Path(tmp)/"large", DIGEST, "1.2.7")

    def test_source_is_never_overwritten(self):
        with self.assertRaisesRegex(ValueError, "源码"):
            update.install_release("source", "1.2.7", DIGEST, Mock())
