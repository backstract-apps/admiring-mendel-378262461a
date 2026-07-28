from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """bPwy_n-UtTJ0kMIjQoTHPTFbAkHVGo5MRT4B5mpbCXI="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJwcmFkaGFuc25laGFzaGlzaDRAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiYmJmYmU5OTJjYTY5NGQ3MTlhNzU2NDZlMmJhZWUxNjYiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAicHJhZGhhblNuZWhhc2hpc2giLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODU4NTUyMTcsICJleHBpcnlfdGltZSI6IDE3ODU4NTUyMTd9I0Hpr04LjslTCV7HDEDOfDLvbGwj3x-rwEuNMUEhmYj3g_ZpHnkKAcXmlAka7MwRvCp3j4MCM83CmPRZBcTRDQ",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_e510e8fd27e0422f9e112169abdcd881",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def delete_staff_profile_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StaffProfile)
    query = query.filter(and_(models.StaffProfile.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        staff_profile_deleted = record_to_delete.to_dict()
    else:
        staff_profile_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_profile_deleted": staff_profile_deleted},
    }
    return res


async def delete_attendance_log_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AttendanceLog)
    query = query.filter(and_(models.AttendanceLog.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        attendance_log_deleted = record_to_delete.to_dict()
    else:
        attendance_log_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_log_deleted": attendance_log_deleted},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """bPwy_n-UtTJ0kMIjQoTHPTFbAkHVGo5MRT4B5mpbCXI="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def delete_academic_semester_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AcademicSemester)
    query = query.filter(and_(models.AcademicSemester.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        academic_semester_deleted = record_to_delete.to_dict()
    else:
        academic_semester_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"academic_semester_deleted": academic_semester_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_college_student(
    request: Request,
    db: Session,
):

    query = db.query(models.CollegeStudent)

    college_student_all = query.all()
    college_student_all = (
        [new_data.to_dict() for new_data in college_student_all]
        if college_student_all
        else college_student_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"college_student_all": college_student_all},
    }
    return res


async def get_college_student_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CollegeStudent)
    query = query.filter(and_(models.CollegeStudent.id == id))

    college_student_one = query.first()

    college_student_one = (
        (
            college_student_one.to_dict()
            if hasattr(college_student_one, "to_dict")
            else vars(college_student_one)
        )
        if college_student_one
        else college_student_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"college_student_one": college_student_one},
    }
    return res


async def post_college_student(
    request: Request,
    db: Session,
    raw_data: schemas.PostCollegeStudent,
):
    full_name: str = raw_data.full_name
    roll_number: str = raw_data.roll_number
    course: str = raw_data.course
    academic_year: Union[int, float] = raw_data.academic_year
    face_encoding: str = raw_data.face_encoding
    public_token: str = raw_data.public_token
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "course": course,
        "full_name": full_name,
        "roll_number": roll_number,
        "public_token": public_token,
        "academic_year": academic_year,
        "created_at_dt": created_at_dt,
        "face_encoding": face_encoding,
        "updated_at_dt": updated_at_dt,
    }
    new_college_student = models.CollegeStudent(**record_to_be_added)
    db.add(new_college_student)
    db.commit()
    db.refresh(new_college_student)
    college_student_inserted_record = new_college_student.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"college_student_inserted_record": college_student_inserted_record},
    }
    return res


async def put_college_student_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCollegeStudentId,
):
    id: str = raw_data.id
    full_name: str = raw_data.full_name
    roll_number: str = raw_data.roll_number
    course: str = raw_data.course
    academic_year: Union[int, float] = raw_data.academic_year
    face_encoding: str = raw_data.face_encoding
    public_token: str = raw_data.public_token
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.CollegeStudent)
    query = query.filter(and_(models.CollegeStudent.id == id))
    college_student_edited_record = query.first()

    if college_student_edited_record:
        for key, value in {
            "id": id,
            "course": course,
            "full_name": full_name,
            "roll_number": roll_number,
            "public_token": public_token,
            "academic_year": academic_year,
            "created_at_dt": created_at_dt,
            "face_encoding": face_encoding,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(college_student_edited_record, key, value)

        db.commit()

        db.refresh(college_student_edited_record)

        college_student_edited_record = (
            college_student_edited_record.to_dict()
            if hasattr(college_student_edited_record, "to_dict")
            else vars(college_student_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"college_student_edited_record": college_student_edited_record},
    }
    return res


async def delete_college_student_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CollegeStudent)
    query = query.filter(and_(models.CollegeStudent.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        college_student_deleted = record_to_delete.to_dict()
    else:
        college_student_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"college_student_deleted": college_student_deleted},
    }
    return res


async def get_staff_profile(
    request: Request,
    db: Session,
):

    query = db.query(models.StaffProfile)

    staff_profile_all = query.all()
    staff_profile_all = (
        [new_data.to_dict() for new_data in staff_profile_all]
        if staff_profile_all
        else staff_profile_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_profile_all": staff_profile_all},
    }
    return res


async def get_staff_profile_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StaffProfile)
    query = query.filter(and_(models.StaffProfile.id == id))

    staff_profile_one = query.first()

    staff_profile_one = (
        (
            staff_profile_one.to_dict()
            if hasattr(staff_profile_one, "to_dict")
            else vars(staff_profile_one)
        )
        if staff_profile_one
        else staff_profile_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_profile_one": staff_profile_one},
    }
    return res


async def post_staff_profile(
    request: Request,
    db: Session,
    raw_data: schemas.PostStaffProfile,
):
    user_id: Union[int, float] = raw_data.user_id
    role: str = raw_data.role
    department: str = raw_data.department
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "role": role,
        "user_id": user_id,
        "department": department,
        "created_at_dt": created_at_dt,
    }
    new_staff_profile = models.StaffProfile(**record_to_be_added)
    db.add(new_staff_profile)
    db.commit()
    db.refresh(new_staff_profile)
    staff_profile_inserted_record = new_staff_profile.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_profile_inserted_record": staff_profile_inserted_record},
    }
    return res


async def put_staff_profile_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutStaffProfileId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    role: str = raw_data.role
    department: str = raw_data.department
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.StaffProfile)
    query = query.filter(and_(models.StaffProfile.id == id))
    staff_profile_edited_record = query.first()

    if staff_profile_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "user_id": user_id,
            "department": department,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(staff_profile_edited_record, key, value)

        db.commit()

        db.refresh(staff_profile_edited_record)

        staff_profile_edited_record = (
            staff_profile_edited_record.to_dict()
            if hasattr(staff_profile_edited_record, "to_dict")
            else vars(staff_profile_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"staff_profile_edited_record": staff_profile_edited_record},
    }
    return res


async def get_academic_semester(
    request: Request,
    db: Session,
):

    query = db.query(models.AcademicSemester)

    academic_semester_all = query.all()
    academic_semester_all = (
        [new_data.to_dict() for new_data in academic_semester_all]
        if academic_semester_all
        else academic_semester_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"academic_semester_all": academic_semester_all},
    }
    return res


async def get_academic_semester_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AcademicSemester)
    query = query.filter(and_(models.AcademicSemester.id == id))

    academic_semester_one = query.first()

    academic_semester_one = (
        (
            academic_semester_one.to_dict()
            if hasattr(academic_semester_one, "to_dict")
            else vars(academic_semester_one)
        )
        if academic_semester_one
        else academic_semester_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"academic_semester_one": academic_semester_one},
    }
    return res


async def post_academic_semester(
    request: Request,
    db: Session,
    raw_data: schemas.PostAcademicSemester,
):
    semester_name: str = raw_data.semester_name
    start_date_dt: str = convert_to_datetime(raw_data.start_date_dt)
    end_date_dt: str = convert_to_datetime(raw_data.end_date_dt)
    total_scheduled_classes: Union[int, float] = raw_data.total_scheduled_classes
    course: str = raw_data.course
    is_locked: Union[int, float] = raw_data.is_locked
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "course": course,
        "is_locked": is_locked,
        "end_date_dt": end_date_dt,
        "created_at_dt": created_at_dt,
        "semester_name": semester_name,
        "start_date_dt": start_date_dt,
        "updated_at_dt": updated_at_dt,
        "total_scheduled_classes": total_scheduled_classes,
    }
    new_academic_semester = models.AcademicSemester(**record_to_be_added)
    db.add(new_academic_semester)
    db.commit()
    db.refresh(new_academic_semester)
    academic_semester_inserted_record = new_academic_semester.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "academic_semester_inserted_record": academic_semester_inserted_record
        },
    }
    return res


async def put_academic_semester_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAcademicSemesterId,
):
    id: str = raw_data.id
    semester_name: str = raw_data.semester_name
    start_date_dt: str = convert_to_datetime(raw_data.start_date_dt)
    end_date_dt: str = convert_to_datetime(raw_data.end_date_dt)
    total_scheduled_classes: Union[int, float] = raw_data.total_scheduled_classes
    course: str = raw_data.course
    is_locked: Union[int, float] = raw_data.is_locked
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.AcademicSemester)
    query = query.filter(and_(models.AcademicSemester.id == id))
    academic_semester_edited_record = query.first()

    if academic_semester_edited_record:
        for key, value in {
            "id": id,
            "course": course,
            "is_locked": is_locked,
            "end_date_dt": end_date_dt,
            "created_at_dt": created_at_dt,
            "semester_name": semester_name,
            "start_date_dt": start_date_dt,
            "updated_at_dt": updated_at_dt,
            "total_scheduled_classes": total_scheduled_classes,
        }.items():
            setattr(academic_semester_edited_record, key, value)

        db.commit()

        db.refresh(academic_semester_edited_record)

        academic_semester_edited_record = (
            academic_semester_edited_record.to_dict()
            if hasattr(academic_semester_edited_record, "to_dict")
            else vars(academic_semester_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"academic_semester_edited_record": academic_semester_edited_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def get_attendance_log(
    request: Request,
    db: Session,
):

    query = db.query(models.AttendanceLog)

    attendance_log_all = query.all()
    attendance_log_all = (
        [new_data.to_dict() for new_data in attendance_log_all]
        if attendance_log_all
        else attendance_log_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_log_all": attendance_log_all},
    }
    return res


async def get_attendance_log_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AttendanceLog)
    query = query.filter(and_(models.AttendanceLog.id == id))

    attendance_log_one = query.first()

    attendance_log_one = (
        (
            attendance_log_one.to_dict()
            if hasattr(attendance_log_one, "to_dict")
            else vars(attendance_log_one)
        )
        if attendance_log_one
        else attendance_log_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_log_one": attendance_log_one},
    }
    return res


async def post_attendance_log(
    request: Request,
    db: Session,
    raw_data: schemas.PostAttendanceLog,
):
    student_id: Union[int, float] = raw_data.student_id
    semester_id: Union[int, float] = raw_data.semester_id
    session_date_dt: str = convert_to_datetime(raw_data.session_date_dt)
    session_time_dt: str = convert_to_datetime(raw_data.session_time_dt)
    status: str = raw_data.status
    marked_by: str = raw_data.marked_by
    override_note: str = raw_data.override_note
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "status": status,
        "marked_by": marked_by,
        "student_id": student_id,
        "semester_id": semester_id,
        "created_at_dt": created_at_dt,
        "override_note": override_note,
        "updated_at_dt": updated_at_dt,
        "session_date_dt": session_date_dt,
        "session_time_dt": session_time_dt,
    }
    new_attendance_log = models.AttendanceLog(**record_to_be_added)
    db.add(new_attendance_log)
    db.commit()
    db.refresh(new_attendance_log)
    attendance_log_inserted_record = new_attendance_log.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_log_inserted_record": attendance_log_inserted_record},
    }
    return res


async def put_attendance_log_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAttendanceLogId,
):
    id: str = raw_data.id
    student_id: Union[int, float] = raw_data.student_id
    semester_id: Union[int, float] = raw_data.semester_id
    session_date_dt: str = convert_to_datetime(raw_data.session_date_dt)
    session_time_dt: str = convert_to_datetime(raw_data.session_time_dt)
    status: str = raw_data.status
    marked_by: str = raw_data.marked_by
    override_note: str = raw_data.override_note
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.AttendanceLog)
    query = query.filter(and_(models.AttendanceLog.id == id))
    attendance_log_edited_record = query.first()

    if attendance_log_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "marked_by": marked_by,
            "student_id": student_id,
            "semester_id": semester_id,
            "created_at_dt": created_at_dt,
            "override_note": override_note,
            "updated_at_dt": updated_at_dt,
            "session_date_dt": session_date_dt,
            "session_time_dt": session_time_dt,
        }.items():
            setattr(attendance_log_edited_record, key, value)

        db.commit()

        db.refresh(attendance_log_edited_record)

        attendance_log_edited_record = (
            attendance_log_edited_record.to_dict()
            if hasattr(attendance_log_edited_record, "to_dict")
            else vars(attendance_log_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attendance_log_edited_record": attendance_log_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """bPwy_n-UtTJ0kMIjQoTHPTFbAkHVGo5MRT4B5mpbCXI=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
