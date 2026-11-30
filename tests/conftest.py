"""Suite-wide isolation from the environment the tests run in.

The suite is regularly run inside a catraz sandbox, whose container env and
git config would otherwise leak into code under test: `CLAUDE_CONFIG_DIR`
redirects the adapter's writes into the live, host-bind-mounted agent home,
`CLAUDE_CREDENTIALS_MODE` overrides manifest/`.env` modes, and the warden's
`url.<base>.insteadOf` rules in ~/.gitconfig rewrite every `git remote -v`."""

from collections.abc import Iterator
from pathlib import Path

import pytest

# Env vars catraz code reads that a sandbox (or a developer shell) may set.
# ANTHROPIC_API_KEY is deliberately absent: the slow redteam tests read it
# from the real environment, and no sandbox sets it.
_SCRUBBED_ENV = (
    "AGENT_HOME",
    "AGENT_LOG_DIR",
    "ANTHROPIC_API_KEY_FILE",
    "AUTH_MODE",
    "CLAUDE_CONFIG_DIR",
    "CLAUDE_CREDENTIALS_MODE",
    "CLAUDE_CREDENTIAL_SOURCE",
    "CLAUDE_RC_DEBUG_FILE",
    "CLAUDE_RC_EXTRA_ARGS",
    "CLAUDE_RC_SPAWN",
    "GITLAB_HOST",
    "GITLAB_READ_TOKEN",
    "GITLAB_SSH_USER",
    "GITLAB_WRITE_TOKEN",
    "WARDEN_REST_URL",
)


@pytest.fixture(autouse=True)
def _isolated_env(
    request: pytest.FixtureRequest,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[None]:
    """Drop sandbox env vars and give every test an empty HOME, so neither the
    real ~/.gitconfig nor anything else under the real home is read or written.
    (HOME rather than GIT_CONFIG_GLOBAL: tests that point HOME at their own
    temp dir must still get `git config --global` written there.) `slow`
    tests keep the real HOME: they drive Docker, which reads ~/.docker."""
    for name in _SCRUBBED_ENV:
        monkeypatch.delenv(name, raising=False)
    if request.node.get_closest_marker("slow") is not None:
        yield
        return
    home: Path = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    yield
