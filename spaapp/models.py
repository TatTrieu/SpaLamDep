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
    name = Column(String(100), nullable=False)               # Khớp input: Họ tên
    phone = Column(String(15), unique=True, nullable=False)  # Khớp input: Số điện thoại (bắt buộc)
    username = Column(String(50), unique=True, nullable=False)  # Khớp input: Tên đăng nhập
    password = Column(String(100), nullable=False)           # Khớp input: Mật khẩu
    active = Column(Boolean, default=True)
    user_role = Column(Enum(UserRole), default=UserRole.USER)

    def __str__(self):
        return self.name


if __name__ == '__main__':
    with app.app_context():
        db.drop_all()
        db.create_all()

        pw = hashlib.md5("123".encode("utf-8")).hexdigest()

        # Nạp sẵn tài khoản mẫu cho các vai trò (đều có đủ phone)
        users = [
            User(name="Quản lý Spa", phone="0900000001", username="admin", password=pw, user_role=UserRole.ADMIN),
            User(name="Lễ tân Mai", phone="0900000002", username="letan", password=pw, user_role=UserRole.LE_TAN),
            User(name="Nguyễn Hồng", phone="0900000003", username="ktv1", password=pw, user_role=UserRole.KTV),
            User(name="Thu ngân Lan", phone="0900000004", username="thungan", password=pw, user_role=UserRole.THU_NGAN),
            User(name="Trần Thu Hằng", phone="0901234567", username="khach1", password=pw, user_role=UserRole.USER),
        ]
        db.session.add_all(users)
        db.session.commit()
        print("Đã tạo lại bảng User khớp với form đăng ký thành công!")