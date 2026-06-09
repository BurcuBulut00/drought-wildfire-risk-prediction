from __future__ import annotations

import platform
from importlib.metadata import PackageNotFoundError, version


EXPECTED_SCIKIT_LEARN_VERSION = "1.6.1"
PACKAGES = [
    ("scikit-learn", "scikit-learn"),
    ("joblib", "joblib"),
    ("numpy", "numpy"),
    ("scipy", "scipy"),
    ("pandas", "pandas"),
]


def _get_version(distribution_name: str) -> str | None:
    try:
        return version(distribution_name)
    except PackageNotFoundError:
        return None


def main() -> int:
    print("Runtime ML version check")
    print(f"Python: {platform.python_version()}")

    installed_versions = {
        label: _get_version(distribution_name)
        for label, distribution_name in PACKAGES
    }
    scikit_learn_version = installed_versions["scikit-learn"]
    scikit_learn_matches = (
        scikit_learn_version == EXPECTED_SCIKIT_LEARN_VERSION
    )

    for label, _ in PACKAGES:
        installed_version = installed_versions[label]
        if label == "scikit-learn":
            status = "PASS" if scikit_learn_matches else "FAIL"
            print(
                f"{label}: {installed_version or 'not installed'} "
                f"{status}"
            )
        else:
            print(f"{label}: {installed_version or 'not installed'}")

    if not scikit_learn_matches:
        print(f"Expected: {EXPECTED_SCIKIT_LEARN_VERSION}")
        print(
            "Please reinstall backend dependencies after updating "
            "requirements.txt:"
        )
        print("python -m pip install -r requirements.txt")
        print("Result: FAIL")
        return 1

    print("Result: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
