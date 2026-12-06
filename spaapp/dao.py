import hashlib
from spaapp import db
from spaapp.models import User, UserRole


def get_user_by_id(user_id):
    return User.query.get(int(user_id))


def auth_user(username, password):
    if username and password:
        password = hashlib.md5(password.strip().encode('utf-8')).hexdigest()
        return User.query.filter(
            User.username == username.strip(),
            User.password == password,
            User.active == True
        ).first()
    return None


def add_user(name, username, password, phone):
    if User.query.filter_by(username=username.strip()).first():
        raise Exception("Tên đăng nhập đã tồn tại!")
    if User.query.filter_by(phone=phone.strip()).first():
        raise Exception("Số điện thoại này đã được đăng ký!")

    password = hashlib.md5(password.strip().encode('utf-8')).hexdigest()
    u = User(
        name=name.strip(),
        phone=phone.strip(),
        username=username.strip(),
        password=password,
        user_role=UserRole.USER
    )
    db.session.add(u)
    db.session.commit()
    return u