"""``codeassist update`` — GitHub release check; git pull + make install or dpkg."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from codeassist.term import BOLD, GREEN, NC, RED, WHITE, YELLOW

UPDATE_USAGE = "Usage: codeassist update [-y|--yes]"

DEB_NAME_RE = re.compile(r"^codeassist_.+_all\.deb$")
# GitHub owner/repo: alphanumeric, dot, underscore, hyphen (no slashes or traversal).
REPO_SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")

_DEFAULT_REPO_SLUG = "AragusNZ/tool-codeassist"


def _help_text(repo_slug: str) -> str:
    return f"""{UPDATE_USAGE}

Compare this install to the latest GitHub release on GitHub. If a newer release exists and can
be installed from this layout (git clone or unpacked .deb), you are prompted to apply it
(git pull + make install, or dpkg -i the release .deb).

  -y, --yes   Apply immediately when an update is available (no prompt).

Env: CODEASSIST_INSTALL_PREFIX — override PREFIX for git+make install when autodetection is wrong.
     CODEASSIST_UPDATE_REPO_SLUG — GitHub owner/repo: one slash; each side ASCII letters, digits, . _ -
                            (default: {repo_slug}). Invalid values are rejected except for --help.
"""


def _download_url_to_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "codeassist-update"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        dest.write_bytes(resp.read())


def _fetch_latest_release(api_url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(api_url, headers={"User-Agent": "codeassist-update"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            code = resp.getcode()
            return code, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() if e.fp else b""


def _download_with_cli_tool(url: str, dest: Path) -> None:
    if shutil.which("curl"):
        subprocess.run(
            ["curl", "-fsSL", "-o", str(dest), url],
            check=True,
        )
    elif shutil.which("wget"):
        subprocess.run(
            ["wget", "-q", "-O", str(dest), url],
            check=True,
        )
    else:
        _download_url_to_file(url, dest)


def run_update(pkg_root: Path, argv: list[str]) -> int:
    env_slug = os.environ.get("CODEASSIST_UPDATE_REPO_SLUG")
    repo_slug = env_slug if env_slug is not None else _DEFAULT_REPO_SLUG

    if "-h" in argv or "--help" in argv:
        print(_help_text(repo_slug))
        return 0

    if not REPO_SLUG_RE.fullmatch(repo_slug):
        print(
            f"{RED}codeassist update: invalid CODEASSIST_UPDATE_REPO_SLUG "
            f"(expected owner/repo, got {repo_slug!r}).{NC}",
            file=sys.stderr,
        )
        return 1

    yes = False
    for a in argv:
        if a in ("-y", "--yes"):
            yes = True
        else:
            print(f"{RED}Unexpected argument: {a}{NC}", file=sys.stderr)
            print(UPDATE_USAGE, file=sys.stderr)
            return 1

    ver_path = pkg_root / "share" / "VERSION"
    current = "unknown"
    if ver_path.is_file():
        current = ver_path.read_text(encoding="utf-8").strip().replace("\r", "")

    api_url = f"https://api.github.com/repos/{repo_slug}/releases/latest"
    fd, tmp_json_str = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    tmp_json = Path(tmp_json_str)
    deb_file: Path | None = None

    try:
        if shutil.which("curl"):
            r = subprocess.run(
                ["curl", "-sS", "-o", str(tmp_json), "-w", "%{http_code}", api_url],
                check=False,
                capture_output=True,
                text=True,
            )
            http_code = (r.stdout or "").strip() or "000"
            if http_code != "200":
                if http_code == "404":
                    print(
                        f"{RED}codeassist update: no GitHub releases yet (404).{NC}",
                        file=sys.stderr,
                    )
                else:
                    print(
                        f"{RED}codeassist update: could not fetch {api_url} (HTTP {http_code}).{NC}",
                        file=sys.stderr,
                    )
                return 1
        else:
            try:
                code, body = _fetch_latest_release(api_url)
                if code != 200:
                    if code == 404:
                        print(
                            f"{RED}codeassist update: no GitHub releases yet (404).{NC}",
                            file=sys.stderr,
                        )
                    else:
                        print(
                            f"{RED}codeassist update: could not fetch {api_url} (HTTP {code}).{NC}",
                            file=sys.stderr,
                        )
                    return 1
                tmp_json.write_bytes(body)
            except (OSError, urllib.error.URLError, urllib.error.HTTPError):
                print(
                    f"{RED}codeassist update: could not fetch {api_url}{NC}",
                    file=sys.stderr,
                )
                return 1

        try:
            data = json.loads(tmp_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print(
                f"{RED}codeassist update: invalid JSON from {api_url}.{NC}",
                file=sys.stderr,
            )
            return 1
        tag_raw = data.get("tag_name") or ""
        if not tag_raw or tag_raw == "null":
            print(
                f"{RED}codeassist update: unexpected API response (no tag).{NC}",
                file=sys.stderr,
            )
            return 1

        latest = tag_raw[1:] if tag_raw.startswith("v") else tag_raw

        deb_url = ""
        for asset in data.get("assets") or []:
            name = asset.get("name") or ""
            if DEB_NAME_RE.match(name):
                deb_url = asset.get("browser_download_url") or ""
                break

        bold_w = f"{BOLD}{WHITE}"
        print(
            f"{bold_w}codeassist version{NC}  {bold_w}{current}{NC}  (this install)",
            file=sys.stderr,
        )
        print(
            f"{bold_w}Latest release{NC}    {bold_w}{latest}{NC}  ({repo_slug})",
            file=sys.stderr,
        )

        up_to_date = False
        if current == latest:
            up_to_date = True
        elif current != "unknown" and shutil.which("dpkg"):
            r = subprocess.run(
                ["dpkg", "--compare-versions", latest, "le", current],
                capture_output=True,
            )
            if r.returncode == 0:
                up_to_date = True

        if up_to_date:
            print(
                f"{GREEN}You are on the latest release (or newer than the published release).{NC}",
                file=sys.stderr,
            )
            return 0

        if current == "unknown":
            print(
                f"{YELLOW}Could not read installed version; latest published release is {latest}.{NC}",
                file=sys.stderr,
            )
        else:
            print(
                f"{YELLOW}A newer release is available ({current} -> {latest}).{NC}",
                file=sys.stderr,
            )

        can_apply = (pkg_root / ".git").is_dir() or bool(deb_url)
        if not can_apply:
            print("", file=sys.stderr)
            print(
                "This install cannot be updated automatically (not a git checkout of codeassist "
                "and no matching release .deb). See:",
                file=sys.stderr,
            )
            print(f"  https://github.com/{repo_slug}/releases/latest", file=sys.stderr)
            return 0

        if not yes:
            try:
                ans = input("Apply update now? [y/N] ").strip().lower()
            except EOFError:
                ans = ""
            except KeyboardInterrupt:
                print(file=sys.stderr)
                print(f"{RED}Cancelled.{NC}", file=sys.stderr)
                return 130
            if ans not in ("y", "yes"):
                print("Aborted.", file=sys.stderr)
                return 0

        if (pkg_root / ".git").is_dir():
            prefix = os.environ.get("CODEASSIST_INSTALL_PREFIX")
            if not prefix:
                # Match commands/update.sh: dirname(dirname(PKG_ROOT))
                prefix = str(pkg_root.parent.parent)
            os.chdir(pkg_root)
            subprocess.run(["git", "pull"], check=True)
            make_cmd = ["make", "install", f"PREFIX={prefix}"]
            if shutil.which("sudo"):
                subprocess.run(["sudo", *make_cmd], check=True)
            else:
                subprocess.run(make_cmd, check=True)
            print(
                f"{GREEN}Updated from git and reinstalled (PREFIX={prefix}).{NC}",
                file=sys.stderr,
            )
            return 0

        if not deb_url:
            print(
                f"{RED}No .deb on this release; cannot install automatically.{NC}",
                file=sys.stderr,
            )
            return 1

        deb_file = Path(
            tempfile.NamedTemporaryFile(
                suffix=".deb",
                prefix="codeassist.",
                delete=False,
            ).name
        )
        try:
            _download_with_cli_tool(deb_url, deb_file)

            if shutil.which("sudo"):
                subprocess.run(["sudo", "dpkg", "-i", str(deb_file)], check=True)
            else:
                subprocess.run(["dpkg", "-i", str(deb_file)], check=True)
            print(f"{GREEN}Installed {Path(deb_url).name}{NC}", file=sys.stderr)
        finally:
            if deb_file and deb_file.is_file():
                deb_file.unlink(missing_ok=True)

        return 0
    finally:
        tmp_json.unlink(missing_ok=True)
