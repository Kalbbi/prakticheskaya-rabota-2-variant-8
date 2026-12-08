
import json
import secrets
import sys
from pathlib import Path

from argon2.low_level import Type, hash_secret_raw
MIN_SALT_LENGTH = 8


def get_salt(salt_hex: str | None = None) -> bytes:
    """Создаёт соль или проверяет переданное значение."""

    if salt_hex is None:
        return secrets.token_bytes(16)

    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError as error:
        raise ValueError(
            "Соль должна быть записана в шестнадцатеричном формате."
        ) from error

    if len(salt) < MIN_SALT_LENGTH:
        raise ValueError(
            "Длина соли должна быть не менее 8 байт."
        )

    return salt


def calculate_hash(file_path: str, salt_hex: str | None = None) -> dict:
    """Вычисляет хеш-сумму файла с использованием Argon2id."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    file_data = path.read_bytes()
    salt = get_salt(salt_hex)

    time_cost = 3
    memory_cost = 65536
    parallelism = 4
    hash_length = 32

    result = hash_secret_raw(
        secret=file_data,
        salt=salt,
        time_cost=time_cost,
        memory_cost=memory_cost,
        parallelism=parallelism,
        hash_len=hash_length,
        type=Type.ID,
    )

    return {
        "algorithm": "Argon2id",
        "file": path.name,
        "hash": result.hex(),
        "salt": salt.hex(),
        "parameters": {
            "time_cost": time_cost,
            "memory_cost": memory_cost,
            "parallelism": parallelism,
            "hash_length": hash_length,
        },
    }


def main() -> int:
    """Читает JSON из stdin и выводит результат в stdout."""

    try:
        input_data = json.load(sys.stdin)

        if not isinstance(input_data, dict):
            raise ValueError("Входные данные должны быть JSON-объектом.")

        file_path = input_data.get("file_path")

        if not isinstance(file_path, str) or not file_path.strip():
            raise ValueError("Необходимо указать file_path.")

        salt_hex = input_data.get("salt")

        if salt_hex is not None and not isinstance(salt_hex, str):
            raise ValueError("Параметр salt должен быть строкой.")

        result = calculate_hash(file_path, salt_hex)

        json.dump(result, sys.stdout, ensure_ascii=False, indent=4)
        sys.stdout.write("\n")

        return 0

    except (
        json.JSONDecodeError,
        ValueError,
        FileNotFoundError,
        OSError,
    ) as error:
        print(
            json.dumps({"error": str(error)}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
