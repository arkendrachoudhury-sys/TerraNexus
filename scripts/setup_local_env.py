import secrets
import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PATH = ROOT / ".env.example"
ENV_PATH = ROOT / ".env"


def main() -> None:
    if ENV_PATH.exists():
        raise SystemExit(".env already exists; it was left unchanged.")

    passwords = {
        "POSTGRES_PASSWORD": secrets.token_hex(32),
        "MINIO_ROOT_PASSWORD": secrets.token_hex(32),
        "JWT_SECRET": secrets.token_urlsafe(48),
        "CREDENTIAL_MASTER_KEY": base64.b64encode(secrets.token_bytes(32)).decode("ascii"),
        "CREDENTIAL_KEY_ID": "local-default",
    }
    passwords["DATABASE_URL"] = (
        "postgresql+psycopg://terranexus:"
        f"{passwords['POSTGRES_PASSWORD']}@localhost:5432/terranexus"
    )
    lines = EXAMPLE_PATH.read_text(encoding="utf-8").splitlines()
    updated = []
    written = set()
    for line in lines:
        key, separator, _ = line.partition("=")
        if separator and key in passwords:
            line = f"{key}={passwords[key]}"
            written.add(key)
        updated.append(line)

    missing = passwords.keys() - written
    if missing:
        raise ValueError(f"Missing environment keys in .env.example: {', '.join(sorted(missing))}")

    with ENV_PATH.open("x", encoding="utf-8", newline="\n") as env_file:
        env_file.write("\n".join(updated) + "\n")
    print("Created .env with unique local secrets; values were not displayed.")


if __name__ == "__main__":
    main()
