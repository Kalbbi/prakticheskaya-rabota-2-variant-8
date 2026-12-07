
from datetime import datetime, timezone


class Storage:
    def __init__(self):
        self.members = {}
        self.instructions = {}
        self.outputs = {}

    @staticmethod
    def current_time():
        return int(datetime.now(timezone.utc).timestamp())

    @staticmethod
    def matches_filters(item, filters):
        for key, value in filters.items():
            if key not in item:
                return False

            if str(item[key]) != str(value):
                return False

        return True

    @staticmethod
    def convert_numeric_fields(data, fields):
        result = data.copy()

        for field in fields:
            if field in result:
                try:
                    result[field] = int(result[field])
                except (TypeError, ValueError):
                    pass

        return result

    def store_member(self, data):
        data = self.convert_numeric_fields(
            data, ["uid", "time"]
        )

        uid = data.get("uid")

        if uid is None:
            uid = max(self.members.keys(), default=0) + 1

        member = {
            "uid": uid,
            "time": data.get("time", self.current_time()),
            "platform": data.get("platform", ""),
            "user_agent": data.get("user_agent", ""),
        }

        self.members[uid] = member
        return member

    def dump_member(self, filters):
        return [
            member
            for member in self.members.values()
            if self.matches_filters(member, filters)
        ]

    def show_member(self, uid):
        return self.members.get(uid)

    def adjust_member(self, uid, data):
        member = self.members.get(uid)

        if member is None:
            return None

        data = self.convert_numeric_fields(data, ["time"])
        member.update(data)
        member["uid"] = uid

        return member

    def store_instruction(self, data):
        data = self.convert_numeric_fields(
            data, ["uid", "time", "member", "started"]
        )

        uid = data.get("uid")

        if uid is None:
            uid = max(self.instructions.keys(), default=0) + 1

        instruction = {
            "uid": uid,
            "time": data.get("time", self.current_time()),
            "input": data.get("input", ""),
            "member": data.get("member"),
            "description": data.get("description", ""),
            "tags": data.get("tags", ""),
            "status": data.get("status", "pending"),
            "started": data.get("started", 0),
        }

        self.instructions[uid] = instruction
        return instruction

    def dump_instruction(self, member_uid, filters=None):
        if filters is None:
            filters = {}

        return [
            instruction
            for instruction in self.instructions.values()
            if (
                instruction["member"] == member_uid
                and self.matches_filters(instruction, filters)
            )
        ]

    def show_instruction(self, uid):
        return self.instructions.get(uid)

    def adjust_instruction(self, uid, data):
        instruction = self.instructions.get(uid)

        if instruction is None:
            return None

        data = self.convert_numeric_fields(
            data, ["time", "member", "started"]
        )
        instruction.update(data)
        instruction["uid"] = uid

        return instruction

    def store_output(self, data):
        data = self.convert_numeric_fields(
            data, ["uid", "time", "instruction"]
        )

        uid = data.get("uid")

        if uid is None:
            uid = max(self.outputs.keys(), default=0) + 1

        output = {
            "uid": uid,
            "time": data.get("time", self.current_time()),
            "response": data.get("response", ""),
            "status": data.get("status", ""),
            "failure": data.get("failure", ""),
            "instruction": data.get("instruction"),
        }

        self.outputs[uid] = output
        return output

    def dump_output(self, instruction_uid, filters=None):
        if filters is None:
            filters = {}

        return [
            output
            for output in self.outputs.values()
            if (
                output["instruction"] == instruction_uid
                and self.matches_filters(output, filters)
            )
        ]

    def show_output(self, uid):
        return self.outputs.get(uid)

    def dump_report(self, now=None):
        if now is None:
            now = self.current_time()

        result = []

        for instruction in self.instructions.values():
            member = self.members.get(instruction["member"])

            if member and member["time"] > now - 9 * 60:
                result.append({
                    "description": instruction["description"],
                    "user_agent": member["user_agent"],
                })

        return result
