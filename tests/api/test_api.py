
import pytest

from src.api.app import create_app
from src.api.config import TestConfig

HTTP_OK = 200
HTTP_BAD_REQUEST = 400
HTTP_UNAUTHORIZED = 401
HTTP_NOT_FOUND = 404


def auth():
    return ("admin", "argon2-password")


@pytest.fixture
def client():
    app = create_app(TestConfig)
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


def test_unauthorized_access(client):
    response = client.get(
        "/service/api/v2/dump/report"
    )

    assert response.status_code == HTTP_UNAUTHORIZED


def test_store_and_show_member(client):
    response = client.post(
        "/service/api/v2/store/member",
        json={
            "uid": 1,
            "platform": "Windows",
            "user_agent": "Test Browser",
        },
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert response.json["uid"] == 1

    response = client.get(
        "/service/api/v2/show/member",
        query_string={"uid": 1},
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert response.json["platform"] == "Windows"


def test_adjust_member(client):
    client.post(
        "/service/api/v2/store/member",
        json={"uid": 1, "platform": "Windows"},
        auth=auth(),
    )

    response = client.post(
        "/service/api/v2/adjust/member",
        query_string={
            "uid": 1,
            "platform": "Linux",
        },
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert response.json["platform"] == "Linux"


def test_store_and_show_instruction(client):
    response = client.post(
        "/service/api/v2/store/instruction",
        json={
            "uid": 1,
            "description": "Test instruction",
            "input": "test.txt",
        },
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert response.json["uid"] == 1

    response = client.get(
        "/service/api/v2/show/instruction",
        query_string={"uid": 1},
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert response.json["description"] == "Test instruction"


def test_dump_instruction(client):
    client.post(
        "/service/api/v2/store/member",
        json={
            "uid": 10,
            "platform": "Windows",
            "user_agent": "Test Browser",
        },
        auth=auth(),
    )

    client.post(
        "/service/api/v2/store/instruction",
        json={
            "uid": 1,
            "member": 10,
            "description": "Test",
        },
        auth=auth(),
    )

    response = client.get(
        "/service/api/v2/dump/instruction/10",
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert len(response.json) == 1


def test_adjust_instruction(client):
    client.post(
        "/service/api/v2/store/instruction",
        json={"uid": 1, "description": "Old"},
        auth=auth(),
    )

    response = client.post(
        "/service/api/v2/adjust/instruction",
        query_string={
            "uid": 1,
            "description": "New",
        },
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert response.json["description"] == "New"


def test_dump_and_show_output(client):
    client.post(
        "/service/api/v2/store/instruction",
        json={"uid": 1, "description": "Test"},
        auth=auth(),
    )

    client.application.storage.store_output({
        "uid": 1,
        "instruction": 1,
        "response": "Result",
        "status": "completed",
    })

    response = client.get(
        "/service/api/v2/dump/output/1",
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert len(response.json) == 1

    response = client.get(
        "/service/api/v2/show/output",
        query_string={"uid": 1},
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert response.json["response"] == "Result"


def test_dump_report(client):
    client.post(
        "/service/api/v2/store/member",
        json={
            "uid": 1,
            "time": 2000000000,
            "user_agent": "Test Browser",
        },
        auth=auth(),
    )

    client.post(
        "/service/api/v2/store/instruction",
        json={
            "uid": 1,
            "member": 1,
            "description": "Report test",
        },
        auth=auth(),
    )

    response = client.get(
        "/service/api/v2/dump/report",
        auth=auth(),
    )

    assert response.status_code == HTTP_OK
    assert len(response.json) == 1
    assert response.json[0]["description"] == "Report test"


def test_missing_member(client):
    response = client.get(
        "/service/api/v2/show/member",
        query_string={"uid": 999},
        auth=auth(),
    )

    assert response.status_code == HTTP_NOT_FOUND


def test_missing_instruction(client):
    response = client.get(
        "/service/api/v2/show/instruction",
        query_string={"uid": 999},
        auth=auth(),
    )

    assert response.status_code == HTTP_NOT_FOUND


def test_missing_output(client):
    response = client.get(
        "/service/api/v2/show/output",
        query_string={"uid": 999},
        auth=auth(),
    )

    assert response.status_code == HTTP_NOT_FOUND


def test_store_member_invalid_json_type(client):
    response = client.post(
        "/service/api/v2/store/member",
        json=["invalid", "data"],
        auth=auth(),
    )

    assert response.status_code == HTTP_BAD_REQUEST
    assert "error" in response.json
