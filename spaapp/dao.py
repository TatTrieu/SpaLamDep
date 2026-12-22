import hashlib
import re
from spaapp import db
from spaapp.models import NguoiDung, KhachHang


def hash_md5(password):
    return hashlib.md5(password.strip().encode("utf-8")).hexdigest()


def get_user_by_id(user_id):
    return NguoiDung.query.get(int(user_id))


def auth_user(tai_khoan, mat_khau):
    if tai_khoan and mat_khau:
        return NguoiDung.query.filter(
            NguoiDung.tai_khoan == tai_khoan.strip(),
            NguoiDung.mat_khau == hash_md5(mat_khau)
        ).first()
    return None


def register_customer(ho_ten, so_dien_thoai, tai_khoan, mat_khau, nhap_lai):
    errors = {}
    ho_ten = (ho_ten or "").strip()
    so_dien_thoai = (so_dien_thoai or "").strip()
    tai_khoan = (tai_khoan or "").strip()
    mat_khau = mat_khau or ""
    nhap_lai = nhap_lai or ""

    # 1. Kiểm tra dữ liệu nhập
    if not ho_ten:
        errors["ho_ten"] = "Vui lòng nhập họ tên."
    if not re.fullmatch(r"0\d{9}", so_dien_thoai):
        errors["so_dien_thoai"] = "Số điện thoại gồm 10 số và bắt đầu bằng 0."
    if len(tai_khoan) < 4 or len(tai_khoan) > 20 or " " in tai_khoan:
        errors["tai_khoan"] = "Tên đăng nhập phải từ 4 đến 20 ký tự và không chứa khoảng trắng."
    if len(mat_khau) < 8:
        errors["mat_khau"] = "Mật khẩu phải có ít nhất 8 ký tự."
    if mat_khau != nhap_lai:
        errors["nhap_lai"] = "Mật khẩu nhập lại không khớp."

    if errors:
        return None, errors, False

    # 2. Kiểm tra trùng tên đăng nhập
    if NguoiDung.query.filter_by(tai_khoan=tai_khoan).first():
        errors["tai_khoan"] = "Tên đăng nhập đã tồn tại."
        return None, errors, False

    pw = hash_md5(mat_khau)

    # 3. Liên kết nếu trùng SĐT khách vãng lai chưa có tài khoản (C18)
    kh_cu = KhachHang.query.filter_by(so_dien_thoai=so_dien_thoai).first()
    if kh_cu:
        if kh_cu.tai_khoan is not None:
            errors["so_dien_thoai"] = "Số điện thoại này đã được đăng ký."
            return None, errors, False
        kh_cu.ho_ten = ho_ten
        kh_cu.tai_khoan = tai_khoan
        kh_cu.mat_khau = pw
        db.session.commit()
        return kh_cu, {}, True

    # 4. Tạo khách hàng mới
    kh = KhachHang(ho_ten=ho_ten, so_dien_thoai=so_dien_thoai, tai_khoan=tai_khoan, mat_khau=pw)
    db.session.add(kh)
    db.session.commit()
    return kh, {}, False