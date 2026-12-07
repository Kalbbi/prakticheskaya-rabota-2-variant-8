
from subprocess import CompletedProcess
from unittest.mock import patch

from hypothesis import settings, strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule

from src.api.app import create_app
from src.api.config import Config
from src.api.client import APIClient


class APIConfig(Config):
    TESTING = False


class APIStateMachine(RuleBasedStateMachine):

    def __init__(self):
        super().__init__()

        self.app = create_app(APIConfig)
        self.http = self.app.test_client()
        self.api = APIClient(self.http)

    @rule()
    def cli_success_without_member(self):
        process = CompletedProcess(
            args=[],
            returncode=0,
            stdout='{"algorithm": "Argon2id", "hash": "test-hash"}',
            stderr="",
        )

        with patch(
            "src.api.routes.subprocess.run",
            return_value=process,
        ):
            response = self.api.store_instruction({
                "input": "virtual.txt",
                "description": "Successful CLI task",
            })

        assert response.status_code == 200
        assert response.json["status"] == "completed"
        assert response.json["member"] is None

        instruction_uid = response.json["uid"]

        outputs = self.api.dump_output(instruction_uid)

        assert outputs.status_code == 200
        assert len(outputs.json) >= 1

        output_uid = outputs.json[-1]["uid"]

        output = self.api.show_output(output_uid)

        assert output.status_code == 200
        assert output.json["status"] == "completed"

    # Ошибка CLI: stderr СЃРѕРґРµСЂР¶РёС‚ РєРѕСЂСЂРµРєС‚РЅС‹Р№ JSON
    # СЃ РїРѕР»РµРј error.

    @rule()
    def cli_error_with_json(self):
        process = CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr='{"error": "CLI execution failed"}',
        )

        with patch(
            "src.api.routes.subprocess.run",
            return_value=process,
        ):
            response = self.api.store_instruction({
                "input": "virtual.txt",
                "description": "CLI error task",
            })

        assert response.status_code == 200
        assert response.json["status"] == "failed"

        outputs = self.api.dump_output(response.json["uid"])

        assert outputs.status_code == 200
        assert outputs.json[-1]["failure"] == "CLI execution failed"

    # Ошибка CLI: stderr РЅРµ СЏРІР»СЏРµС‚СЃСЏ JSON.

    @rule()
    def cli_error_with_invalid_json(self):
        process = CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="Unexpected CLI error",
        )

        with patch(
            "src.api.routes.subprocess.run",
            return_value=process,
        ):
            response = self.api.store_instruction({
                "input": "virtual.txt",
                "description": "Invalid stderr task",
            })

        assert response.status_code == 200
        assert response.json["status"] == "failed"

        outputs = self.api.dump_output(response.json["uid"])

        assert outputs.status_code == 200
        assert outputs.json[-1]["failure"] == "Unexpected CLI error"

    # Ошибка CLI: stderr СЏРІР»СЏРµС‚СЃСЏ JSON,
    # РЅРѕ РІ РЅС‘Рј РѕС‚СЃСѓС‚СЃС‚РІСѓРµС‚ РїРѕР»Рµ error.

    @rule()
    def cli_error_without_error_field(self):
        process = CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr='{"detail": "Unknown error"}',
        )

        with patch(
            "src.api.routes.subprocess.run",
            return_value=process,
        ):
            response = self.api.store_instruction({
                "input": "virtual.txt",
                "description": "Missing error field task",
            })

        assert response.status_code == 200
        assert response.json["status"] == "failed"

        outputs = self.api.dump_output(response.json["uid"])

        assert outputs.status_code == 200
        assert outputs.json[-1]["failure"] == "Ошибка CLI"

    # CLI Р·Р°РІРµСЂС€РёР»СЃСЏ СѓСЃРїРµС€РЅРѕ, РЅРѕ РІРµСЂРЅСѓР»
    # РЅРµРєРѕСЂСЂРµРєС‚РЅС‹Р№ JSON.

    @rule()
    def cli_success_with_invalid_stdout(self):
        process = CompletedProcess(
            args=[],
            returncode=0,
            stdout="This is not JSON",
            stderr="",
        )

        with patch(
            "src.api.routes.subprocess.run",
            return_value=process,
        ):
            response = self.api.store_instruction({
                "input": "virtual.txt",
                "description": "Invalid stdout task",
            })

        assert response.status_code == 200
        assert response.json["status"] == "failed"

        outputs = self.api.dump_output(response.json["uid"])

        assert outputs.status_code == 200
        assert outputs.json[-1]["status"] == "failed"

    # РЈСЃРїРµС€РЅРѕРµ РёР·РјРµРЅРµРЅРёРµ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ.

    @rule()
    def adjust_member_success(self):
        created = self.api.store_member({
            "platform": "Windows",
            "user_agent": "Hypothesis test",
        })

        assert created.status_code == 200

        uid = created.json["uid"]

        response = self.api.adjust_member(
            uid,
            {"platform": "Linux"},
        )

        assert response.status_code == 200
        assert response.json["platform"] == "Linux"

    # РЈСЃРїРµС€РЅРѕРµ РёР·РјРµРЅРµРЅРёРµ Р·Р°РґР°РЅРёСЏ.

    @rule()
    def adjust_instruction_success(self):
        process = CompletedProcess(
            args=[],
            returncode=0,
            stdout='{"hash": "test-hash"}',
            stderr="",
        )

        with patch(
            "src.api.routes.subprocess.run",
            return_value=process,
        ):
            created = self.api.store_instruction({
                "input": "virtual.txt",
                "description": "Before adjustment",
            })

        assert created.status_code == 200

        uid = created.json["uid"]

        response = self.api.adjust_instruction(
            uid,
            {"description": "After adjustment"},
        )

        assert response.status_code == 200
        assert response.json["description"] == "After adjustment"


TestAPIStateMachine = APIStateMachine.TestCase

TestAPIStateMachine.settings = settings(
    max_examples=10,
    stateful_step_count=10,
    deadline=None,
)


class DumpInstructionStateMachine(RuleBasedStateMachine):

    def __init__(self):
        super().__init__()

        self.app = create_app(APIConfig)
        self.http = self.app.test_client()
        self.api = APIClient(self.http)

    @rule(
        member_uid=st.integers(
            min_value=1,
            max_value=100000
        )
    )
    def dump_instruction_generated(self, member_uid):
        response = self.api.dump_instruction(member_uid)

        assert response.status_code == 200
        assert isinstance(response.json, list)


TestDumpInstruction = DumpInstructionStateMachine.TestCase

TestDumpInstruction.settings = settings(
    max_examples=10,
    stateful_step_count=1,
    deadline=None,
)
