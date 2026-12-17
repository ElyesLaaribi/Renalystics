"""Create a doctor account. The password is typed at the prompt, never stored in code.

Usage: python scripts/create_user.py <username>
"""

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError  # noqa: E402

from db.database import make_engine  # noqa: E402
from db.repository import UserExistsError  # noqa: E402
from services.auth import MIN_PASSWORD_LENGTH, create_user  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a doctor account.")
    parser.add_argument("username", help="3 to 40 characters: letters, digits, . _ -")
    args = parser.parse_args()

    password = getpass.getpass(f"Password (at least {MIN_PASSWORD_LENGTH} characters): ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match.", file=sys.stderr)
        return 1

    try:
        create_user(make_engine(), args.username, password)
    except ValidationError as exc:
        for error in exc.errors():
            print(f"{error['loc'][0]}: {error['msg']}", file=sys.stderr)
        return 1
    except UserExistsError:
        print(f"User '{args.username}' already exists.", file=sys.stderr)
        return 1

    print(f"User '{args.username}' created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
