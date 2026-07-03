import jwt
from datetime import datetime, timedelta
from django.conf import settings
from ninja.errors import HttpError
from ninja.security import HttpBearer
from users.models import User

JWT_SECRET_KEY = getattr(settings, 'JWT_SECRET_KEY', settings.SECRET_KEY)
JWT_ALGORITHM = getattr(settings, 'JWT_ALGORITHM', 'HS256')
JWT_ACCESS_TOKEN_EXPIRES_MINUTES = getattr(settings, 'JWT_ACCESS_TOKEN_EXPIRES_MINUTES', 15)
JWT_REFRESH_TOKEN_EXPIRES_DAYS = getattr(settings, 'JWT_REFRESH_TOKEN_EXPIRES_DAYS', 7)


def create_access_token(user: User) -> str:
    now = datetime.utcnow()
    payload = {
        'user_id': user.id,
        'type': 'access',
        'exp': now + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRES_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_refresh_token(user: User) -> str:
    now = datetime.utcnow()
    payload = {
        'user_id': user.id,
        'type': 'refresh',
        'exp': now + timedelta(days=JWT_REFRESH_TOKEN_EXPIRES_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HttpError(401, 'Token expired')
    except jwt.InvalidTokenError:
        raise HttpError(401, 'Invalid token')


class JWTAuth(HttpBearer):
    def authenticate(self, request, token: str):
        payload = decode_token(token)
        if payload.get('type') != 'access':
            raise HttpError(401, 'Token type must be access')

        try:
            user = User.objects.get(pk=payload['user_id'])
        except User.DoesNotExist:
            raise HttpError(401, 'User not found')

        if not user.is_active:
            raise HttpError(401, 'Inactive user')

        return user


def role_required(*roles):
    """Decorator to require user roles on Ninja endpoints.

    Usage:
        @role_required(User.INSTRUCTOR)
        def view(request): ...
    """
    def deco(func):
        def wrapper(request, *args, **kwargs):
            user = getattr(request, 'auth', None)
            if not user:
                raise HttpError(401, 'Authentication required')
            if user.role not in roles:
                raise HttpError(403, 'Tidak punya izin untuk melakukan aksi ini')
            return func(request, *args, **kwargs)
        return wrapper
    return deco


def is_admin(func):
    return role_required(User.ADMIN)(func)


def is_instructor(func):
    return role_required(User.INSTRUCTOR)(func)


def is_student(func):
    return role_required(User.STUDENT)(func)
