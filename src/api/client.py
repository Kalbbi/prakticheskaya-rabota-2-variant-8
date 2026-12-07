
class APIClient:
    BASE_URL = "/service/api/v2"

    def __init__(self, client, username="admin",
                 password="argon2-password"):
        self.client = client
        self.auth = (username, password)

    def store_member(self, data):
        return self.client.post(
            f"{self.BASE_URL}/store/member",
            json=data,
            auth=self.auth,
        )

    def dump_member(self, filters=None):
        return self.client.get(
            f"{self.BASE_URL}/dump/member",
            query_string=filters or {},
            auth=self.auth,
        )

    def show_member(self, uid):
        return self.client.get(
            f"{self.BASE_URL}/show/member",
            query_string={"uid": uid},
            auth=self.auth,
        )

    def adjust_member(self, uid, data):
        params = {"uid": uid, **data}

        return self.client.post(
            f"{self.BASE_URL}/adjust/member",
            query_string=params,
            auth=self.auth,
        )

    def store_instruction(self, data):
        return self.client.post(
            f"{self.BASE_URL}/store/instruction",
            json=data,
            auth=self.auth,
        )

    def dump_instruction(self, member_uid, filters=None):
        return self.client.get(
            f"{self.BASE_URL}/dump/instruction/{member_uid}",
            query_string=filters or {},
            auth=self.auth,
        )

    def show_instruction(self, uid):
        return self.client.get(
            f"{self.BASE_URL}/show/instruction",
            query_string={"uid": uid},
            auth=self.auth,
        )

    def adjust_instruction(self, uid, data):
        params = {"uid": uid, **data}

        return self.client.post(
            f"{self.BASE_URL}/adjust/instruction",
            query_string=params,
            auth=self.auth,
        )

    def dump_output(self, instruction_uid, filters=None):
        return self.client.get(
            f"{self.BASE_URL}/dump/output/{instruction_uid}",
            query_string=filters or {},
            auth=self.auth,
        )

    def show_output(self, uid):
        return self.client.get(
            f"{self.BASE_URL}/show/output",
            query_string={"uid": uid},
            auth=self.auth,
        )

    def dump_report(self):
        return self.client.get(
            f"{self.BASE_URL}/dump/report",
            auth=self.auth,
        )
