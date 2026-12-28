import enum
import hashlib
from datetime import datetime, time
from flask_login import UserMixin
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Time, Text,
    ForeignKey, Enum, CheckConstraint, text, Boolean
)
from sqlalchemy.orm import relationship
from spaapp import db, app


# --- CÁC KIỂU ENUM ---
class VaiTro(enum.Enum):
    KHACH_HANG = "KHACH_HANG"
    LE_TAN = "LE_TAN"
    KY_THUAT_VIEN = "KY_THUAT_VIEN"
    THU_NGAN = "THU_NGAN"
    QUAN_TRI_VIEN = "QUAN_TRI_VIEN"
    QUAN_LY = "QUAN_LY"


class TrangThaiLich(enum.Enum):
    CHO_XAC_NHAN = "CHO_XAC_NHAN"
    DA_XAC_NHAN = "DA_XAC_NHAN"
    HOAN_THANH = "HOAN_THANH"
    DA_HUY = "DA_HUY"


class TrangThaiTT(enum.Enum):
    CHUA_THANH_TOAN = "CHUA_THANH_TOAN"
    DA_THANH_TOAN = "DA_THANH_TOAN"


class PhuongThuc(enum.Enum):
    TIEN_MAT = "TIEN_MAT"
    CHUYEN_KHOAN = "CHUYEN_KHOAN"


# --- 7 BẢNG NGƯỜI DÙNG (KẾ THỪA TABLE-PER-SUBCLASS) ---
class NguoiDung(db.Model, UserMixin):
    __tablename__ = "nguoi_dung"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ho_ten = Column(String(100), nullable=False)
    tai_khoan = Column(String(50), unique=True, nullable=True)  # NULL cho khách vãng lai (C18, C19)
    mat_khau = Column(String(100), nullable=True)               # MD5 giống saleapp
    vai_tro = Column(Enum(VaiTro), nullable=False)
    avatar = Column(String(500), nullable=True,
                    default="https://cdn-icons-png.flaticon.com/512/149/149071.png")
    __mapper_args__ = {"polymorphic_on": vai_tro}

    def __str__(self):
        return self.ho_ten


class KhachHang(NguoiDung):
    __tablename__ = "khach_hang"

    id = Column(Integer, ForeignKey("nguoi_dung.id"), primary_key=True)
    so_dien_thoai = Column(String(15), unique=True, nullable=False)

    __mapper_args__ = {"polymorphic_identity": VaiTro.KHACH_HANG}


class LeTan(NguoiDung):
    __tablename__ = "le_tan"
    id = Column(Integer, ForeignKey("nguoi_dung.id"), primary_key=True)
    __mapper_args__ = {"polymorphic_identity": VaiTro.LE_TAN}


class KyThuatVien(NguoiDung):
    __tablename__ = "ky_thuat_vien"
    id = Column(Integer, ForeignKey("nguoi_dung.id"), primary_key=True)
    __mapper_args__ = {"polymorphic_identity": VaiTro.KY_THUAT_VIEN}


class ThuNgan(NguoiDung):
    __tablename__ = "thu_ngan"
    id = Column(Integer, ForeignKey("nguoi_dung.id"), primary_key=True)
    __mapper_args__ = {"polymorphic_identity": VaiTro.THU_NGAN}


class QuanTriVien(NguoiDung):
    __tablename__ = "quan_tri_vien"
    id = Column(Integer, ForeignKey("nguoi_dung.id"), primary_key=True)
    __mapper_args__ = {"polymorphic_identity": VaiTro.QUAN_TRI_VIEN}


class QuanLy(NguoiDung):
    __tablename__ = "quan_ly"

    id = Column(Integer, ForeignKey("nguoi_dung.id"), primary_key=True)
    singleton_key = Column(Integer, nullable=False, default=1, unique=True)  # Tối đa 1 Quản lý

    __table_args__ = (CheckConstraint("singleton_key = 1", name="ck_quanly_singleton"),)
    __mapper_args__ = {"polymorphic_identity": VaiTro.QUAN_LY}


# --- 8 BẢNG NGHIỆP VỤ ---
class DichVu(db.Model):
    __tablename__ = "dich_vu"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_dich_vu = Column(String(20), nullable=False)  # C4
    ten_dich_vu = Column(String(150), nullable=False)
    thoi_luong = Column(Integer, nullable=False)                  # C5: 15 - 120 phút
    gia = Column(Float, nullable=False)
    dang_hoat_dong = Column(Boolean, default=True)
    trang_thai = Column(String(50), default="Đang hoạt động")
    ngay_cap_nhat = Column(DateTime, default=datetime.now)
    __table_args__ = (
        CheckConstraint("thoi_luong >= 15 AND thoi_luong <= 120", name="ck_dv_thoiluong"),
        CheckConstraint("gia >= 0", name="ck_dv_gia"),
    )

    def __str__(self):
        return self.ten_dich_vu


class DatLich(db.Model):
    __tablename__ = "dat_lich"

    id = Column(Integer, primary_key=True, autoincrement=True)
    thoi_gian = Column(DateTime, nullable=False)
    thoi_luong = Column(Integer, nullable=False)  # Chốt thời lượng lúc đặt (C2, C12)
    trang_thai = Column(Enum(TrangThaiLich), nullable=False, default=TrangThaiLich.CHO_XAC_NHAN)

    khach_hang_id = Column(Integer, ForeignKey("khach_hang.id"), nullable=False)
    dich_vu_id = Column(Integer, ForeignKey("dich_vu.id"), nullable=False)
    le_tan_id = Column(Integer, ForeignKey("le_tan.id"), nullable=True)
    ky_thuat_vien_id = Column(Integer, ForeignKey("ky_thuat_vien.id"), nullable=True)

    khach_hang = relationship("KhachHang", backref="ds_dat_lich")
    dich_vu = relationship("DichVu", backref="ds_dat_lich")
    le_tan = relationship("LeTan", backref="ds_dat_lich_xu_ly")
    ky_thuat_vien = relationship("KyThuatVien", backref="ds_lich_lam_viec")


class ThongBao(db.Model):
    __tablename__ = "thong_bao"

    id = Column(Integer, primary_key=True, autoincrement=True)
    noi_dung = Column(Text, nullable=False)
    thoi_diem_gui = Column(DateTime, nullable=False, default=datetime.now)
    kenh = Column(String(50), nullable=False, default="HE_THONG")
    dat_lich_id = Column(Integer, ForeignKey("dat_lich.id"), nullable=False)

    dat_lich = relationship("DatLich", backref="ds_thong_bao")


class PhieuDichVu(db.Model):
    __tablename__ = "phieu_dich_vu"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dat_lich_id = Column(Integer, ForeignKey("dat_lich.id"), unique=True, nullable=False)  # C6
    thoi_luong = Column(Integer, nullable=False)
    gia = Column(Float, nullable=False)  # Chốt giá lúc lập phiếu (C6, C12)
    ghi_chu = Column(Text, nullable=True)
    phan_hoi = Column(Text, nullable=True)

    dat_lich = relationship("DatLich", backref=db.backref("phieu_dich_vu", uselist=False))

    __table_args__ = (
        CheckConstraint("thoi_luong > 0", name="ck_phieu_thoiluong"),
        CheckConstraint("gia >= 0", name="ck_phieu_gia"),
    )


class ChinhSachGiamGia(db.Model):
    __tablename__ = "chinh_sach_giam_gia"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ten = Column(String(150), nullable=False)
    phan_tram = Column(Float, nullable=False)

    __table_args__ = (
        CheckConstraint("phan_tram >= 0 AND phan_tram <= 100", name="ck_giamgia_phantram"),
    )


class HoaDon(db.Model):
    __tablename__ = "hoa_don"

    id = Column(Integer, primary_key=True, autoincrement=True)
    khach_hang_id = Column(Integer, ForeignKey("khach_hang.id"), nullable=False)
    thu_ngan_id = Column(Integer, ForeignKey("thu_ngan.id"), nullable=False)
    ngay_lap = Column(DateTime, nullable=False, default=datetime.now)
    ngay_thanh_toan = Column(DateTime, nullable=True)
    tong_tien = Column(Float, nullable=False, default=0)  # Lưu chốt tổng tiền (C10)
    trang_thai = Column(Enum(TrangThaiTT), nullable=False, default=TrangThaiTT.CHUA_THANH_TOAN)
    phuong_thuc = Column(Enum(PhuongThuc), nullable=True)

    khach_hang = relationship("KhachHang", backref="ds_hoa_don")
    thu_ngan = relationship("ThuNgan", backref="ds_hoa_don_lap")
    chi_tiet = relationship("ChiTietHoaDon", backref="hoa_don", cascade="all, delete-orphan")


class ChiTietHoaDon(db.Model):
    __tablename__ = "chi_tiet_hoa_don"

    id = Column(Integer, primary_key=True, autoincrement=True)
    hoa_don_id = Column(Integer, ForeignKey("hoa_don.id"), nullable=False)
    phieu_dich_vu_id = Column(Integer, ForeignKey("phieu_dich_vu.id"), unique=True, nullable=False)  # C9
    chinh_sach_giam_gia_id = Column(Integer, ForeignKey("chinh_sach_giam_gia.id"), nullable=True)
    giam_gia = Column(Float, nullable=False, default=0)
    vat = Column(Float, nullable=False, default=0)

    phieu_dich_vu = relationship("PhieuDichVu", backref=db.backref("chi_tiet_hoa_don", uselist=False))
    chinh_sach_giam_gia = relationship("ChinhSachGiamGia")

    __table_args__ = (
        CheckConstraint("giam_gia >= 0", name="ck_cthd_giamgia"),
        CheckConstraint("vat >= 0", name="ck_cthd_vat"),
    )


class QuyDinh(db.Model):
    __tablename__ = "quy_dinh"

    id = Column(Integer, primary_key=True, autoincrement=True)
    muc_vat = Column(Float, nullable=False, default=10.0)
    gioi_han_khach_ngay = Column(Integer, nullable=False, default=5)
    giam_gia_toi_da = Column(Float, nullable=False, default=20.0)
    gio_mo_cua = Column(Time, nullable=False, default=time(8, 0))
    gio_dong_cua = Column(Time, nullable=False, default=time(20, 0))
    dang_ap_dung = Column(Boolean, default=True)
    ngay_ap_dung = Column(DateTime, default=datetime.now)

    __table_args__ = (
        CheckConstraint("muc_vat >= 0 AND muc_vat <= 100", name="ck_qd_vat"),
        CheckConstraint("gioi_han_khach_ngay >= 1", name="ck_qd_khach"),
        CheckConstraint("giam_gia_toi_da >= 0 AND giam_gia_toi_da <= 100", name="ck_qd_giamgia"),
    )


# --- TẠO BẢNG, TRIGGER C6 VÀ DỮ LIỆU MẪU ---
if __name__ == "__main__":
    with app.app_context():
        db.drop_all()
        db.create_all()

        # Trigger C6: Không cho đổi kỹ thuật viên khi lịch đã có phiếu dịch vụ
        db.session.execute(text("DROP TRIGGER IF EXISTS trg_lock_technician_after_service"))
        db.session.execute(text("""
            CREATE TRIGGER trg_lock_technician_after_service
            BEFORE UPDATE ON dat_lich
            FOR EACH ROW
            BEGIN
                IF NOT (NEW.ky_thuat_vien_id <=> OLD.ky_thuat_vien_id)
                   AND EXISTS (SELECT 1 FROM phieu_dich_vu WHERE dat_lich_id = OLD.id) THEN
                    SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Khong the doi ky thuat vien: lich da co phieu dich vu';
                END IF;
            END
        """))

        pw = hashlib.md5("12345678".encode("utf-8")).hexdigest()

        # Quy định mặc định
        db.session.add(QuyDinh(
            muc_vat=10.0,
            gioi_han_khach_ngay=5,
            giam_gia_toi_da=20.0,
            gio_mo_cua=time(8, 0),
            gio_dong_cua=time(20, 0)
        ))

        # 6 tài khoản mẫu + 1 khách vãng lai (để test liên kết SĐT C18)
        db.session.add_all([
            QuanTriVien(ho_ten="Quản trị viên", tai_khoan="qtv", mat_khau=pw),
            QuanLy(ho_ten="Quản lý Spa", tai_khoan="quanly", mat_khau=pw, singleton_key=1),
            LeTan(ho_ten="Lễ tân Mai", tai_khoan="letan", mat_khau=pw),
            KyThuatVien(ho_ten="Nguyễn Hồng", tai_khoan="ktv1", mat_khau=pw),
            ThuNgan(ho_ten="Thu ngân Lan", tai_khoan="thungan", mat_khau=pw),
            KhachHang(ho_ten="Trần Thu Hằng", so_dien_thoai="0901234567", tai_khoan="khach1", mat_khau=pw),
            KhachHang(ho_ten="Phạm Minh Anh", so_dien_thoai="0909999999", tai_khoan=None, mat_khau=None),
        ])

        # Vài dịch vụ & chính sách giảm giá mẫu
        db.session.add_all([
            DichVu(ma_dich_vu="DV001", ten_dich_vu="Massage Body", thoi_luong=60, gia=450000),
            DichVu(ma_dich_vu="DV002", ten_dich_vu="Massage mặt", thoi_luong=45, gia=300000),
            ChinhSachGiamGia(ten="Khách hàng thân thiết", phan_tram=10.0),
        ])

        db.session.commit()
        print("Đã tạo 15 bảng, trigger C6 và dữ liệu mẫu thành công!")