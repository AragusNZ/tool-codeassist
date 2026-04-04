"""Unit tests for ``codeassist.update_cmd`` (mocked network and subprocess)."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

from codeassist import update_cmd
from codeassist.update_cmd import run_update


def _pkg_root_with_version(tmp: Path, version: str) -> Path:
    share = tmp / "share"
    share.mkdir(parents=True)
    (share / "VERSION").write_text(version + "\n", encoding="utf-8")
    return tmp


class _FakeUrlResp:
    def __init__(self, code: int, body: bytes) -> None:
        self._code = code
        self._body = body

    def __enter__(self) -> _FakeUrlResp:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def getcode(self) -> int:
        return self._code

    def read(self) -> bytes:
        return self._body


def _patch_no_curl(testcase: unittest.TestCase) -> None:
    p = patch.object(
        update_cmd.shutil,
        "which",
        lambda cmd: None if cmd == "curl" else None,
    )
    p.start()
    testcase.addCleanup(p.stop)


class TestUpdateRepoSlug(unittest.TestCase):
    def test_invalid_env_slug_returns_one(self) -> None:
        root = Path("/nonexistent/pkg")
        err = io.StringIO()
        with patch.dict(
            os.environ, {"CODEASSIST_UPDATE_REPO_SLUG": "not-a-valid/slug/extra"}
        ):
            with redirect_stderr(err):
                rc = run_update(root, [])
        self.assertEqual(rc, 1)
        self.assertIn("invalid CODEASSIST_UPDATE_REPO_SLUG", err.getvalue())

    def test_help_allowed_before_slug_validation(self) -> None:
        root = Path("/nonexistent/pkg")
        err = io.StringIO()
        out = io.StringIO()
        with patch.dict(os.environ, {"CODEASSIST_UPDATE_REPO_SLUG": "bad"}):
            with redirect_stderr(err), redirect_stdout(out):
                rc = run_update(root, ["--help"])
        self.assertEqual(rc, 0)
        self.assertIn("bad", out.getvalue())
        self.assertIn("CODEASSIST_UPDATE_REPO_SLUG", out.getvalue())


class TestUpdateFetch(unittest.TestCase):
    def test_fetch_404(self) -> None:
        _patch_no_curl(self)
        root = Path("/tmp/fake")
        err = io.StringIO()
        with patch.object(
            update_cmd.urllib.request,
            "urlopen",
            return_value=_FakeUrlResp(404, b"{}"),
        ):
            with redirect_stderr(err):
                rc = run_update(root, [])
        self.assertEqual(rc, 1)
        self.assertIn("404", err.getvalue())

    def test_invalid_json_from_api(self) -> None:
        _patch_no_curl(self)
        root = Path("/tmp/fake")
        err = io.StringIO()
        with patch.object(
            update_cmd.urllib.request,
            "urlopen",
            return_value=_FakeUrlResp(200, b"not json"),
        ):
            with redirect_stderr(err):
                rc = run_update(root, [])
        self.assertEqual(rc, 1)
        self.assertIn("invalid JSON", err.getvalue())

    def test_no_tag_name_in_response(self) -> None:
        _patch_no_curl(self)
        root = Path("/tmp/fake")
        err = io.StringIO()
        body = json.dumps({"assets": []}).encode("utf-8")
        with patch.object(
            update_cmd.urllib.request,
            "urlopen",
            return_value=_FakeUrlResp(200, body),
        ):
            with redirect_stderr(err):
                rc = run_update(root, [])
        self.assertEqual(rc, 1)
        self.assertIn("no tag", err.getvalue())

    def test_up_to_date_same_version(self) -> None:
        _patch_no_curl(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = _pkg_root_with_version(Path(tmp), "1.0.0")
            err = io.StringIO()
            body = json.dumps({"tag_name": "v1.0.0", "assets": []}).encode("utf-8")
            with patch.object(
                update_cmd.urllib.request,
                "urlopen",
                return_value=_FakeUrlResp(200, body),
            ):
                with redirect_stderr(err):
                    rc = run_update(root, [])
            self.assertEqual(rc, 0)
            self.assertIn("latest release", err.getvalue())

    def test_up_to_date_via_dpkg_compare(self) -> None:
        def which_side(cmd: str) -> str | None:
            if cmd == "curl":
                return None
            if cmd == "dpkg":
                return "/usr/bin/dpkg"
            return None

        with patch.object(update_cmd.shutil, "which", which_side):
            with tempfile.TemporaryDirectory() as tmp:
                root = _pkg_root_with_version(Path(tmp), "2.0.0")
                err = io.StringIO()
                body = json.dumps({"tag_name": "v1.0.0", "assets": []}).encode("utf-8")
                orig_run = update_cmd.subprocess.run

                def run_side_effect(cmd: list[str], **kwargs: object) -> MagicMock:
                    if cmd and cmd[0] == "dpkg" and "--compare-versions" in cmd:
                        return MagicMock(returncode=0)
                    return orig_run(cmd, **kwargs)

                with patch.object(
                    update_cmd.urllib.request,
                    "urlopen",
                    return_value=_FakeUrlResp(200, body),
                ):
                    with patch.object(
                        update_cmd.subprocess, "run", side_effect=run_side_effect
                    ):
                        with redirect_stderr(err):
                            rc = run_update(root, [])
                self.assertEqual(rc, 0)
                self.assertIn("latest release", err.getvalue())

    def test_deb_asset_selected(self) -> None:
        _patch_no_curl(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = _pkg_root_with_version(Path(tmp), "0.9.0")
            err = io.StringIO()
            assets = [
                {
                    "name": "codeassist_1.0.0_all.deb",
                    "browser_download_url": "https://example.com/c.deb",
                }
            ]
            body = json.dumps({"tag_name": "v1.0.0", "assets": assets}).encode("utf-8")
            with patch.object(
                update_cmd.urllib.request,
                "urlopen",
                return_value=_FakeUrlResp(200, body),
            ):
                with patch("builtins.input", return_value="n"):
                    with redirect_stderr(err):
                        rc = run_update(root, [])
            self.assertEqual(rc, 0)
            self.assertIn("Aborted", err.getvalue())
            self.assertIn("newer release", err.getvalue().lower())

    def test_newer_available_no_apply_path_returns_zero(self) -> None:
        _patch_no_curl(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = _pkg_root_with_version(Path(tmp), "0.9.0")
            err = io.StringIO()
            body = json.dumps({"tag_name": "v1.0.0", "assets": []}).encode("utf-8")
            with patch.object(
                update_cmd.urllib.request,
                "urlopen",
                return_value=_FakeUrlResp(200, body),
            ):
                with redirect_stderr(err):
                    rc = run_update(root, [])
            self.assertEqual(rc, 0)
            self.assertIn("cannot be updated automatically", err.getvalue())

    def test_newer_available_user_aborts(self) -> None:
        _patch_no_curl(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = _pkg_root_with_version(Path(tmp), "0.9.0")
            (root / ".git").mkdir()
            err = io.StringIO()
            body = json.dumps({"tag_name": "v1.0.0", "assets": []}).encode("utf-8")
            with patch.object(
                update_cmd.urllib.request,
                "urlopen",
                return_value=_FakeUrlResp(200, body),
            ):
                with patch("builtins.input", return_value="n"):
                    with redirect_stderr(err):
                        rc = run_update(root, [])
            self.assertEqual(rc, 0)
            self.assertIn("Aborted", err.getvalue())

    def test_newer_available_ctrl_c_at_prompt(self) -> None:
        _patch_no_curl(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = _pkg_root_with_version(Path(tmp), "0.9.0")
            (root / ".git").mkdir()
            err = io.StringIO()
            body = json.dumps({"tag_name": "v1.0.0", "assets": []}).encode("utf-8")
            with patch.object(
                update_cmd.urllib.request,
                "urlopen",
                return_value=_FakeUrlResp(200, body),
            ):
                with patch("builtins.input", side_effect=KeyboardInterrupt):
                    with redirect_stderr(err):
                        rc = run_update(root, [])
            self.assertEqual(rc, 130)
            self.assertIn("Cancelled", err.getvalue())
