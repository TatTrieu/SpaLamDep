import hashlib
import re
from datetime import datetime, time, timedelta
import cloudinary.uploader
from sqlalchemy import func, extract
from spaapp import db
from spaapp.models import (
    NguoiDung, KhachHang, LeTan, KyThuatVien, ThuNgan, QuanTriVien, QuanLy,
    DichVu, DatLich, ThongBao, QuyDinh, TrangThaiLich,
    PhieuDichVu, ChinhSachGiamGia, HoaDon, ChiTietHoaDon, TrangThaiTT, PhuongThuc, VaiTro
)


# ==============================================================================
# 1. TÀI KHOẢN, XÁC THỰC & HỒ SƠ CÁ NHÂN
# ==============================================================================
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


def register_customer(ho_ten, sdt, tai_khoan, mat_khau, nhap_lai, avatar=None):
    errors = {}
    ho_ten = ho_ten.strip()
    sdt = sdt.strip()
    tai_khoan = tai_khoan.strip()

    if not ho_ten:
        errors["ho_ten"] = "Vui lòng nhập họ và tên."

    if not sdt:
        errors["so_dien_thoai"] = "Vui lòng nhập số điện thoại."
    elif not sdt.isdigit() or len(sdt) < 10 or len(sdt) > 11:
        errors["so_dien_thoai"] = "Số điện thoại phải gồm 10 hoặc 11 chữ số."

    if not tai_khoan:
        errors["tai_khoan"] = "Vui lòng nhập tên đăng nhập."
    elif NguoiDung.query.filter_by(tai_khoan=tai_khoan).first():
        errors["tai_khoan"] = "Tên đăng nhập đã tồn tại."

    if not mat_khau:
        errors["mat_khau"] = "Vui lòng nhập mật khẩu."
    elif len(mat_khau) < 6:
        errors["mat_khau"] = "Mật khẩu phải có ít nhất 6 ký tự."

    if not nhap_lai:
        errors["nhap_lai"] = "Vui lòng nhập lại mật khẩu."
    elif mat_khau != nhap_lai:
        errors["nhap_lai"] = "Mật khẩu nhập lại không khớp."

    # Kiểm tra SĐT đã có hồ sơ khách hàng chưa (ràng buộc C18)
    khach_cu = None
    if sdt and "so_dien_thoai" not in errors:
        khach_cu = KhachHang.query.filter_by(so_dien_thoai=sdt).first()
        if khach_cu and khach_cu.tai_khoan:
            errors["so_dien_thoai"] = "Số điện thoại này đã được đăng ký tài khoản."

    if errors:
        return None, errors, False

    mk_md5 = hash_md5(mat_khau)

    # Chỉ upload ảnh lên Cloudinary khi thông tin hợp lệ
    avatar_url = None
    if avatar and avatar.filename:
        res = cloudinary.uploader.upload(avatar)
        avatar_url = res["secure_url"]

    # Liên kết hồ sơ khách vãng lai cũ nếu trùng SĐT (C18)
    if khach_cu:
        khach_cu.ho_ten = ho_ten
        khach_cu.tai_khoan = tai_khoan
        khach_cu.mat_khau = mk_md5
        if avatar_url:
            khach_cu.avatar = avatar_url
        db.session.commit()
        return khach_cu, {}, True

    # Tạo khách hàng mới
    khach_moi = KhachHang(
        ho_ten=ho_ten,
        so_dien_thoai=sdt,
        tai_khoan=tai_khoan,
        mat_khau=mk_md5
    )
    if avatar_url:
        khach_moi.avatar = avatar_url

    db.session.add(khach_moi)
    db.session.commit()
    return khach_moi, {}, False


def cap_nhat_ho_so(user_id, ho_ten, avatar=None, sdt=None):
    user = NguoiDung.query.get(user_id)
    if not user:
        return "Không tìm thấy tài khoản."

    ho_ten = ho_ten.strip()
    if not ho_ten:
        return "Họ tên không được để trống."

    if user.vai_tro == VaiTro.KHACH_HANG and sdt is not None:
        sdt = sdt.strip()
        if not sdt.isdigit() or len(sdt) < 10 or len(sdt) > 11:
            return "Số điện thoại phải gồm 10 hoặc 11 chữ số."

        trung = KhachHang.query.filter(
            KhachHang.so_dien_thoai == sdt,
            KhachHang.id != user.id
        ).first()
        if trung:
            return "Số điện thoại này đã thuộc về khách hàng khác."

        user.so_dien_thoai = sdt

    user.ho_ten = ho_ten
    if avatar and avatar.filename:
        res = cloudinary.uploader.upload(avatar)
        user.avatar = res["secure_url"]

    db.session.commit()
    return None


def doi_mat_khau(user_id, mat_khau_cu, mat_khau_moi, nhap_lai):
    user = NguoiDung.query.get(user_id)
    if not user:
        return "Không tìm thấy tài khoản."

    if user.mat_khau != hash_md5(mat_khau_cu):
        return "Mật khẩu hiện tại không đúng."

    if len(mat_khau_moi) < 6:
        return "Mật khẩu mới phải có ít nhất 6 ký tự."

    if mat_khau_moi != nhap_lai:
        return "Mật khẩu nhập lại không khớp."

    user.mat_khau = hash_md5(mat_khau_moi)
    db.session.commit()
    return None


# ==============================================================================
# 2. DỮ LIỆU DÙNG CHUNG & HÀM KIỂM TRA LỊCH
# ==============================================================================
def get_quy_dinh():
    qd = QuyDinh.query.filter_by(dang_ap_dung=True).order_by(QuyDinh.id.desc()).first()
    return qd or QuyDinh.query.order_by(QuyDinh.id.desc()).first()


def load_lich_su_quy_dinh():
    return QuyDinh.query.order_by(QuyDinh.ngay_ap_dung.desc(), QuyDinh.id.desc()).all()


def load_dich_vu(kw=None):
    query = DichVu.query.filter_by(dang_hoat_dong=True)
    if kw:
        kw = kw.strip()
        query = query.filter(
            DichVu.ten_dich_vu.contains(kw) | DichVu.ma_dich_vu.contains(kw)
        )
    return query.order_by(DichVu.id.asc()).all()


def load_lich_su_dich_vu(kw=None):
    query = DichVu.query.filter_by(dang_hoat_dong=False)
    if kw:
        kw = kw.strip()
        query = query.filter(
            DichVu.ten_dich_vu.contains(kw) | DichVu.ma_dich_vu.contains(kw)
        )
    return query.order_by(DichVu.ngay_cap_nhat.desc(), DichVu.id.desc()).all()


def load_ktv():
    return KyThuatVien.query.all()


def tao_thong_bao(dat_lich_id, noi_dung):
    tb = ThongBao(dat_lich_id=dat_lich_id, noi_dung=noi_dung)
    db.session.add(tb)


def co_trung_gio(bd1, tl1, bd2, tl2):
    kt1 = bd1 + timedelta(minutes=tl1)
    kt2 = bd2 + timedelta(minutes=tl2)
    return bd1 < kt2 and bd2 < kt1


def kiem_tra_gio_mo_cua(thoi_gian, thoi_luong):
    if thoi_gian <= datetime.now():
        return "Vui lòng chọn thời gian trong tương lai."

    qd = get_quy_dinh()
    ket_thuc = thoi_gian + timedelta(minutes=thoi_luong)
    if ket_thuc.date() != thoi_gian.date() or thoi_gian.time() < qd.gio_mo_cua or ket_thuc.time() > qd.gio_dong_cua:
        return f"Chỉ đặt trong giờ mở cửa ({qd.gio_mo_cua.strftime('%H:%M')} - {qd.gio_dong_cua.strftime('%H:%M')})."
    return None


def kiem_tra_khach_trung_lich(khach_hang_id, thoi_gian, thoi_luong, bo_qua_id=None):
    dau_ngay = datetime.combine(thoi_gian.date(), time.min)
    cuoi_ngay = datetime.combine(thoi_gian.date(), time.max)

    query = DatLich.query.filter(
        DatLich.khach_hang_id == khach_hang_id,
        DatLich.thoi_gian >= dau_ngay,
        DatLich.thoi_gian <= cuoi_ngay,
        DatLich.trang_thai != TrangThaiLich.DA_HUY
    )
    if bo_qua_id:
        query = query.filter(DatLich.id != bo_qua_id)

    for l in query.all():
        if co_trung_gio(thoi_gian, thoi_luong, l.thoi_gian, l.thoi_luong):
            return f"Khách đã có lịch trùng lúc {l.thoi_gian.strftime('%H:%M')}."
    return None


def kiem_tra_ktv_ranh(ktv_id, thoi_gian, thoi_luong, bo_qua_id=None):
    qd = get_quy_dinh()
    dau_ngay = datetime.combine(thoi_gian.date(), time.min)
    cuoi_ngay = datetime.combine(thoi_gian.date(), time.max)

    query = DatLich.query.filter(
        DatLich.ky_thuat_vien_id == ktv_id,
        DatLich.thoi_gian >= dau_ngay,
        DatLich.thoi_gian <= cuoi_ngay,
        DatLich.trang_thai != TrangThaiLich.DA_HUY
    )
    if bo_qua_id:
        query = query.filter(DatLich.id != bo_qua_id)

    ds_lich = query.all()
    if len(ds_lich) >= qd.gioi_han_khach_ngay:
        return f"KTV đã đủ giới hạn {qd.gioi_han_khach_ngay} khách/ngày."

    for l in ds_lich:
        if co_trung_gio(thoi_gian, thoi_luong, l.thoi_gian, l.thoi_luong):
            return f"KTV bị trùng lịch lúc {l.thoi_gian.strftime('%H:%M')}."
    return None


def goi_y_gio_trong(dich_vu_id, ngay_str, ktv_id=None):
    if not dich_vu_id or not ngay_str:
        return []

    dv = DichVu.query.get(int(dich_vu_id))
    if not dv:
        return []

    try:
        ngay = datetime.strptime(ngay_str, "%Y-%m-%d").date()
    except ValueError:
        return []

    if ktv_id:
        ktv = KyThuatVien.query.get(int(ktv_id))
        ds_ktv = [ktv] if ktv else []
    else:
        ds_ktv = load_ktv()

    qd = get_quy_dinh()
    gio_hien_tai = datetime.combine(ngay, qd.gio_mo_cua)
    gio_dong_cua = datetime.combine(ngay, qd.gio_dong_cua)
    ket_qua = []

    while gio_hien_tai + timedelta(minutes=dv.thoi_luong) <= gio_dong_cua:
        if gio_hien_tai > datetime.now():
            for k in ds_ktv:
                if kiem_tra_ktv_ranh(k.id, gio_hien_tai, dv.thoi_luong) is None:
                    ket_qua.append(gio_hien_tai.strftime("%H:%M"))
                    break
        gio_hien_tai += timedelta(minutes=30)

    return ket_qua


# ==============================================================================
# 3. KHÁCH HÀNG & LỄ TÂN: ĐẶT LỊCH, ĐỔI LỊCH, HỦY LỊCH & PHÂN CÔNG
# ==============================================================================
def get_dat_lich_by_id(lich_id):
    return DatLich.query.get(lich_id)


def load_lich_khach(khach_hang_id):
    return DatLich.query.filter_by(khach_hang_id=khach_hang_id).order_by(DatLich.thoi_gian.desc()).all()


def load_thong_bao(khach_hang_id):
    return ThongBao.query.join(DatLich).filter(
        DatLich.khach_hang_id == khach_hang_id
    ).order_by(ThongBao.thoi_diem_gui.desc()).limit(10).all()


def load_dat_lich(ngay_str=None, trang_thai=None, kw=None):
    query = DatLich.query.join(KhachHang)

    if ngay_str:
        try:
            ngay = datetime.strptime(ngay_str, "%Y-%m-%d").date()
            query = query.filter(
                DatLich.thoi_gian >= datetime.combine(ngay, time.min),
                DatLich.thoi_gian <= datetime.combine(ngay, time.max)
            )
        except ValueError:
            pass

    if trang_thai and trang_thai in TrangThaiLich.__members__:
        query = query.filter(DatLich.trang_thai == TrangThaiLich[trang_thai])

    if kw:
        kw = kw.strip()
        query = query.filter(
            KhachHang.ho_ten.contains(kw) | KhachHang.so_dien_thoai.contains(kw)
        )

    return query.order_by(DatLich.thoi_gian.desc()).all()


def dat_lich_online(khach_hang_id, dich_vu_id, ngay_str, gio_str):
    if not dich_vu_id or not ngay_str or not gio_str:
        return "Vui lòng nhập đủ dịch vụ, ngày và giờ."

    dv = DichVu.query.get(int(dich_vu_id))
    if not dv or not dv.dang_hoat_dong:
        return "Dịch vụ không tồn tại hoặc đã ngừng hoạt động."

    try:
        thoi_gian = datetime.strptime(f"{ngay_str} {gio_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        return "Ngày hoặc giờ không hợp lệ."

    err = kiem_tra_gio_mo_cua(thoi_gian, dv.thoi_luong)
    if err:
        return err

    err = kiem_tra_khach_trung_lich(khach_hang_id, thoi_gian, dv.thoi_luong)
    if err:
        return err

    # Lưu chốt thời lượng dịch vụ tại thời điểm đặt (C2, C12)
    lich = DatLich(
        thoi_gian=thoi_gian,
        thoi_luong=dv.thoi_luong,
        trang_thai=TrangThaiLich.CHO_XAC_NHAN,
        khach_hang_id=khach_hang_id,
        dich_vu_id=dv.id
    )
    db.session.add(lich)
    db.session.flush()
    tao_thong_bao(lich.id, f"Đã đặt lịch {dv.ten_dich_vu} lúc {thoi_gian.strftime('%d/%m/%Y %H:%M')}. Chờ xác nhận.")
    db.session.commit()
    return None


def tao_lich_truc_tiep(le_tan_id, ho_ten, sdt, dich_vu_id, ngay_str, gio_str, ktv_id=None):
    sdt = (sdt or "").strip()
    ho_ten = (ho_ten or "").strip()

    if not re.fullmatch(r"0\d{9}", sdt):
        return "Số điện thoại phải gồm 10 số và bắt đầu bằng 0."

    kh = KhachHang.query.filter_by(so_dien_thoai=sdt).first()
    if not kh and not ho_ten:
        return "Khách mới chưa có hồ sơ, vui lòng nhập họ tên."

    if not dich_vu_id or not ngay_str or not gio_str:
        return "Vui lòng nhập đủ dịch vụ, ngày và giờ."

    dv = DichVu.query.get(int(dich_vu_id))
    if not dv or not dv.dang_hoat_dong:
        return "Dịch vụ không tồn tại hoặc đã ngừng hoạt động."

    try:
        thoi_gian = datetime.strptime(f"{ngay_str} {gio_str}", "%Y-%m-%d %H:%M")
    except ValueError:
        return "Ngày hoặc giờ không hợp lệ."

    err = kiem_tra_gio_mo_cua(thoi_gian, dv.thoi_luong)
    if err:
        return err

    if kh:
        err = kiem_tra_khach_trung_lich(kh.id, thoi_gian, dv.thoi_luong)
        if err:
            return err

    trang_thai = TrangThaiLich.CHO_XAC_NHAN
    ktv = None
    if ktv_id:
        ktv = KyThuatVien.query.get(int(ktv_id))
        if not ktv:
            return "Kỹ thuật viên không hợp lệ."
        err = kiem_tra_ktv_ranh(ktv.id, thoi_gian, dv.thoi_luong)
        if err:
            return err
        trang_thai = TrangThaiLich.DA_XAC_NHAN

    # Nếu chưa có SĐT thì tạo khách vãng lai (tai_khoan=None) theo C18, C19
    if not kh:
        kh = KhachHang(ho_ten=ho_ten, so_dien_thoai=sdt, tai_khoan=None, mat_khau=None)
        db.session.add(kh)
        db.session.flush()

    lich = DatLich(
        thoi_gian=thoi_gian,
        thoi_luong=dv.thoi_luong,
        trang_thai=trang_thai,
        khach_hang_id=kh.id,
        dich_vu_id=dv.id,
        le_tan_id=le_tan_id,
        ky_thuat_vien_id=ktv.id if ktv else None
    )
    db.session.add(lich)
    db.session.flush()
    tao_thong_bao(lich.id, f"Lễ tân đã tạo lịch {dv.ten_dich_vu} lúc {thoi_gian.strftime('%d/%m/%Y %H:%M')}.")
    db.session.commit()
    return None


def phan_cong_ktv(lich_id, le_tan_id, ktv_id):
    lich = DatLich.query.get(lich_id)
    if not lich:
        return "Không tìm thấy lịch đặt."
    if lich.trang_thai in (TrangThaiLich.DA_HUY, TrangThaiLich.HOAN_THANH):
        return "Không thể phân công lịch đã hủy hoặc đã hoàn thành."
    if lich.phieu_dich_vu:
        return "Không thể đổi KTV vì lịch đã có phiếu dịch vụ."
    if not ktv_id:
        return "Vui lòng chọn kỹ thuật viên."

    ktv = KyThuatVien.query.get(int(ktv_id))
    if not ktv:
        return "Kỹ thuật viên không tồn tại."

    err = kiem_tra_ktv_ranh(ktv.id, lich.thoi_gian, lich.thoi_luong, bo_qua_id=lich.id)
    if err:
        return err

    lich.ky_thuat_vien_id = ktv.id
    lich.le_tan_id = le_tan_id
    lich.trang_thai = TrangThaiLich.DA_XAC_NHAN
    tao_thong_bao(lich.id, f"Lịch lúc {lich.thoi_gian.strftime('%d/%m/%Y %H:%M')} đã xác nhận. KTV: {ktv.ho_ten}.")
    db.session.commit()
    return None


def doi_lich(lich_id, ngay_str, gio_str, dich_vu_id=None, khach_hang_id=None, le_tan_id=None):
    lich = DatLich.query.get(lich_id)
    if not lich:
        return "Không tìm thấy lịch đặt."
    if khach_hang_id and lich.khach_hang_id != khach_hang_id:
        return "Bạn không có quyền đổi lịch này."
    if lich.trang_thai in (TrangThaiLich.DA_HUY, TrangThaiLich.HOAN_THANH):
        return "Không thể đổi lịch đã hủy hoặc đã hoàn thành."
    if lich.phieu_dich_vu:
        return "Không thể đổi lịch vì đã có phiếu dịch vụ."

    if not ngay_str or not gio_str:
        return "Vui lòng nhập đầy đủ ngày và giờ mới."

    dv = DichVu.query.get(int(dich_vu_id)) if dich_vu_id else lich.dich_vu
    if not dv:
        return "Dịch vụ không tồn tại."

    try:
        thoi_gian_moi = datetime.strptime(f"{ngay_str.strip()} {gio_str.strip()}", "%Y-%m-%d %H:%M")
    except ValueError:
        return "Ngày hoặc giờ không đúng định dạng (giờ 24h, VD: 14:30)."

    err = kiem_tra_gio_mo_cua(thoi_gian_moi, dv.thoi_luong)
    if err:
        return err

    err = kiem_tra_khach_trung_lich(lich.khach_hang_id, thoi_gian_moi, dv.thoi_luong, bo_qua_id=lich.id)
    if err:
        return err

    thoi_gian_cu = lich.thoi_gian.strftime("%d/%m/%Y %H:%M")
    ghi_chu_ktv = ""

    # Nếu lịch đã có KTV, kiểm tra KTV cũ có rảnh ở giờ mới không
    if lich.ky_thuat_vien_id:
        err_ktv = kiem_tra_ktv_ranh(lich.ky_thuat_vien_id, thoi_gian_moi, dv.thoi_luong, bo_qua_id=lich.id)
        if err_ktv:
            lich.ky_thuat_vien_id = None
            lich.trang_thai = TrangThaiLich.CHO_XAC_NHAN
            ghi_chu_ktv = " (KTV cũ bận ở giờ mới, chờ phân công lại)."

    lich.dich_vu_id = dv.id
    lich.thoi_luong = dv.thoi_luong
    lich.thoi_gian = thoi_gian_moi
    if le_tan_id:
        lich.le_tan_id = le_tan_id

    nguoi_doi = "Lễ tân" if le_tan_id else "Khách hàng"
    tao_thong_bao(
        lich.id,
        f"{nguoi_doi} đã đổi lịch {dv.ten_dich_vu} từ {thoi_gian_cu} sang {thoi_gian_moi.strftime('%d/%m/%Y %H:%M')}{ghi_chu_ktv}"
    )
    db.session.commit()
    return None


def huy_lich(lich_id, le_tan_id=None, khach_hang_id=None):
    lich = DatLich.query.get(lich_id)
    if not lich:
        return "Không tìm thấy lịch đặt."
    if khach_hang_id and lich.khach_hang_id != khach_hang_id:
        return "Bạn không có quyền hủy lịch này."
    if lich.trang_thai in (TrangThaiLich.DA_HUY, TrangThaiLich.HOAN_THANH):
        return "Không thể hủy lịch đã hoàn thành hoặc đã hủy."
    if lich.phieu_dich_vu:
        return "Không thể hủy lịch đã có phiếu dịch vụ."

    lich.trang_thai = TrangThaiLich.DA_HUY
    if le_tan_id:
        lich.le_tan_id = le_tan_id
    tao_thong_bao(lich.id, f"Lịch {lich.dich_vu.ten_dich_vu} lúc {lich.thoi_gian.strftime('%d/%m/%Y %H:%M')} đã bị hủy.")
    db.session.commit()
    return None


# ==============================================================================
# 4. KỸ THUẬT VIÊN: LỊCH LÀM VIỆC & PHIẾU DỊCH VỤ
# ==============================================================================
def load_lich_ktv(ktv_id, ngay_str=None, trang_thai=None):
    query = DatLich.query.filter(
        DatLich.ky_thuat_vien_id == ktv_id,
        DatLich.trang_thai != TrangThaiLich.DA_HUY
    )

    if ngay_str:
        try:
            ngay = datetime.strptime(ngay_str, "%Y-%m-%d").date()
            query = query.filter(
                DatLich.thoi_gian >= datetime.combine(ngay, time.min),
                DatLich.thoi_gian <= datetime.combine(ngay, time.max)
            )
        except ValueError:
            pass

    if trang_thai == "DA_XAC_NHAN":
        query = query.filter(DatLich.trang_thai == TrangThaiLich.DA_XAC_NHAN)
    elif trang_thai == "HOAN_THANH":
        query = query.filter(DatLich.trang_thai == TrangThaiLich.HOAN_THANH)

    return query.order_by(DatLich.thoi_gian.asc()).all()


def get_phieu_by_lich(lich_id):
    return PhieuDichVu.query.filter_by(dat_lich_id=lich_id).first()


def lap_phieu_dich_vu(lich_id, ktv_id, thoi_luong_str, ghi_chu="", phan_hoi=""):
    lich = DatLich.query.get(lich_id)
    if not lich or lich.ky_thuat_vien_id != ktv_id:
        return "Không tìm thấy lịch hoặc bạn không phụ trách lịch này."
    if lich.trang_thai != TrangThaiLich.DA_XAC_NHAN or get_phieu_by_lich(lich.id):
        return "Lịch này không thể lập phiếu dịch vụ."

    try:
        thoi_luong = int(thoi_luong_str)
    except ValueError:
        return "Thời lượng thực hiện phải là số nguyên."

    if thoi_luong <= 0:
        return "Thời lượng thực hiện phải lớn hơn 0."

    # Chốt giá dịch vụ tại thời điểm lập phiếu (C6, C12)
    phieu = PhieuDichVu(
        dat_lich_id=lich.id,
        thoi_luong=thoi_luong,
        gia=lich.dich_vu.gia,
        ghi_chu=ghi_chu.strip(),
        phan_hoi=phan_hoi.strip()
    )
    db.session.add(phieu)

    lich.trang_thai = TrangThaiLich.HOAN_THANH
    tao_thong_bao(
        lich.id,
        f"Dịch vụ {lich.dich_vu.ten_dich_vu} lúc {lich.thoi_gian.strftime('%d/%m/%Y %H:%M')} đã hoàn thành."
    )
    db.session.commit()
    return None


# ==============================================================================
# 5. THU NGÂN & KHÁCH HÀNG: HÓA ĐƠN & THANH TOÁN
# ==============================================================================
def load_giam_gia():
    return ChinhSachGiamGia.query.all()


def load_phieu_chua_lap_hd(kw=None):
    # Lấy các phiếu dịch vụ chưa xuất hiện trong bảng chi_tiet_hoa_don (C9)
    query = PhieuDichVu.query.outerjoin(ChiTietHoaDon).filter(
        ChiTietHoaDon.id == None
    ).join(DatLich).join(KhachHang)

    if kw:
        kw = kw.strip()
        query = query.filter(
            KhachHang.ho_ten.contains(kw) | KhachHang.so_dien_thoai.contains(kw)
        )

    return query.order_by(DatLich.thoi_gian.desc()).all()


def load_hoa_don(trang_thai=None, kw=None):
    query = HoaDon.query.join(KhachHang)

    if trang_thai == "CHUA_THANH_TOAN":
        query = query.filter(HoaDon.trang_thai == TrangThaiTT.CHUA_THANH_TOAN)
    elif trang_thai == "DA_THANH_TOAN":
        query = query.filter(HoaDon.trang_thai == TrangThaiTT.DA_THANH_TOAN)

    if kw:
        kw = kw.strip()
        query = query.filter(
            KhachHang.ho_ten.contains(kw) | KhachHang.so_dien_thoai.contains(kw)
        )

    return query.order_by(HoaDon.ngay_lap.desc()).all()


def load_hoa_don_khach(khach_hang_id, trang_thai=None):
    query = HoaDon.query.filter_by(khach_hang_id=khach_hang_id)

    if trang_thai == "CHUA_THANH_TOAN":
        query = query.filter(HoaDon.trang_thai == TrangThaiTT.CHUA_THANH_TOAN)
    elif trang_thai == "DA_THANH_TOAN":
        query = query.filter(HoaDon.trang_thai == TrangThaiTT.DA_THANH_TOAN)

    return query.order_by(HoaDon.ngay_lap.desc()).all()


def get_hoa_don_by_id(hd_id):
    return HoaDon.query.get(hd_id)


def lap_hoa_don(thu_ngan_id, ds_phieu_id, giam_gia_id=None):
    if not ds_phieu_id:
        return None, "Vui lòng chọn ít nhất 1 phiếu dịch vụ."

    ds_phieu = []
    for pid in ds_phieu_id:
        p = PhieuDichVu.query.get(int(pid))
        if not p:
            return None, "Có phiếu dịch vụ không tồn tại."
        if p.chi_tiet_hoa_don:
            return None, f"Phiếu #{p.id} đã được lập hóa đơn trước đó."
        ds_phieu.append(p)

    # Tất cả phiếu trong 1 hóa đơn phải thuộc cùng 1 khách hàng
    khach_hang_id = ds_phieu[0].dat_lich.khach_hang_id
    for p in ds_phieu:
        if p.dat_lich.khach_hang_id != khach_hang_id:
            return None, "Các phiếu dịch vụ trong cùng một hóa đơn phải của cùng một khách hàng."

    qd = get_quy_dinh()
    cs_giam = None
    phan_tram_giam = 0.0
    if giam_gia_id:
        cs_giam = ChinhSachGiamGia.query.get(int(giam_gia_id))
        if not cs_giam:
            return None, "Chính sách giảm giá không tồn tại."
        if cs_giam.phan_tram > qd.giam_gia_toi_da:
            return None, f"Mức giảm giá vượt quá giới hạn cho phép ({qd.giam_gia_toi_da}%)."
        phan_tram_giam = cs_giam.phan_tram

    hd = HoaDon(
        khach_hang_id=khach_hang_id,
        thu_ngan_id=thu_ngan_id,
        trang_thai=TrangThaiTT.CHUA_THANH_TOAN
    )
    db.session.add(hd)
    db.session.flush()

    tong_tien = 0.0
    for p in ds_phieu:
        tien_giam = p.gia * phan_tram_giam / 100
        sau_giam = p.gia - tien_giam
        tien_vat = sau_giam * qd.muc_vat / 100
        thanh_tien = sau_giam + tien_vat

        ct = ChiTietHoaDon(
            hoa_don_id=hd.id,
            phieu_dich_vu_id=p.id,
            chinh_sach_giam_gia_id=cs_giam.id if cs_giam else None,
            giam_gia=tien_giam,
            vat=tien_vat
        )
        db.session.add(ct)
        tong_tien += thanh_tien

    # Lưu chốt tổng tiền hóa đơn (C10)
    hd.tong_tien = tong_tien
    db.session.commit()
    return hd, None


def xac_nhan_thanh_toan(hd_id, phuong_thuc):
    hd = HoaDon.query.get(hd_id)
    if not hd:
        return "Không tìm thấy hóa đơn."
    if hd.trang_thai == TrangThaiTT.DA_THANH_TOAN:
        return "Hóa đơn này đã được thanh toán rồi."

    if phuong_thuc == "TIEN_MAT":
        hd.phuong_thuc = PhuongThuc.TIEN_MAT
    elif phuong_thuc == "CHUYEN_KHOAN":
        hd.phuong_thuc = PhuongThuc.CHUYEN_KHOAN
    else:
        return "Vui lòng chọn phương thức thanh toán hợp lệ."

    hd.trang_thai = TrangThaiTT.DA_THANH_TOAN
    hd.ngay_thanh_toan = datetime.now()

    for ct in hd.chi_tiet:
        tao_thong_bao(
            ct.phieu_dich_vu.dat_lich_id,
            f"Hóa đơn #{hd.id} đã thanh toán thành công ({hd.tong_tien:,.0f}đ). Cảm ơn quý khách!"
        )

    db.session.commit()
    return None


# ==============================================================================
# 6. QUẢN LÝ SPA: QUY ĐỊNH, GIẢM GIÁ & DỊCH VỤ
# ==============================================================================
def cap_nhat_quy_dinh(muc_vat_str, gioi_han_str, giam_toi_da_str, mo_cua_str, dong_cua_str, quan_ly_id=None):
    try:
        muc_vat = float(muc_vat_str)
        gioi_han = int(gioi_han_str)
        giam_toi_da = float(giam_toi_da_str)
    except ValueError:
        return "VAT, giới hạn khách và giảm giá tối đa phải là số hợp lệ."

    if muc_vat < 0 or muc_vat > 100:
        return "Mức VAT phải từ 0% đến 100%."
    if gioi_han < 1:
        return "Giới hạn khách/ngày của KTV phải lớn hơn hoặc bằng 1."
    if giam_toi_da < 0 or giam_toi_da > 100:
        return "Mức giảm giá tối đa phải từ 0% đến 100%."

    try:
        gio_mo = datetime.strptime(mo_cua_str.strip(), "%H:%M").time()
        gio_dong = datetime.strptime(dong_cua_str.strip(), "%H:%M").time()
    except ValueError:
        return "Giờ mở/đóng cửa phải đúng định dạng 24h (VD: 08:00, 20:00)."

    if gio_mo >= gio_dong:
        return "Giờ mở cửa phải nhỏ hơn giờ đóng cửa."

    qd_cu = get_quy_dinh()
    # Nếu không có giá trị nào thay đổi thì không tạo thêm dòng lịch sử thừa
    if (qd_cu and qd_cu.muc_vat == muc_vat and qd_cu.gioi_han_khach_ngay == gioi_han
            and qd_cu.giam_gia_toi_da == giam_toi_da and qd_cu.gio_mo_cua == gio_mo
            and qd_cu.gio_dong_cua == gio_dong):
        return None

    # Đánh dấu các bản quy định cũ hết hiệu lực
    QuyDinh.query.filter_by(dang_ap_dung=True).update({"dang_ap_dung": False})

    # Tạo bản quy định mới áp dụng từ thời điểm hiện tại
    qd_moi = QuyDinh(
        muc_vat=muc_vat,
        gioi_han_khach_ngay=gioi_han,
        giam_gia_toi_da=giam_toi_da,
        gio_mo_cua=gio_mo,
        gio_dong_cua=gio_dong,
        dang_ap_dung=True,
        ngay_ap_dung=datetime.now()
    )
    if hasattr(QuyDinh, "quan_ly_id"):
        qd_moi.quan_ly_id = quan_ly_id or (qd_cu.quan_ly_id if qd_cu else None)

    db.session.add(qd_moi)
    db.session.commit()
    return None


def get_giam_gia_by_id(gg_id):
    return ChinhSachGiamGia.query.get(gg_id)


def luu_giam_gia(gg_id, ten, phan_tram_str):
    ten = ten.strip()
    if not ten:
        return "Vui lòng nhập tên chính sách giảm giá."

    try:
        phan_tram = float(phan_tram_str)
    except ValueError:
        return "Phần trăm giảm giá phải là số."

    qd = get_quy_dinh()
    if phan_tram < 0 or phan_tram > qd.giam_gia_toi_da:
        return f"Phần trăm giảm giá phải từ 0% đến tối đa {qd.giam_gia_toi_da}%."

    if gg_id:
        gg = ChinhSachGiamGia.query.get(int(gg_id))
        if not gg:
            return "Không tìm thấy chính sách giảm giá."
        gg.ten = ten
        gg.phan_tram = phan_tram
    else:
        gg = ChinhSachGiamGia(ten=ten, phan_tram=phan_tram)
        db.session.add(gg)

    db.session.commit()
    return None


def xoa_giam_gia(gg_id):
    gg = ChinhSachGiamGia.query.get(gg_id)
    if not gg:
        return "Không tìm thấy chính sách giảm giá."

    da_dung = ChiTietHoaDon.query.filter_by(chinh_sach_giam_gia_id=gg.id).first()
    if da_dung:
        return "Không thể xóa vì chính sách này đã áp dụng trên hóa đơn."

    db.session.delete(gg)
    db.session.commit()
    return None


def get_dich_vu_by_id(dv_id):
    return DichVu.query.get(dv_id)


def luu_dich_vu(dv_id, ma_dv, ten_dv, thoi_luong_str, gia_str):
    ma_dv = ma_dv.strip().upper()
    ten_dv = ten_dv.strip()

    if not ma_dv or not ten_dv:
        return "Vui lòng nhập đầy đủ mã và tên dịch vụ."

    try:
        thoi_luong = int(thoi_luong_str)
        gia = float(gia_str)
    except ValueError:
        return "Thời lượng và giá phải là số hợp lệ."

    # Kiểm tra ràng buộc C5 và giá không âm
    if thoi_luong < 15 or thoi_luong > 120:
        return "Thời lượng dịch vụ phải từ 15 đến 120 phút."
    if gia < 0:
        return "Giá dịch vụ không được âm."

    # Chỉ kiểm tra trùng mã trong các dịch vụ đang hoạt động (C4)
    trung = DichVu.query.filter_by(ma_dich_vu=ma_dv, dang_hoat_dong=True).first()
    if trung and (not dv_id or trung.id != int(dv_id)):
        return f"Mã dịch vụ {ma_dv} đang được sử dụng."

    if dv_id:
        dv_cu = DichVu.query.get(int(dv_id))
        if not dv_cu or not dv_cu.dang_hoat_dong:
            return "Không tìm thấy dịch vụ đang hoạt động."

        # Nếu thông tin giống hệt bản cũ thì không tạo bản mới thừa
        if (dv_cu.ma_dich_vu == ma_dv and dv_cu.ten_dich_vu == ten_dv
                and dv_cu.thoi_luong == thoi_luong and dv_cu.gia == gia):
            return None

        # Giữ lại bản cũ trong lịch sử
        dv_cu.dang_hoat_dong = False
        dv_cu.trang_thai = "Bản cũ (đã sửa)"
        dv_cu.ngay_cap_nhat = datetime.now()

        # Tạo bản mới đang hoạt động
        dv_moi = DichVu(
            ma_dich_vu=ma_dv,
            ten_dich_vu=ten_dv,
            thoi_luong=thoi_luong,
            gia=gia,
            dang_hoat_dong=True,
            trang_thai="Đang hoạt động",
            ngay_cap_nhat=datetime.now()
        )
        db.session.add(dv_moi)
    else:
        dv = DichVu(
            ma_dich_vu=ma_dv,
            ten_dich_vu=ten_dv,
            thoi_luong=thoi_luong,
            gia=gia,
            dang_hoat_dong=True,
            trang_thai="Đang hoạt động",
            ngay_cap_nhat=datetime.now()
        )
        db.session.add(dv)

    db.session.commit()
    return None


def xoa_dich_vu(dv_id):
    dv = DichVu.query.get(dv_id)
    if not dv or not dv.dang_hoat_dong:
        return "Không tìm thấy dịch vụ."

    # Xóa mềm: vẫn giữ bản ghi trong DB cho lịch đặt, hóa đơn và thống kê cũ
    dv.dang_hoat_dong = False
    dv.trang_thai = "Đã xóa"
    dv.ngay_cap_nhat = datetime.now()
    db.session.commit()
    return None

# ==============================================================================
# 7. QUẢN TRỊ VIÊN: NHÂN VIÊN & BÁO CÁO THỐNG KÊ
# ==============================================================================
def load_nhan_vien(vai_tro=None, kw=None):
    query = NguoiDung.query.filter(NguoiDung.vai_tro != VaiTro.KHACH_HANG)

    if vai_tro and vai_tro in VaiTro.__members__ and vai_tro != "KHACH_HANG":
        query = query.filter(NguoiDung.vai_tro == VaiTro[vai_tro])

    if kw:
        kw = kw.strip()
        query = query.filter(
            NguoiDung.ho_ten.contains(kw) | NguoiDung.tai_khoan.contains(kw)
        )

    return query.order_by(NguoiDung.id.asc()).all()


def get_nhan_vien_by_id(nv_id):
    nv = NguoiDung.query.get(nv_id)
    if nv and nv.vai_tro != VaiTro.KHACH_HANG:
        return nv
    return None


def luu_nhan_vien(nv_id, ho_ten, tai_khoan, mat_khau, vai_tro_str):
    ho_ten = ho_ten.strip()
    tai_khoan = tai_khoan.strip()

    if not ho_ten:
        return "Vui lòng nhập họ tên nhân viên."

    # Trường hợp sửa nhân viên
    if nv_id:
        nv = get_nhan_vien_by_id(int(nv_id))
        if not nv:
            return "Không tìm thấy tài khoản nhân viên."

        nv.ho_ten = ho_ten
        if mat_khau:
            if len(mat_khau) < 6:
                return "Mật khẩu mới phải có ít nhất 6 ký tự."
            nv.mat_khau = hash_md5(mat_khau)

        db.session.commit()
        return None

    # Trường hợp thêm nhân viên mới
    if not tai_khoan or " " in tai_khoan or len(tai_khoan) < 4:
        return "Tên đăng nhập phải từ 4 ký tự và không chứa khoảng trắng."
    if NguoiDung.query.filter_by(tai_khoan=tai_khoan).first():
        return "Tên đăng nhập đã tồn tại."
    if not mat_khau or len(mat_khau) < 6:
        return "Mật khẩu phải có ít nhất 6 ký tự."

    lop_nv = {
        "LE_TAN": LeTan,
        "KY_THUAT_VIEN": KyThuatVien,
        "THU_NGAN": ThuNgan,
        "QUAN_TRI_VIEN": QuanTriVien,
        "QUAN_LY": QuanLy,
    }
    cls = lop_nv.get(vai_tro_str)
    if not cls:
        return "Vai trò nhân viên không hợp lệ."

    # Ràng buộc chỉ có duy nhất 1 Quản lý Spa
    if vai_tro_str == "QUAN_LY" and QuanLy.query.first():
        return "Hệ thống chỉ cho phép duy nhất 1 tài khoản Quản lý Spa."

    nv = cls(ho_ten=ho_ten, tai_khoan=tai_khoan, mat_khau=hash_md5(mat_khau))
    db.session.add(nv)
    db.session.commit()
    return None


def xoa_nhan_vien(nv_id, current_user_id):
    nv = get_nhan_vien_by_id(nv_id)
    if not nv:
        return "Không tìm thấy tài khoản nhân viên."
    if nv.id == current_user_id:
        return "Không thể tự xóa tài khoản đang đăng nhập."
    if nv.vai_tro == VaiTro.QUAN_LY:
        return "Không thể xóa tài khoản Quản lý Spa."

    co_lich = DatLich.query.filter(
        (DatLich.le_tan_id == nv.id) | (DatLich.ky_thuat_vien_id == nv.id)
    ).first()
    co_hd = HoaDon.query.filter_by(thu_ngan_id=nv.id).first()
    if co_lich or co_hd:
        return "Không thể xóa vì nhân viên này đã có dữ liệu lịch đặt hoặc hóa đơn liên quan."

    db.session.delete(nv)
    db.session.commit()
    return None


def thong_ke_doanh_thu_thang(nam):
    return db.session.query(
        extract("month", HoaDon.ngay_thanh_toan).label("thang"),
        func.count(HoaDon.id).label("so_hoa_don"),
        func.sum(HoaDon.tong_tien).label("doanh_thu")
    ).filter(
        HoaDon.trang_thai == TrangThaiTT.DA_THANH_TOAN,
        extract("year", HoaDon.ngay_thanh_toan) == nam
    ).group_by(
        extract("month", HoaDon.ngay_thanh_toan)
    ).order_by(
        extract("month", HoaDon.ngay_thanh_toan)
    ).all()


def thong_ke_dich_vu(nam, thang=None):
    query = db.session.query(
        DichVu.ma_dich_vu,
        DichVu.ten_dich_vu,
        func.count(ChiTietHoaDon.id).label("so_luot"),
        func.sum(PhieuDichVu.gia - ChiTietHoaDon.giam_gia + ChiTietHoaDon.vat).label("doanh_thu")
    ).join(DatLich, DatLich.dich_vu_id == DichVu.id) \
     .join(PhieuDichVu, PhieuDichVu.dat_lich_id == DatLich.id) \
     .join(ChiTietHoaDon, ChiTietHoaDon.phieu_dich_vu_id == PhieuDichVu.id) \
     .join(HoaDon, HoaDon.id == ChiTietHoaDon.hoa_don_id) \
     .filter(
         HoaDon.trang_thai == TrangThaiTT.DA_THANH_TOAN,
         extract("year", HoaDon.ngay_thanh_toan) == nam
     )

    if thang:
        query = query.filter(extract("month", HoaDon.ngay_thanh_toan) == thang)

    return query.group_by(
        DichVu.id, DichVu.ma_dich_vu, DichVu.ten_dich_vu
    ).order_by(func.count(ChiTietHoaDon.id).desc()).all()