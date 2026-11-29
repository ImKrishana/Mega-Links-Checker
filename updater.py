import logging
from os import environ
from os import path as ospath
from subprocess import run

logging.basicConfig(
    format="[%(asctime)s] [%(levelname)s] - %(message)s",
    datefmt="%d-%b-%y %I:%M:%S %p",
    level=logging.INFO,
)
LOGGER = logging.getLogger("updater")

UPSTREAM_REPO = environ.get(
    "UPSTREAM_REPO",
    "https://github.com/ImKrishana/Mega-Links-Checker",
).strip()
UPSTREAM_BRANCH = environ.get("UPSTREAM_BRANCH", "main").strip() or "main"
AUTO_UPDATE = environ.get("AUTO_UPDATE", "true").strip().lower() not in (
    "false",
    "0",
    "no",
    "off",
)


def _git(*args):
    return run(
        ["git", *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=300,
    )


def _clean(text):
    text = (text or "").strip()
    if UPSTREAM_REPO:
        text = text.replace(UPSTREAM_REPO, "<repo>")
    return text[:500]


def update_repo():
    if not AUTO_UPDATE:
        LOGGER.info("AUTO_UPDATE is disabled. Skipping update.")
        return False

    if not UPSTREAM_REPO:
        LOGGER.error("No UPSTREAM_REPO found. Skipping update.")
        return False

    try:
        if not ospath.exists(".git"):
            result = _git("init", "-q")
            if result.returncode != 0:
                LOGGER.error("git init failed: %s", _clean(result.stderr))
                return False

        if _git("remote", "add", "origin", UPSTREAM_REPO).returncode != 0:
            _git("remote", "set-url", "origin", UPSTREAM_REPO)

        fetch = _git("fetch", "origin", UPSTREAM_BRANCH, "-q")
        if fetch.returncode != 0:
            LOGGER.error("Update failed at fetch: %s", _clean(fetch.stderr))
            return False

        reset = _git("reset", "--hard", "FETCH_HEAD", "-q")
        if reset.returncode != 0:
            LOGGER.error("Update failed at reset: %s", _clean(reset.stderr))
            return False
    except FileNotFoundError:
        LOGGER.error("git is not installed. Skipping update.")
        return False
    except Exception as exc:  # noqa: BLE001
        LOGGER.error("Update failed: %s", _clean(str(exc)))
        return False

    LOGGER.info("Repo updated successfully with latest commits.")
    return True


if __name__ == "__main__":
    update_repo()
