from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AcademicSemester(BaseModel):
    semester_name: str
    start_date_dt: Any
    end_date_dt: Any
    total_scheduled_classes: int
    course: str
    is_locked: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadAcademicSemester(BaseModel):
    semester_name: str
    start_date_dt: Any
    end_date_dt: Any
    total_scheduled_classes: int
    course: str
    is_locked: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class AttendanceLog(BaseModel):
    student_id: Optional[Union[int, float]]=None
    semester_id: Optional[Union[int, float]]=None
    session_date_dt: Any
    session_time_dt: Any
    status: str
    marked_by: str
    override_note: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadAttendanceLog(BaseModel):
    student_id: Optional[Union[int, float]]=None
    semester_id: Optional[Union[int, float]]=None
    session_date_dt: Any
    session_time_dt: Any
    status: str
    marked_by: str
    override_note: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class CollegeStudent(BaseModel):
    full_name: str
    roll_number: str
    course: str
    academic_year: int
    face_encoding: str
    public_token: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadCollegeStudent(BaseModel):
    full_name: str
    roll_number: str
    course: str
    academic_year: int
    face_encoding: str
    public_token: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class StaffProfile(BaseModel):
    user_id: Optional[Union[int, float]]=None
    role: str
    department: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadStaffProfile(BaseModel):
    user_id: Optional[Union[int, float]]=None
    role: str
    department: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCollegeStudent(BaseModel):
    full_name: str = Field(..., max_length=255)
    roll_number: str = Field(..., max_length=50)
    course: str = Field(..., max_length=100)
    academic_year: int = Field(...)
    face_encoding: str = Field(..., max_length=100)
    public_token: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCollegeStudentId(BaseModel):
    id: str = Field(..., max_length=100)
    full_name: str = Field(..., max_length=255)
    roll_number: str = Field(..., max_length=50)
    course: str = Field(..., max_length=100)
    academic_year: int = Field(...)
    face_encoding: str = Field(..., max_length=100)
    public_token: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostStaffProfile(BaseModel):
    user_id: Optional[int]=None
    role: str = Field(..., max_length=50)
    department: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutStaffProfileId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    role: str = Field(..., max_length=50)
    department: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAcademicSemester(BaseModel):
    semester_name: str = Field(..., max_length=100)
    start_date_dt: str = Field(..., max_length=100)
    end_date_dt: str = Field(..., max_length=100)
    total_scheduled_classes: int = Field(...)
    course: str = Field(..., max_length=100)
    is_locked: Optional[int]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAcademicSemesterId(BaseModel):
    id: str = Field(..., max_length=100)
    semester_name: str = Field(..., max_length=100)
    start_date_dt: str = Field(..., max_length=100)
    end_date_dt: str = Field(..., max_length=100)
    total_scheduled_classes: int = Field(...)
    course: str = Field(..., max_length=100)
    is_locked: Optional[int]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAttendanceLog(BaseModel):
    student_id: Optional[int]=None
    semester_id: Optional[int]=None
    session_date_dt: str = Field(..., max_length=100)
    session_time_dt: str = Field(..., max_length=100)
    status: str = Field(..., max_length=20)
    marked_by: str = Field(..., max_length=50)
    override_note: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAttendanceLogId(BaseModel):
    id: str = Field(..., max_length=100)
    student_id: Optional[int]=None
    semester_id: Optional[int]=None
    session_date_dt: str = Field(..., max_length=100)
    session_time_dt: str = Field(..., max_length=100)
    status: str = Field(..., max_length=20)
    marked_by: str = Field(..., max_length=50)
    override_note: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class DeleteStaffProfileIdQueryParams(BaseModel):
    """Query parameter validation for delete_staff_profile_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAttendanceLogIdQueryParams(BaseModel):
    """Query parameter validation for delete_attendance_log_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAcademicSemesterIdQueryParams(BaseModel):
    """Query parameter validation for delete_academic_semester_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCollegeStudentIdQueryParams(BaseModel):
    """Query parameter validation for get_college_student_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCollegeStudentIdQueryParams(BaseModel):
    """Query parameter validation for delete_college_student_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetStaffProfileIdQueryParams(BaseModel):
    """Query parameter validation for get_staff_profile_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAcademicSemesterIdQueryParams(BaseModel):
    """Query parameter validation for get_academic_semester_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAttendanceLogIdQueryParams(BaseModel):
    """Query parameter validation for get_attendance_log_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
