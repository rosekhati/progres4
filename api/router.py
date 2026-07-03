from typing import List
from django.core.paginator import EmptyPage, Paginator
from django.db import IntegrityError
from django.db.models import Q
from ninja import NinjaAPI
from ninja.errors import HttpError
from api.auth import (
    JWTAuth,
    create_access_token,
    create_refresh_token,
    decode_token,
    is_admin,
    is_instructor,
    is_student,
)
from api.schemas import (
    AuthLoginIn,
    AuthRefreshIn,
    AuthRegisterIn,
    AuthTokenOut,
    CourseCreateIn,
    CourseDetailOut,
    CourseListOut,
    CourseListResponse,
    CourseUpdateIn,
    EnrolledCourseOut,
    EnrollmentCourseOut,
    EnrollmentIn,
    LessonOut,
    ProgressIn,
    ProgressOut,
    UserOut,
    UserUpdateIn,
)
from courses.models import Category, Course, Enrollment, Lesson, Progress
from users.models import User

api = NinjaAPI(
    title='Simple LMS API',
    version='1.0.0',
    description='REST API for Simple LMS built with Django Ninja',
    docs_url='/docs',
    openapi_url='/openapi.json',
    auth=JWTAuth(),
    csrf=False,
)


def get_course_or_404(course_id: int) -> Course:
    try:
        return Course.objects.select_related('instructor', 'category').prefetch_related('lessons').get(pk=course_id)
    except Course.DoesNotExist:
        raise HttpError(404, 'Course tidak ditemukan')


def get_lesson_or_404(lesson_id: int) -> Lesson:
    try:
        return Lesson.objects.select_related('course').get(pk=lesson_id)
    except Lesson.DoesNotExist:
        raise HttpError(404, 'Lesson tidak ditemukan')


def assert_role(user: User, roles: tuple[str, ...]):
    if user.role not in roles:
        raise HttpError(403, 'Tidak punya izin untuk melakukan aksi ini')


def course_to_list_out(course: Course) -> CourseListOut:
    return CourseListOut(
        id=course.id,
        title=course.title,
        description=course.description,
        category_name=course.category.name if course.category else None,
        instructor=UserOut(
            id=course.instructor.id,
            username=course.instructor.username,
            first_name=course.instructor.first_name,
            last_name=course.instructor.last_name,
            email=course.instructor.email,
            role=course.instructor.role,
        ),
        total_lessons=getattr(course, 'total_lessons', course.lessons.count()),
    )


def course_to_detail_out(course: Course) -> CourseDetailOut:
    return CourseDetailOut(
        **course_to_list_out(course).dict(),
        lessons=[
            LessonOut(
                id=lesson.id,
                title=lesson.title,
                content=lesson.content,
                order=lesson.order,
            )
            for lesson in course.lessons.all()
        ],
        created_at=course.created_at,
    )


@api.post('auth/register', response=UserOut, auth=None)
def register(request, data: AuthRegisterIn):
    if data.role not in (User.STUDENT, User.INSTRUCTOR):
        raise HttpError(400, 'Role hanya boleh student atau instructor')

    if User.objects.filter(username=data.username).exists():
        raise HttpError(400, 'Username sudah digunakan')

    user = User.objects.create_user(
        username=data.username,
        password=data.password,
        first_name=data.first_name or '',
        last_name=data.last_name or '',
        email=data.email or '',
        role=data.role,
    )
    return user


@api.post('auth/login', response=AuthTokenOut, auth=None)
def login(request, data: AuthLoginIn):
    try:
        user = User.objects.get(username=data.username)
    except User.DoesNotExist:
        raise HttpError(401, 'Username atau password salah')

    if not user.check_password(data.password):
        raise HttpError(401, 'Username atau password salah')

    return AuthTokenOut(
        access=create_access_token(user),
        refresh=create_refresh_token(user),
    )


@api.post('auth/refresh', response=AuthTokenOut, auth=None)
def refresh_token(request, data: AuthRefreshIn):
    payload = decode_token(data.refresh_token)
    if payload.get('type') != 'refresh':
        raise HttpError(401, 'Refresh token tidak valid')

    try:
        user = User.objects.get(pk=payload['user_id'])
    except User.DoesNotExist:
        raise HttpError(401, 'User tidak ditemukan')

    return AuthTokenOut(
        access=create_access_token(user),
        refresh=create_refresh_token(user),
    )


@api.get('auth/me', response=UserOut)
def me(request):
    return request.auth


@api.put('auth/me', response=UserOut)
def update_me(request, data: UserUpdateIn):
    user: User = request.auth

    if data.first_name is not None:
        user.first_name = data.first_name
    if data.last_name is not None:
        user.last_name = data.last_name
    if data.email is not None:
        user.email = data.email
    if data.password:
        user.set_password(data.password)
    user.save()
    return user


@api.get('courses', response=CourseListResponse, auth=None)
def list_courses(
    request,
    search: str | None = None,
    category: int | None = None,
    instructor: int | None = None,
    ordering: str = '-created_at',
    page: int = 1,
    page_size: int = 10,
):
    qs = Course.objects.for_listing().all()

    if search:
        qs = qs.filter(Q(title__icontains=search) | Q(description__icontains=search))
    if category is not None:
        qs = qs.filter(category_id=category)
    if instructor is not None:
        qs = qs.filter(instructor_id=instructor)

    qs = qs.order_by(ordering)
    paginator = Paginator(qs, page_size)

    try:
        page_obj = paginator.page(page)
    except EmptyPage:
        page_obj = []

    return CourseListResponse(
        results=[course_to_list_out(course) for course in page_obj],
        total=paginator.count,
        page=page,
        page_size=page_size,
    )


@api.get('courses/{course_id}', response=CourseDetailOut, auth=None)
def course_detail(request, course_id: int):
    course = get_course_or_404(course_id)
    return course_to_detail_out(course)


@api.post('courses', response={201: CourseDetailOut})
def create_course(request, data: CourseCreateIn):
    # require instructor role
    # decorator alternative: use @is_instructor above
    user: User = request.auth
    if user.role != User.INSTRUCTOR:
        raise HttpError(403, 'Hanya instructor yang boleh membuat course')

    category = None
    if data.category_id is not None:
        try:
            category = Category.objects.get(pk=data.category_id)
        except Category.DoesNotExist:
            raise HttpError(404, 'Category tidak ditemukan')

    course = Course.objects.create(
        title=data.title,
        description=data.description,
        instructor=user,
        category=category,
    )
    return 201, get_course_or_404(course.id)


@api.patch('courses/{course_id}', response=CourseDetailOut)
def update_course(request, course_id: int, data: CourseUpdateIn):
    user: User = request.auth
    course = get_course_or_404(course_id)
    if course.instructor_id != user.id and user.role != User.ADMIN:
        raise HttpError(403, 'Hanya owner course atau admin yang boleh update')

    if data.title is not None:
        course.title = data.title
    if data.description is not None:
        course.description = data.description
    if data.category_id is not None:
        try:
            category = Category.objects.get(pk=data.category_id)
        except Category.DoesNotExist:
            raise HttpError(404, 'Category tidak ditemukan')
        course.category = category
    course.save()
    return get_course_or_404(course.id)


@api.delete('courses/{course_id}', response={204: None})
def delete_course(request, course_id: int):
    # require admin
    user: User = request.auth
    if user.role != User.ADMIN:
        raise HttpError(403, 'Hanya admin yang boleh menghapus course')
    course = get_course_or_404(course_id)
    course.delete()
    return 204, None


@api.post('enrollments', response=EnrollmentCourseOut)
def create_enrollment(request, data: EnrollmentIn):
    user: User = request.auth
    if user.role != User.STUDENT:
        raise HttpError(403, 'Hanya student yang boleh mendaftar course')

    course = get_course_or_404(data.course_id)
    try:
        enrollment = Enrollment.objects.create(student=user, course=course)
    except IntegrityError:
        raise HttpError(409, 'Sudah terdaftar di course ini')

    return EnrollmentCourseOut(
        id=course.id,
        title=course.title,
        description=course.description,
        category_name=course.category.name if course.category else None,
        instructor=UserOut(
            id=course.instructor.id,
            username=course.instructor.username,
            first_name=course.instructor.first_name,
            last_name=course.instructor.last_name,
            email=course.instructor.email,
            role=course.instructor.role,
        ),
        total_lessons=course.lessons.count(),
    )


@api.get('enrollments/my-courses', response=List[EnrolledCourseOut])
def my_courses(request):
    user: User = request.auth
    assert_role(user, (User.STUDENT,))
    enrollments = Enrollment.objects.for_student_dashboard().filter(student=user)

    return [
        EnrolledCourseOut(
            course=EnrollmentCourseOut(
                id=enrollment.course.id,
                title=enrollment.course.title,
                description=enrollment.course.description,
                category_name=enrollment.course.category.name if enrollment.course.category else None,
                instructor=UserOut(
                    id=enrollment.course.instructor.id,
                    username=enrollment.course.instructor.username,
                    first_name=enrollment.course.instructor.first_name,
                    last_name=enrollment.course.instructor.last_name,
                    email=enrollment.course.instructor.email,
                    role=enrollment.course.instructor.role,
                ),
                total_lessons=enrollment.course.lessons.count(),
            ),
            enrolled_at=enrollment.enrolled_at,
        )
        for enrollment in enrollments
    ]


@api.post('enrollments/{course_id}/progress', response=ProgressOut)
def mark_progress(request, course_id: int, data: ProgressIn):
    user: User = request.auth
    assert_role(user, (User.STUDENT,))

    course = get_course_or_404(course_id)
    if not Enrollment.objects.filter(student=user, course=course).exists():
        raise HttpError(403, 'Anda belum mendaftar pada course ini')

    lesson = get_lesson_or_404(data.lesson_id)
    if lesson.course_id != course.id:
        raise HttpError(400, 'Lesson tidak ada dalam course ini')

    progress, _ = Progress.objects.update_or_create(
        student=user,
        lesson=lesson,
        defaults={'is_completed': True},
    )

    return ProgressOut(
        id=progress.id,
        lesson_id=lesson.id,
        student_id=user.id,
        is_completed=progress.is_completed,
        updated_at=progress.updated_at,
    )


# Run authentication-only routes if needed
