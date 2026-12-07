import json
import subprocess
import sys
from pathlib import Path
from functools import wraps

from flask import Blueprint, current_app, jsonify, request


BASE_DIR = Path(__file__).resolve().parents[2]
CLI_PATH = BASE_DIR / "src" / "cli" / "main.py"

api = Blueprint("api", __name__)


def execute_instruction(instruction, db, cli_runner):
    """Выполняет инструкцию через CLI и сохраняет результат."""

    input_data = {"file_path": instruction["input"]}
    result, error = cli_runner(input_data)

    if error:
        instruction["status"] = "failed"
        db.store_output({
            "instruction": instruction["uid"],
            "response": "",
            "status": "failed",
            "failure": error.get("error", "Ошибка CLI"),
        })
    else:
        instruction["status"] = "completed"
        db.store_output({
            "instruction": instruction["uid"],
            "response": json.dumps(result, ensure_ascii=False),
            "status": "completed",
            "failure": "",
        })


def require_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth = request.authorization

        if (
            auth is None
            or auth.username != current_app.config["API_USERNAME"]
            or auth.password != current_app.config["API_PASSWORD"]
        ):
            return jsonify({"error": "Unauthorized"}), 401

        return func(*args, **kwargs)

    return wrapper


def get_integer(value, name):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(
            f"Параметр {name} должен быть целым числом."
        )


def run_cli(input_data):
    process = subprocess.run(
        [sys.executable, str(CLI_PATH)],
        input=json.dumps(input_data),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=BASE_DIR,
    )

    if process.returncode != 0:
        try:
            error = json.loads(process.stderr)
        except json.JSONDecodeError:
            error = {"error": process.stderr.strip()}

        return None, error

    try:
        return json.loads(process.stdout), None
    except json.JSONDecodeError:
        return None, {"error": "CLI вернул некорректный JSON."}


@api.route(
    "/service/api/v2/store/member",
    methods=["POST"],
)
@require_auth
def store_member():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            {"error": "Ожидается JSON-объект."}
        ), 400

    return jsonify(current_app.storage.store_member(data)), 200


@api.route(
    "/service/api/v2/dump/member",
    methods=["GET"],
)
@require_auth
def dump_member():
    filters = request.args.to_dict()

    if "uid" in filters:
        try:
            filters["uid"] = get_integer(
                filters["uid"], "uid"
            )
        except ValueError as error:
            return jsonify({"error": str(error)}), 400

    return jsonify(current_app.storage.dump_member(filters)), 200


@api.route(
    "/service/api/v2/show/member",
    methods=["GET"],
)
@require_auth
def show_member():
    uid = request.args.get("uid")

    if uid is None:
        return jsonify({"error": "Не указан uid."}), 400

    try:
        uid = get_integer(uid, "uid")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    member = current_app.storage.show_member(uid)

    if member is None:
        return jsonify(
            {"error": "Пользователь не найден."}
        ), 404

    return jsonify(member), 200


@api.route(
    "/service/api/v2/adjust/member",
    methods=["POST"],
)
@require_auth
def adjust_member():
    uid = request.args.get("uid")

    if uid is None:
        return jsonify({"error": "Не указан uid."}), 400

    try:
        uid = get_integer(uid, "uid")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    data = request.args.to_dict()
    data.pop("uid", None)

    if not data:
        return jsonify(
            {"error": "Не указаны параметры для изменения."}
        ), 400

    member = current_app.storage.adjust_member(uid, data)

    if member is None:
        return jsonify(
            {"error": "Пользователь не найден."}
        ), 404

    return jsonify(member), 200


@api.route(
    "/service/api/v2/store/instruction",
    methods=["POST"],
)
@require_auth
def store_instruction():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            {"error": "Ожидается JSON-объект."}
        ), 400

    if data.get("member") is not None:
        try:
            data["member"] = get_integer(
                data["member"], "member"
            )
        except ValueError as error:
            return jsonify({"error": str(error)}), 400

    instruction = current_app.storage.store_instruction(data)

    if not current_app.config.get("TESTING", False):
        execute_instruction(instruction, current_app.storage, run_cli)
    return jsonify(instruction), 200


@api.route(
    "/service/api/v2/dump/instruction/<int:member>",
    methods=["GET"],
)
@require_auth
def dump_instruction(member):
    filters = request.args.to_dict()

    return jsonify(
        current_app.storage.dump_instruction(member, filters)
    ), 200


@api.route(
    "/service/api/v2/show/instruction",
    methods=["GET"],
)
@require_auth
def show_instruction():
    uid = request.args.get("uid")

    if uid is None:
        return jsonify({"error": "Не указан uid."}), 400

    try:
        uid = get_integer(uid, "uid")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    instruction = current_app.storage.show_instruction(uid)

    if instruction is None:
        return jsonify(
            {"error": "Задание не найдено."}
        ), 404

    return jsonify(instruction), 200


@api.route(
    "/service/api/v2/adjust/instruction",
    methods=["POST"],
)
@require_auth
def adjust_instruction():
    uid = request.args.get("uid")

    if uid is None:
        return jsonify({"error": "Не указан uid."}), 400

    try:
        uid = get_integer(uid, "uid")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    data = request.args.to_dict()
    data.pop("uid", None)

    if not data:
        return jsonify(
            {"error": "Не указаны параметры для изменения."}
        ), 400

    instruction = current_app.storage.adjust_instruction(uid, data)

    if instruction is None:
        return jsonify(
            {"error": "Задание не найдено."}
        ), 404

    return jsonify(instruction), 200


@api.route(
    "/service/api/v2/dump/output/<int:instruction>",
    methods=["GET"],
)
@require_auth
def dump_output(instruction):
    filters = request.args.to_dict()

    return jsonify(
        current_app.storage.dump_output(instruction, filters)
    ), 200


@api.route(
    "/service/api/v2/show/output",
    methods=["GET"],
)
@require_auth
def show_output():
    uid = request.args.get("uid")

    if uid is None:
        return jsonify({"error": "Не указан uid."}), 400

    try:
        uid = get_integer(uid, "uid")
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    output = current_app.storage.show_output(uid)

    if output is None:
        return jsonify(
            {"error": "Результат не найден."}
        ), 404

    return jsonify(output), 200


@api.route(
    "/service/api/v2/dump/report",
    methods=["GET"],
)
@require_auth
def dump_report():
    return jsonify(current_app.storage.dump_report()), 200
