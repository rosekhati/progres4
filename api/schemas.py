from datetime import datetime
from typing import List, Optional
from ninja import Schema


class UserOut(Schema):
    id: int
    username: str
    first_name: str
    last_name: str
    email: str
    role: str


class AuthRegisterIn(Schema):
    username: str
    password: str
    first_name: Optional[str] = ''
    last_name: Optional[str] = ''
    email: Optional[str] = ''
    role: Optional[str] = 'student'


class AuthLoginIn(Schema):
    username: str
    password: str


class AuthTokenOut(Schema):
    access: str
    refresh: str
    token_type: str = 'bearer'


class AuthRefreshIn(Schema):
    refresh_token: str


class UserUpdateIn(Schema):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None


class LessonOut(Schema):
    id: int
    title: str
    content: str
    order: int


class CourseListOut(Schema):
    id: int
    title: str
    description: str
    category_name: Optional[str] = None
    instructor: UserOut
    total_lessons: int


class CourseDetailOut(CourseListOut):
    lessons: List[LessonOut]
    created_at: datetime


class CourseCreateIn(Schema):
    title: str
    description: str
    category_id: Optional[int] = None


class CourseUpdateIn(Schema):
    title: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None


class CourseListResponse(Schema):
    results: List[CourseListOut]
    total: int
    page: int
    page_size: int


class EnrollmentIn(Schema):
    course_id: int


class EnrollmentCourseOut(Schema):
    id: int
    title: str
    description: str
    category_name: Optional[str] = None
    instructor: UserOut
    total_lessons: int


class EnrolledCourseOut(Schema):
    course: EnrollmentCourseOut
    enrolled_at: datetime


class ProgressIn(Schema):
    lesson_id: int


class ProgressOut(Schema):
    id: int
    lesson_id: int
    student_id: int
    is_completed: bool
    updated_at: datetime
