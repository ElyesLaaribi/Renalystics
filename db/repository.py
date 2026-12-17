"""Read and write users and assessments."""

from datetime import timezone

from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from db.database import Assessment, User
from services.records import AssessmentRecord, NewAssessment


class UserExistsError(ValueError):
    pass


def add_user(engine: Engine, username: str, password_hash: str) -> None:
    with Session(engine) as session:
        if session.scalar(select(User).where(User.username == username)) is not None:
            raise UserExistsError(username)
        session.add(User(username=username, password_hash=password_hash))
        session.commit()


def get_password_hash(engine: Engine, username: str) -> str | None:
    with Session(engine) as session:
        return session.scalar(select(User.password_hash).where(User.username == username))


def _to_record(row: Assessment, doctor: str) -> AssessmentRecord:
    created_at = row.created_at
    if created_at.tzinfo is None:
        # SQLite drops the offset; values are always written in UTC.
        created_at = created_at.replace(tzinfo=timezone.utc)
    return AssessmentRecord(
        id=row.id,
        created_at=created_at,
        patient_id=row.patient_id,
        doctor=doctor,
        values=row.values,
        label=row.label,
        predicted_class=row.predicted_class,
        probability_ckd=row.probability_ckd,
        model_name=row.model_name,
        missing_fields=row.missing_fields,
        factors=row.factors,
    )


def save_assessment(engine: Engine, new: NewAssessment) -> AssessmentRecord:
    with Session(engine) as session:
        doctor_id = session.scalar(select(User.id).where(User.username == new.doctor))
        if doctor_id is None:
            raise ValueError(f"Unknown doctor account: {new.doctor}")
        row = Assessment(
            patient_id=new.patient_id,
            doctor_id=doctor_id,
            values=new.values,
            label=new.label,
            predicted_class=new.predicted_class,
            probability_ckd=new.probability_ckd,
            model_name=new.model_name,
            missing_fields=new.missing_fields,
            factors=[factor.model_dump() for factor in new.factors],
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return _to_record(row, new.doctor)


def get_assessment(engine: Engine, assessment_id: int) -> AssessmentRecord | None:
    with Session(engine) as session:
        found = session.execute(
            select(Assessment, User.username)
            .join(User, Assessment.doctor_id == User.id)
            .where(Assessment.id == assessment_id)
        ).first()
        return None if found is None else _to_record(*found)


def list_patients(engine: Engine) -> list[str]:
    with Session(engine) as session:
        rows = session.scalars(
            select(Assessment.patient_id).distinct().order_by(Assessment.patient_id)
        )
        return list(rows)


def list_assessments(engine: Engine, patient_id: str) -> list[AssessmentRecord]:
    """Oldest first, so charts read left to right in time."""

    with Session(engine) as session:
        rows = session.execute(
            select(Assessment, User.username)
            .join(User, Assessment.doctor_id == User.id)
            .where(Assessment.patient_id == patient_id)
            .order_by(Assessment.created_at, Assessment.id)
        ).all()
        return [_to_record(row, doctor) for row, doctor in rows]
