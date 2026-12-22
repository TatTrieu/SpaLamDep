from functools import wraps
from flask import redirect, abort
from flask_login import current_user


def anonymous_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect("/")
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if current_user.vai_tro not in roles:
                return abort(403)
            return f(*args, **kwargs)
        return decorated
    return decorator