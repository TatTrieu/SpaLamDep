import enum
import hashlib
from flask_login import UserMixin
from sqlalchemy import Column, Integer, String, Boolean, Enum
from spaapp import db, app


class UserRole(enum.Enum):
    ADMIN = 1       # Quản lý Spa
    LE_TAN = 2      # Lễ tân
    KTV = 3         # Kỹ thuật viên
    THU_NGAN = 4    # Thu ngân
    USER = 5        # Khách hàng


class User(db.Model, UserMixin):
    __tablename__ = 'user'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(100), nullable=False)
    phone = Column(String(15), nullable=True)
    active = Column(Boolean, default=True)
    user_role = Column(Enum(UserRole), default=UserRole.USER)

    def __str__(self):
        return self.name


if __name__ == '__main__':
    with app.app_context():
        db.drop_all()
        db.create_all()

        pw = hashlib.md5("123".encode("utf-8")).hexdigest()
        admin = User(name="Quản lý Spa", username="admin", password=pw, user_role=UserRole.ADMIN)
        db.session.add(admin)
        db.session.commit()
        print("Đã tạo bảng User và tài khoản admin (pass: 123) thành công!")