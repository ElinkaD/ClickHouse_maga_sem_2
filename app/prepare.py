"""Prepare writable bind mounts for services running as non-root users."""

import os

from .config import ROOT


def main() -> None:
    volume = ROOT / "volume"
    for name in ("energosbyt_kafka", "prometheus", "grafana"):
        path = volume / name
        path.mkdir(parents=True, exist_ok=True)
        if os.name == "posix":
            # The three images use different UIDs than the GitHub Actions runner.
            path.chmod(0o777)


if __name__ == "__main__":
    main()
