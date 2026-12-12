"""Prepare writable bind mounts for services running as non-root users."""

import os

from .config import ROOT


def main() -> None:
    volume = ROOT / "volume"
    for name in (
        "energosbyt_keeper1",
        "energosbyt_keeper2",
        "energosbyt_keeper3",
        "energosbyt_kafka",
        "prometheus",
        "grafana",
    ):
        path = volume / name
        path.mkdir(parents=True, exist_ok=True)
        if os.name == "posix":
            # These images use different UIDs than the GitHub Actions runner.
            path.chmod(0o777)


if __name__ == "__main__":
    main()
