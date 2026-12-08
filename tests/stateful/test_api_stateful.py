
from hypothesis import settings, strategies as st
from hypothesis.stateful import (
    RuleBasedStateMachine,
    Bundle,
    rule,
    invariant,
    initialize,
)

from src.api.app import create_app
from src.api.config import TestConfig
from src.api.client import APIClient

HTTP_OK = 200
HTTP_BAD_REQUEST = 400
HTTP_UNAUTHORIZED = 401
HTTP_NOT_FOUND = 404


class APIStateMachine(RuleBasedStateMachine):

    def __init__(self):
        super().__init__()

        self.app = create_app(TestConfig)
        self.app.config["TESTING"] = True

        self.http = self.app.test_client()
        self.api = APIClient(self.http)

        self.members = {}
        self.instructions = {}

    @initialize(
        platform=st.sampled_from(
            ["Windows", "Linux", "macOS", "Android"]
        ),
        user_agent=st.text(max_size=30),
        description=st.text(max_size=40),
    )
    def initialize_existing_instruction(
        self, platform, user_agent, description
    ):
        member_response = self.api.store_member({
            "platform": platform,
            "user_agent": user_agent,
        })

        assert member_response.status_code == HTTP_OK

        member = member_response.json
        member_uid = member["uid"]
        self.members[member_uid] = member

        instruction_response = self.api.store_instruction({
            "member": member_uid,
            "description": description,
            "input": "test.txt",
        })

        assert instruction_response.status_code == HTTP_OK

        instruction = instruction_response.json
        instruction_uid = instruction["uid"]
        self.instructions[instruction_uid] = instruction

        shown = self.api.show_instruction(instruction_uid)

        assert shown.status_code == HTTP_OK
        assert shown.json == instruction
    member_ids = Bundle("member_ids")
    instruction_ids = Bundle("instruction_ids")

    @rule(
        target=member_ids,
        platform=st.sampled_from(
            ["Windows", "Linux", "macOS", "Android"]
        ),
        user_agent=st.text(max_size=30),
    )
    def store_member(self, platform, user_agent):
        response = self.api.store_member({
            "platform": platform,
            "user_agent": user_agent,
        })

        assert response.status_code == HTTP_OK

        member = response.json
        uid = member["uid"]
        self.members[uid] = member

        return uid

    @rule(
        uid=member_ids,
        platform=st.sampled_from(
            ["Windows", "Linux", "macOS", "Android"]
        ),
    )
    def adjust_member(self, uid, platform):
        response = self.api.adjust_member(
            uid,
            {"platform": platform},
        )

        assert response.status_code == HTTP_OK
        assert response.json["platform"] == platform

        self.members[uid]["platform"] = platform

    @rule(uid=member_ids)
    def show_member(self, uid):
        response = self.api.show_member(uid)

        assert response.status_code == HTTP_OK
        assert response.json == self.members[uid]

    @rule()
    def dump_members(self):
        response = self.api.dump_member()

        assert response.status_code == HTTP_OK

        actual = {
            member["uid"]: member
            for member in response.json
        }

        assert actual == self.members

    @rule()
    def store_member_invalid_json(self):
        response = self.http.post(
            "/service/api/v2/store/member",
            data="not-json",
            content_type="application/json",
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def dump_member_invalid_uid(self):
        response = self.api.dump_member({"uid": "abc"})
        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def show_member_without_uid(self):
        response = self.http.get(
            "/service/api/v2/show/member",
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def show_member_invalid_uid(self):
        response = self.api.show_member("abc")
        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def show_missing_member(self):
        response = self.api.show_member(999999)
        assert response.status_code == HTTP_NOT_FOUND

    @rule()
    def adjust_member_without_uid(self):
        response = self.http.post(
            "/service/api/v2/adjust/member",
            query_string={"platform": "Linux"},
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def adjust_member_invalid_uid(self):
        response = self.http.post(
            "/service/api/v2/adjust/member",
            query_string={
                "uid": "abc",
                "platform": "Linux",
            },
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def adjust_member_without_changes(self):
        response = self.http.post(
            "/service/api/v2/adjust/member",
            query_string={"uid": 1},
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def adjust_missing_member(self):
        response = self.api.adjust_member(
            999999,
            {"platform": "Linux"},
        )

        assert response.status_code == HTTP_NOT_FOUND

    @rule(
        target=instruction_ids,
        member_uid=member_ids,
        description=st.text(max_size=40),
    )
    def store_instruction(self, member_uid, description):
        response = self.api.store_instruction({
            "member": member_uid,
            "description": description,
            "input": "test.txt",
        })

        assert response.status_code == HTTP_OK

        instruction = response.json
        uid = instruction["uid"]
        self.instructions[uid] = instruction

        return uid

    @rule(
        uid=instruction_ids,
        description=st.text(max_size=40),
    )
    def adjust_instruction(self, uid, description):
        response = self.api.adjust_instruction(
            uid,
            {"description": description},
        )

        assert response.status_code == HTTP_OK
        assert response.json["description"] == description

        self.instructions[uid]["description"] = description

    @rule(uid=instruction_ids)
    def show_instruction(self, uid):
        response = self.api.show_instruction(uid)

        assert response.status_code == HTTP_OK
        assert response.json == self.instructions[uid]

    @rule(member_uid=member_ids)
    def dump_instructions(self, member_uid):
        response = self.api.dump_instruction(member_uid)

        assert response.status_code == HTTP_OK

        expected = {
            uid: instruction
            for uid, instruction in self.instructions.items()
            if instruction["member"] == member_uid
        }

        actual = {
            instruction["uid"]: instruction
            for instruction in response.json
        }

        assert actual == expected

    @rule()
    def store_instruction_invalid_json(self):
        response = self.http.post(
            "/service/api/v2/store/instruction",
            data="not-json",
            content_type="application/json",
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def store_instruction_invalid_member(self):
        response = self.api.store_instruction({
            "member": "abc",
            "description": "Invalid member",
        })

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def show_instruction_without_uid(self):
        response = self.http.get(
            "/service/api/v2/show/instruction",
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def show_instruction_invalid_uid(self):
        response = self.api.show_instruction("abc")
        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def show_missing_instruction(self):
        response = self.api.show_instruction(999999)
        assert response.status_code == HTTP_NOT_FOUND

    @rule()
    def adjust_instruction_without_uid(self):
        response = self.http.post(
            "/service/api/v2/adjust/instruction",
            query_string={"description": "New"},
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def adjust_instruction_invalid_uid(self):
        response = self.http.post(
            "/service/api/v2/adjust/instruction",
            query_string={
                "uid": "abc",
                "description": "New",
            },
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def adjust_instruction_without_changes(self):
        response = self.http.post(
            "/service/api/v2/adjust/instruction",
            query_string={"uid": 1},
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def adjust_missing_instruction(self):
        response = self.api.adjust_instruction(
            999999,
            {"description": "New"},
        )

        assert response.status_code == HTTP_NOT_FOUND

    @rule(
        instruction_uid=instruction_ids,
        response_text=st.text(max_size=40),
    )
    def create_output(self, instruction_uid, response_text):
        self.app.storage.store_output({
            "instruction": instruction_uid,
            "response": response_text,
            "status": "completed",
        })

    @rule(instruction_uid=instruction_ids)
    def dump_outputs(self, instruction_uid):
        response = self.api.dump_output(instruction_uid)
        assert response.status_code == HTTP_OK

    @rule()
    def show_missing_output(self):
        response = self.api.show_output(999999)
        assert response.status_code == HTTP_NOT_FOUND

    @rule()
    def show_output_without_uid(self):
        response = self.http.get(
            "/service/api/v2/show/output",
            auth=("admin", "argon2-password"),
        )

        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def show_output_invalid_uid(self):
        response = self.api.show_output("abc")
        assert response.status_code == HTTP_BAD_REQUEST

    @rule()
    def unauthorized_request(self):
        response = self.http.get(
            "/service/api/v2/dump/report"
        )

        assert response.status_code == HTTP_UNAUTHORIZED

    @rule()
    def dump_report(self):
        response = self.api.dump_report()
        assert response.status_code == HTTP_OK

    @invariant()
    def all_members_are_accessible(self):
        for uid, expected in self.members.items():
            response = self.api.show_member(uid)

            assert response.status_code == HTTP_OK
            assert response.json == expected

    @invariant()
    def all_instructions_are_accessible(self):
        for uid, expected in self.instructions.items():
            response = self.api.show_instruction(uid)

            assert response.status_code == HTTP_OK
            assert response.json == expected


TestAPIStateMachine = APIStateMachine.TestCase

TestAPIStateMachine.settings = settings(
    max_examples=20,
    stateful_step_count=20,
    deadline=None,
)
