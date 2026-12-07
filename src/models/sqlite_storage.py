
from datetime import datetime, timezone

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    ForeignKey,
)
from sqlalchemy.orm import declarative_base, sessionmaker


Base = declarative_base()


class Member(Base):
    __tablename__ = "members"

    uid = Column(Integer, primary_key=True, autoincrement=True)
    time = Column(Integer, nullable=False)
    platform = Column(String, default="")
    user_agent = Column(String, default="")


class Instruction(Base):
    __tablename__ = "instructions"

    uid = Column(Integer, primary_key=True, autoincrement=True)
    time = Column(Integer, nullable=False)
    input = Column(String, default="")
    member = Column(Integer, ForeignKey("members.uid"), nullable=True)
    description = Column(String, default="")
    tags = Column(String, default="")
    status = Column(String, default="pending")
    started = Column(Integer, default=0)


class Output(Base):
    __tablename__ = "outputs"

    uid = Column(Integer, primary_key=True, autoincrement=True)
    time = Column(Integer, nullable=False)
    response = Column(String, default="")
    status = Column(String, default="")
    failure = Column(String, default="")
    instruction = Column(
        Integer,
        ForeignKey("instructions.uid"),
        nullable=True,
    )


class SQLiteStorage:
    def __init__(self, database_url="sqlite:///argon2_api.db"):
        self.engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False}
            if database_url.startswith("sqlite")
            else {},
        )

        if database_url.startswith("sqlite"):
            from sqlalchemy import event

            @event.listens_for(self.engine, "connect")
            def enable_foreign_keys(connection, record):
                cursor = connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        Base.metadata.create_all(self.engine)

        self.Session = sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
        )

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

    @staticmethod
    def to_dict(record):
        if record is None:
            return None

        return {
            column.name: getattr(record, column.name)
            for column in record.__table__.columns
        }

    def store_member(self, data):
        data = self.convert_numeric_fields(data, ["uid", "time"])

        member = Member(
            uid=data.get("uid"),
            time=data.get("time", self.current_time()),
            platform=data.get("platform", ""),
            user_agent=data.get("user_agent", ""),
        )

        with self.Session() as session:
            session.add(member)
            session.commit()
            session.refresh(member)
            return self.to_dict(member)

    def dump_member(self, filters):
        with self.Session() as session:
            records = session.query(Member).all()
            return [
                self.to_dict(record)
                for record in records
                if self.matches_filters(self.to_dict(record), filters)
            ]

    def show_member(self, uid):
        with self.Session() as session:
            return self.to_dict(
                session.get(Member, uid)
            )

    def adjust_member(self, uid, data):
        data = self.convert_numeric_fields(data, ["time"])

        with self.Session() as session:
            member = session.get(Member, uid)

            if member is None:
                return None

            for key, value in data.items():
                if key in ("time", "platform", "user_agent"):
                    setattr(member, key, value)

            session.commit()
            session.refresh(member)
            return self.to_dict(member)

    def store_instruction(self, data):
        data = self.convert_numeric_fields(
            data, ["uid", "time", "member", "started"]
        )

        instruction = Instruction(
            uid=data.get("uid"),
            time=data.get("time", self.current_time()),
            input=data.get("input", ""),
            member=data.get("member"),
            description=data.get("description", ""),
            tags=data.get("tags", ""),
            status=data.get("status", "pending"),
            started=data.get("started", 0),
        )

        with self.Session() as session:
            session.add(instruction)
            session.commit()
            session.refresh(instruction)
            return self.to_dict(instruction)

    def dump_instruction(self, member_uid, filters=None):
        filters = filters or {}

        with self.Session() as session:
            records = session.query(Instruction).filter(
                Instruction.member == member_uid
            ).all()

            return [
                self.to_dict(record)
                for record in records
                if self.matches_filters(self.to_dict(record), filters)
            ]

    def show_instruction(self, uid):
        with self.Session() as session:
            return self.to_dict(
                session.get(Instruction, uid)
            )

    def adjust_instruction(self, uid, data):
        data = self.convert_numeric_fields(
            data, ["time", "member", "started"]
        )

        with self.Session() as session:
            instruction = session.get(Instruction, uid)

            if instruction is None:
                return None

            allowed_fields = (
                "time",
                "input",
                "member",
                "description",
                "tags",
                "status",
                "started",
            )

            for key, value in data.items():
                if key in allowed_fields:
                    setattr(instruction, key, value)

            session.commit()
            session.refresh(instruction)
            return self.to_dict(instruction)

    def store_output(self, data):
        data = self.convert_numeric_fields(
            data, ["uid", "time", "instruction"]
        )

        output = Output(
            uid=data.get("uid"),
            time=data.get("time", self.current_time()),
            response=data.get("response", ""),
            status=data.get("status", ""),
            failure=data.get("failure", ""),
            instruction=data.get("instruction"),
        )

        with self.Session() as session:
            session.add(output)
            session.commit()
            session.refresh(output)
            return self.to_dict(output)

    def dump_output(self, instruction_uid, filters=None):
        filters = filters or {}

        with self.Session() as session:
            records = session.query(Output).filter(
                Output.instruction == instruction_uid
            ).all()

            return [
                self.to_dict(record)
                for record in records
                if self.matches_filters(self.to_dict(record), filters)
            ]

    def show_output(self, uid):
        with self.Session() as session:
            return self.to_dict(
                session.get(Output, uid)
            )

    def dump_report(self, now=None):
        if now is None:
            now = self.current_time()

        with self.Session() as session:
            records = session.query(
                Instruction.description,
                Member.user_agent,
            ).join(
                Member,
                Instruction.member == Member.uid,
            ).filter(
                Member.time > now - 9 * 60
            ).all()

            return [
                {
                    "description": description,
                    "user_agent": user_agent,
                }
                for description, user_agent in records
            ]
