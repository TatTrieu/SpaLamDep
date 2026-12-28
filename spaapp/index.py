import csv
import io
from datetime import date
from flask import render_template, request, redirect, url_for, Response
from flask_login import login_user, logout_user, login_required, current_user
from spaapp import app, login, dao
from spaapp.models import VaiTro
from spaapp.decorator import anonymous_required, role_required


# ==============================================================================
# 1. XÁC THỰC, ĐIỀU HƯỚNG & HỒ SƠ CÁ NHÂN
# ==============================================================================
@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)


def get_home_url(user):
    routes = {
        VaiTro.KHACH_HANG: "khach_hang_home",
        VaiTro.LE_TAN: "le_tan_dat_lich",
        VaiTro.KY_THUAT_VIEN: "ktv_lich_lam_viec",
        VaiTro.THU_NGAN: "thu_ngan_lap_hoa_don",
        VaiTro.QUAN_TRI_VIEN: "qtv_bao_cao",
        VaiTro.QUAN_LY: "quan_ly_quy_dinh",
    }
    return url_for(routes.get(user.vai_tro, "login_view"))


@app.route("/")
@login_required
def index():
    return redirect(get_home_url(current_user))


@app.route("/login", methods=["GET", "POST"])
@anonymous_required
def login_view():
    errors = {}
    err_msg = None
    msg = request.args.get("msg")
    tai_khoan = ""

    if request.method == "POST":
        tai_khoan = request.form.get("tai_khoan", "").strip()
        mat_khau = request.form.get("mat_khau", "")

        if not tai_khoan:
            errors["tai_khoan"] = "Vui lòng nhập tên đăng nhập."
        if not mat_khau:
            errors["mat_khau"] = "Vui lòng nhập mật khẩu."

        if not errors:
            user = dao.auth_user(tai_khoan, mat_khau)
            if user:
                login_user(user)
                return redirect(get_home_url(user))
            err_msg = "Tên đăng nhập hoặc mật khẩu không đúng."

    return render_template("login.html", errors=errors, err_msg=err_msg, msg=msg, tai_khoan=tai_khoan)


@app.route("/register", methods=["GET", "POST"])
@anonymous_required
def register_view():
    errors = {}
    data = {}

    if request.method == "POST":
        data = {
            "ho_ten": request.form.get("ho_ten", ""),
            "so_dien_thoai": request.form.get("so_dien_thoai", ""),
            "tai_khoan": request.form.get("tai_khoan", ""),
        }
        avatar = request.files.get("avatar")

        try:
            user, errors, linked = dao.register_customer(
                data["ho_ten"],
                data["so_dien_thoai"],
                data["tai_khoan"],
                request.form.get("mat_khau", ""),
                request.form.get("nhap_lai", ""),
                avatar=avatar
            )
        except Exception as ex:
            errors["chung"] = f"Tải ảnh đại diện thất bại: {str(ex)}"
            user = None

        if user:
            msg = "Đăng ký thành công! Vui lòng đăng nhập."
            if linked:
                msg = "Đăng ký thành công và đã liên kết với hồ sơ cũ! Vui lòng đăng nhập."
            return redirect(url_for("login_view", msg=msg))

    return render_template("register.html", errors=errors, data=data)


@app.route("/logout")
@login_required
def logout_view():
    logout_user()
    return redirect(url_for("login_view"))


@app.route("/ho-so", methods=["GET", "POST"])
@login_required
def ho_so_view():
    err_msg = request.args.get("err_msg")
    msg = request.args.get("msg")

    if request.method == "POST":
        ho_ten = request.form.get("ho_ten", "")
        sdt = request.form.get("so_dien_thoai")
        avatar = request.files.get("avatar")

        try:
            err_msg = dao.cap_nhat_ho_so(current_user.id, ho_ten, avatar=avatar, sdt=sdt)
        except Exception as ex:
            err_msg = f"Tải ảnh lên thất bại: {str(ex)}"

        if not err_msg:
            return redirect(url_for("ho_so_view", msg="Cập nhật hồ sơ thành công!"))

    return render_template(
        "ho_so.html",
        page_name="Hồ sơ cá nhân",
        msg=msg,
        err_msg=err_msg
    )


@app.route("/doi-mat-khau", methods=["POST"])
@login_required
def doi_mat_khau_view():
    mk_cu = request.form.get("mat_khau_cu", "")
    mk_moi = request.form.get("mat_khau_moi", "")
    nhap_lai = request.form.get("nhap_lai", "")

    err_msg = dao.doi_mat_khau(current_user.id, mk_cu, mk_moi, nhap_lai)
    if err_msg:
        return redirect(url_for("ho_so_view", err_msg=err_msg))
    return redirect(url_for("ho_so_view", msg="Đổi mật khẩu thành công!"))


# ==============================================================================
# 2. KHÁCH HÀNG: ĐẶT LỊCH, ĐỔI/HỦY LỊCH & HÓA ĐƠN
# ==============================================================================
@app.route("/khach-hang", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.KHACH_HANG)
def khach_hang_home():
    err_msg = request.args.get("err_msg")
    msg = request.args.get("msg")
    today = date.today().strftime("%Y-%m-%d")

    dich_vu_id = request.args.get("dich_vu_id")
    ngay = request.args.get("ngay", today)
    gio = ""

    if request.method == "POST":
        dich_vu_id = request.form.get("dich_vu_id")
        ngay = request.form.get("ngay")
        gio = request.form.get("gio")

        err_msg = dao.dat_lich_online(current_user.id, dich_vu_id, ngay, gio)
        if not err_msg:
            return redirect(url_for("khach_hang_home", msg="Đặt lịch thành công! Vui lòng chờ xác nhận."))

    return render_template(
        "khach_hang.html",
        page_name="Đặt lịch & Lịch sử",
        msg=msg,
        err_msg=err_msg,
        today=today,
        dich_vu_id=dich_vu_id,
        ngay=ngay,
        gio=gio,
        ds_dich_vu=dao.load_dich_vu(),
        ds_gio_trong=dao.goi_y_gio_trong(dich_vu_id, ngay),
        ds_lich=dao.load_lich_khach(current_user.id),
        ds_thong_bao=dao.load_thong_bao(current_user.id)
    )


@app.route("/khach-hang/doi-lich/<int:lich_id>", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.KHACH_HANG)
def khach_hang_doi_lich(lich_id):
    lich = dao.get_dat_lich_by_id(lich_id)
    if not lich or lich.khach_hang_id != current_user.id:
        return redirect(url_for("khach_hang_home", err_msg="Không tìm thấy lịch đặt."))
    if lich.trang_thai.name in ("DA_HUY", "HOAN_THANH") or lich.phieu_dich_vu:
        return redirect(url_for("khach_hang_home", err_msg="Lịch này không thể đổi."))

    err_msg = None
    today = date.today().strftime("%Y-%m-%d")
    dich_vu_id = request.args.get("dich_vu_id", str(lich.dich_vu_id))
    ngay = request.args.get("ngay", lich.thoi_gian.strftime("%Y-%m-%d"))
    gio = request.args.get("gio", lich.thoi_gian.strftime("%H:%M"))

    if request.method == "POST":
        dich_vu_id = request.form.get("dich_vu_id")
        ngay = request.form.get("ngay", "")
        gio = request.form.get("gio", "")

        err_msg = dao.doi_lich(lich.id, ngay, gio, dich_vu_id=dich_vu_id, khach_hang_id=current_user.id)
        if not err_msg:
            return redirect(url_for("khach_hang_home", msg=f"Đã đổi lịch #{lich.id} thành công!"))

    return render_template(
        "doi_lich.html",
        page_name=f"Đổi lịch #{lich.id}",
        err_msg=err_msg,
        today=today,
        lich=lich,
        dich_vu_id=dich_vu_id,
        ngay=ngay,
        gio=gio,
        ds_dich_vu=dao.load_dich_vu(),
        ds_gio_trong=dao.goi_y_gio_trong(dich_vu_id, ngay),
        action_url=url_for("khach_hang_doi_lich", lich_id=lich.id),
        back_url=url_for("khach_hang_home")
    )


@app.route("/khach-hang/huy/<int:lich_id>", methods=["POST"])
@login_required
@role_required(VaiTro.KHACH_HANG)
def khach_hang_huy(lich_id):
    err = dao.huy_lich(lich_id, khach_hang_id=current_user.id)
    if err:
        return redirect(url_for("khach_hang_home", err_msg=err))
    return redirect(url_for("khach_hang_home", msg="Đã hủy lịch hẹn."))


@app.route("/khach-hang/hoa-don")
@login_required
@role_required(VaiTro.KHACH_HANG)
def khach_hang_hoa_don():
    trang_thai = request.args.get("trang_thai", "")

    return render_template(
        "khach_hang_hoa_don.html",
        page_name="Hóa đơn của tôi",
        err_msg=request.args.get("err_msg"),
        trang_thai=trang_thai,
        ds_hoa_don=dao.load_hoa_don_khach(current_user.id, trang_thai)
    )


@app.route("/khach-hang/hoa-don/<int:hd_id>")
@login_required
@role_required(VaiTro.KHACH_HANG)
def khach_hang_chi_tiet_hoa_don(hd_id):
    hd = dao.get_hoa_don_by_id(hd_id)
    if not hd or hd.khach_hang_id != current_user.id:
        return redirect(url_for("khach_hang_hoa_don", err_msg="Không tìm thấy hóa đơn."))

    return render_template(
        "khach_hang_chi_tiet_hoa_don.html",
        page_name=f"Chi tiết hóa đơn #{hd.id}",
        hd=hd
    )


# ==============================================================================
# 3. LỄ TÂN: QUẢN LÝ LỊCH ĐẶT, TẠO LỊCH & PHÂN CÔNG
# ==============================================================================
@app.route("/le-tan/dat-lich")
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_dat_lich():
    ngay = request.args.get("ngay", "")
    trang_thai = request.args.get("trang_thai", "")
    kw = request.args.get("kw", "")

    return render_template(
        "le_tan_dat_lich.html",
        page_name="Danh sách đặt lịch",
        msg=request.args.get("msg"),
        err_msg=request.args.get("err_msg"),
        ngay=ngay,
        trang_thai=trang_thai,
        kw=kw,
        ds_ktv=dao.load_ktv(),
        ds_lich=dao.load_dat_lich(ngay, trang_thai, kw)
    )


@app.route("/le-tan/tao-lich", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_tao_lich():
    err_msg = None
    today = date.today().strftime("%Y-%m-%d")

    ho_ten = ""
    sdt = ""
    dich_vu_id = request.args.get("dich_vu_id")
    ktv_id = request.args.get("ktv_id")
    ngay = request.args.get("ngay", today)
    gio = ""

    if request.method == "POST":
        ho_ten = request.form.get("ho_ten", "")
        sdt = request.form.get("so_dien_thoai", "")
        dich_vu_id = request.form.get("dich_vu_id")
        ktv_id = request.form.get("ktv_id")
        ngay = request.form.get("ngay")
        gio = request.form.get("gio")

        err_msg = dao.tao_lich_truc_tiep(current_user.id, ho_ten, sdt, dich_vu_id, ngay, gio, ktv_id)
        if not err_msg:
            return redirect(url_for("le_tan_dat_lich", msg="Tạo lịch trực tiếp thành công!"))

    return render_template(
        "le_tan_tao_lich.html",
        page_name="Tạo lịch trực tiếp",
        err_msg=err_msg,
        today=today,
        ho_ten=ho_ten,
        sdt=sdt,
        dich_vu_id=dich_vu_id,
        ktv_id=ktv_id,
        ngay=ngay,
        gio=gio,
        ds_dich_vu=dao.load_dich_vu(),
        ds_ktv=dao.load_ktv(),
        ds_gio_trong=dao.goi_y_gio_trong(dich_vu_id, ngay, ktv_id)
    )


@app.route("/le-tan/phan-cong/<int:lich_id>", methods=["POST"])
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_phan_cong(lich_id):
    ktv_id = request.form.get("ky_thuat_vien_id")
    err = dao.phan_cong_ktv(lich_id, current_user.id, ktv_id)
    if err:
        return redirect(url_for("le_tan_dat_lich", err_msg=err))
    return redirect(url_for("le_tan_dat_lich", msg="Đã xác nhận và phân công KTV."))


@app.route("/le-tan/doi-lich/<int:lich_id>", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_doi_lich(lich_id):
    lich = dao.get_dat_lich_by_id(lich_id)
    if not lich:
        return redirect(url_for("le_tan_dat_lich", err_msg="Không tìm thấy lịch đặt."))
    if lich.trang_thai.name in ("DA_HUY", "HOAN_THANH") or lich.phieu_dich_vu:
        return redirect(url_for("le_tan_dat_lich", err_msg="Lịch này không thể đổi."))

    err_msg = None
    today = date.today().strftime("%Y-%m-%d")
    dich_vu_id = request.args.get("dich_vu_id", str(lich.dich_vu_id))
    ngay = request.args.get("ngay", lich.thoi_gian.strftime("%Y-%m-%d"))
    gio = request.args.get("gio", lich.thoi_gian.strftime("%H:%M"))

    if request.method == "POST":
        dich_vu_id = request.form.get("dich_vu_id")
        ngay = request.form.get("ngay", "")
        gio = request.form.get("gio", "")

        err_msg = dao.doi_lich(lich.id, ngay, gio, dich_vu_id=dich_vu_id, le_tan_id=current_user.id)
        if not err_msg:
            return redirect(url_for("le_tan_dat_lich", msg=f"Đã đổi lịch #{lich.id} thành công!"))

    return render_template(
        "doi_lich.html",
        page_name=f"Đổi lịch #{lich.id}",
        err_msg=err_msg,
        today=today,
        lich=lich,
        dich_vu_id=dich_vu_id,
        ngay=ngay,
        gio=gio,
        ds_dich_vu=dao.load_dich_vu(),
        ds_gio_trong=dao.goi_y_gio_trong(dich_vu_id, ngay),
        action_url=url_for("le_tan_doi_lich", lich_id=lich.id),
        back_url=url_for("le_tan_dat_lich")
    )


@app.route("/le-tan/huy/<int:lich_id>", methods=["POST"])
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_huy(lich_id):
    err = dao.huy_lich(lich_id, le_tan_id=current_user.id)
    if err:
        return redirect(url_for("le_tan_dat_lich", err_msg=err))
    return redirect(url_for("le_tan_dat_lich", msg="Đã hủy lịch đặt."))


# ==============================================================================
# 4. KỸ THUẬT VIÊN: LỊCH LÀM VIỆC & PHIẾU DỊCH VỤ
# ==============================================================================
@app.route("/ktv/lich-lam-viec")
@login_required
@role_required(VaiTro.KY_THUAT_VIEN)
def ktv_lich_lam_viec():
    ngay = request.args.get("ngay", "")
    trang_thai = request.args.get("trang_thai", "")

    return render_template(
        "ktv_lich_lam_viec.html",
        page_name="Lịch làm việc của tôi",
        msg=request.args.get("msg"),
        err_msg=request.args.get("err_msg"),
        ngay=ngay,
        trang_thai=trang_thai,
        ds_lich=dao.load_lich_ktv(current_user.id, ngay, trang_thai)
    )


@app.route("/ktv/phieu-dich-vu/<int:lich_id>", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.KY_THUAT_VIEN)
def ktv_phieu_dich_vu(lich_id):
    lich = dao.get_dat_lich_by_id(lich_id)
    if not lich or lich.ky_thuat_vien_id != current_user.id:
        return redirect(url_for("ktv_lich_lam_viec", err_msg="Không tìm thấy lịch hoặc bạn không phụ trách lịch này."))

    phieu = dao.get_phieu_by_lich(lich.id)
    err_msg = None
    thoi_luong = lich.thoi_luong
    ghi_chu = ""
    phan_hoi = ""

    if request.method == "POST" and not phieu:
        thoi_luong = request.form.get("thoi_luong", "")
        ghi_chu = request.form.get("ghi_chu", "")
        phan_hoi = request.form.get("phan_hoi", "")

        err_msg = dao.lap_phieu_dich_vu(lich.id, current_user.id, thoi_luong, ghi_chu, phan_hoi)
        if not err_msg:
            return redirect(url_for("ktv_phieu_dich_vu", lich_id=lich.id, msg="Lập phiếu dịch vụ thành công!"))

    return render_template(
        "ktv_phieu_dich_vu.html",
        page_name=f"Phiếu dịch vụ - Lịch #{lich.id}",
        msg=request.args.get("msg"),
        err_msg=err_msg,
        lich=lich,
        phieu=phieu,
        thoi_luong=thoi_luong,
        ghi_chu=ghi_chu,
        phan_hoi=phan_hoi
    )


# ==============================================================================
# 5. THU NGÂN: LẬP HÓA ĐƠN & THANH TOÁN
# ==============================================================================
@app.route("/thu-ngan/lap-hoa-don", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.THU_NGAN)
def thu_ngan_lap_hoa_don():
    err_msg = None
    kw = request.args.get("kw", "")

    if request.method == "POST":
        ds_phieu_id = request.form.getlist("phieu_id")
        giam_gia_id = request.form.get("giam_gia_id")

        hd, err_msg = dao.lap_hoa_don(current_user.id, ds_phieu_id, giam_gia_id)
        if not err_msg:
            return redirect(url_for("thu_ngan_chi_tiet_hoa_don", hd_id=hd.id, msg="Lập hóa đơn thành công!"))

    return render_template(
        "thu_ngan_lap_hoa_don.html",
        page_name="Lập hóa đơn thanh toán",
        msg=request.args.get("msg"),
        err_msg=err_msg,
        kw=kw,
        quy_dinh=dao.get_quy_dinh(),
        ds_giam_gia=dao.load_giam_gia(),
        ds_phieu=dao.load_phieu_chua_lap_hd(kw)
    )


@app.route("/thu-ngan/hoa-don")
@login_required
@role_required(VaiTro.THU_NGAN)
def thu_ngan_hoa_don():
    trang_thai = request.args.get("trang_thai", "")
    kw = request.args.get("kw", "")

    return render_template(
        "thu_ngan_hoa_don.html",
        page_name="Hóa đơn đã lập",
        msg=request.args.get("msg"),
        err_msg=request.args.get("err_msg"),
        trang_thai=trang_thai,
        kw=kw,
        ds_hoa_don=dao.load_hoa_don(trang_thai, kw)
    )


@app.route("/thu-ngan/hoa-don/<int:hd_id>", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.THU_NGAN)
def thu_ngan_chi_tiet_hoa_don(hd_id):
    hd = dao.get_hoa_don_by_id(hd_id)
    if not hd:
        return redirect(url_for("thu_ngan_hoa_don", err_msg="Không tìm thấy hóa đơn."))

    err_msg = None
    if request.method == "POST":
        phuong_thuc = request.form.get("phuong_thuc")
        err_msg = dao.xac_nhan_thanh_toan(hd.id, phuong_thuc)
        if not err_msg:
            return redirect(url_for("thu_ngan_chi_tiet_hoa_don", hd_id=hd.id, msg="Xác nhận thanh toán thành công!"))

    return render_template(
        "thu_ngan_chi_tiet_hoa_don.html",
        page_name=f"Chi tiết hóa đơn #{hd.id}",
        msg=request.args.get("msg"),
        err_msg=err_msg,
        hd=hd
    )


# ==============================================================================
# 6. QUẢN LÝ SPA: QUY ĐỊNH, GIẢM GIÁ & DỊCH VỤ
# ==============================================================================
@app.route("/quan-ly/quy-dinh", methods=["GET", "POST"])
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_quy_dinh():
    err_msg = request.args.get("err_msg")
    msg = request.args.get("msg")

    if request.method == "POST":
        err_msg = dao.cap_nhat_quy_dinh(
            request.form.get("muc_vat", ""),
            request.form.get("gioi_han_khach_ngay", ""),
            request.form.get("giam_gia_toi_da", ""),
            request.form.get("gio_mo_cua", ""),
            request.form.get("gio_dong_cua", ""),
            quan_ly_id=current_user.id
        )
        if not err_msg:
            return redirect(url_for("quan_ly_quy_dinh", msg="Cập nhật quy định hệ thống thành công!"))

    edit_gg_id = request.args.get("edit_gg_id")
    gg_sua = dao.get_giam_gia_by_id(int(edit_gg_id)) if edit_gg_id else None

    return render_template(
        "quan_ly_quy_dinh.html",
        page_name="Quy định & Giảm giá",
        msg=msg,
        err_msg=err_msg,
        qd=dao.get_quy_dinh(),
        ds_lich_su_qd=dao.load_lich_su_quy_dinh(),
        ds_giam_gia=dao.load_giam_gia(),
        gg_sua=gg_sua
    )


@app.route("/quan-ly/giam-gia/luu", methods=["POST"])
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_luu_giam_gia():
    gg_id = request.form.get("id")
    ten = request.form.get("ten", "")
    phan_tram = request.form.get("phan_tram", "")

    err_msg = dao.luu_giam_gia(gg_id, ten, phan_tram)
    if err_msg:
        return redirect(url_for("quan_ly_quy_dinh", err_msg=err_msg))
    return redirect(url_for("quan_ly_quy_dinh", msg="Đã lưu chính sách giảm giá!"))


@app.route("/quan-ly/giam-gia/xoa/<int:gg_id>", methods=["POST"])
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_xoa_giam_gia(gg_id):
    err_msg = dao.xoa_giam_gia(gg_id)
    if err_msg:
        return redirect(url_for("quan_ly_quy_dinh", err_msg=err_msg))
    return redirect(url_for("quan_ly_quy_dinh", msg="Đã xóa chính sách giảm giá."))


@app.route("/quan-ly/dich-vu")
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_dich_vu():
    kw = request.args.get("kw", "")
    edit_id = request.args.get("edit_id")
    dv_sua = dao.get_dich_vu_by_id(int(edit_id)) if edit_id else None
    if dv_sua and not dv_sua.dang_hoat_dong:
        dv_sua = None

    return render_template(
        "quan_ly_dich_vu.html",
        page_name="Quản lý dịch vụ",
        msg=request.args.get("msg"),
        err_msg=request.args.get("err_msg"),
        kw=kw,
        ds_dich_vu=dao.load_dich_vu(kw),
        ds_lich_su_dv=dao.load_lich_su_dich_vu(kw),
        dv_sua=dv_sua
    )


@app.route("/quan-ly/dich-vu/luu", methods=["POST"])
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_luu_dich_vu():
    dv_id = request.form.get("id")
    ma_dv = request.form.get("ma_dich_vu", "")
    ten_dv = request.form.get("ten_dich_vu", "")
    thoi_luong = request.form.get("thoi_luong", "")
    gia = request.form.get("gia", "")

    err_msg = dao.luu_dich_vu(dv_id, ma_dv, ten_dv, thoi_luong, gia)
    if err_msg:
        return redirect(url_for("quan_ly_dich_vu", err_msg=err_msg))
    return redirect(url_for("quan_ly_dich_vu", msg="Đã lưu dịch vụ thành công!"))


@app.route("/quan-ly/dich-vu/xoa/<int:dv_id>", methods=["POST"])
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_xoa_dich_vu(dv_id):
    err_msg = dao.xoa_dich_vu(dv_id)
    if err_msg:
        return redirect(url_for("quan_ly_dich_vu", err_msg=err_msg))
    return redirect(url_for("quan_ly_dich_vu", msg="Đã xóa dịch vụ."))


# ==============================================================================
# 7. QUẢN TRỊ VIÊN: BÁO CÁO THỐNG KÊ & QUẢN LÝ NHÂN VIÊN
# ==============================================================================
@app.route("/quan-tri/bao-cao")
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_bao_cao():
    nam_hien_tai = date.today().year
    try:
        nam = int(request.args.get("nam", nam_hien_tai))
    except ValueError:
        nam = nam_hien_tai

    thang_str = request.args.get("thang", "")
    thang = int(thang_str) if thang_str.isdigit() and 1 <= int(thang_str) <= 12 else None

    tk_thang = dao.thong_ke_doanh_thu_thang(nam)
    tk_dich_vu = dao.thong_ke_dich_vu(nam, thang)

    if thang:
        tong_hoa_don = sum(r.so_hoa_don for r in tk_thang if int(r.thang) == thang)
        tong_doanh_thu = sum((r.doanh_thu or 0) for r in tk_thang if int(r.thang) == thang)
    else:
        tong_hoa_don = sum(r.so_hoa_don for r in tk_thang)
        tong_doanh_thu = sum((r.doanh_thu or 0) for r in tk_thang)

    tong_luot_dv = sum(r.so_luot for r in tk_dich_vu)

    return render_template(
        "qtv_bao_cao.html",
        page_name="Báo cáo thống kê",
        nam=nam,
        thang=thang,
        tk_thang=tk_thang,
        tk_dich_vu=tk_dich_vu,
        tong_hoa_don=tong_hoa_don,
        tong_doanh_thu=tong_doanh_thu,
        tong_luot_dv=tong_luot_dv
    )


@app.route("/quan-tri/bao-cao/xuat")
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_xuat_bao_cao():
    nam_hien_tai = date.today().year
    try:
        nam = int(request.args.get("nam", nam_hien_tai))
    except ValueError:
        nam = nam_hien_tai

    thang_str = request.args.get("thang", "")
    thang = int(thang_str) if thang_str.isdigit() and 1 <= int(thang_str) <= 12 else None

    tk_thang = dao.thong_ke_doanh_thu_thang(nam)
    tk_dich_vu = dao.thong_ke_dich_vu(nam, thang)

    output = io.StringIO()
    writer = csv.writer(output)

    ky_bao_cao = f"Tháng {thang}/{nam}" if thang else f"Năm {nam}"
    writer.writerow([f"BÁO CÁO THỐNG KÊ SPA - {ky_bao_cao}"])
    writer.writerow([])

    writer.writerow([f"I. DOANH THU THEO THÁNG (NĂM {nam})"])
    writer.writerow(["Tháng", "Số hóa đơn", "Doanh thu (VNĐ)"])
    tong_hd = 0
    tong_dt = 0
    for r in tk_thang:
        dt = round(r.doanh_thu or 0)
        writer.writerow([f"Tháng {int(r.thang)}", r.so_hoa_don, dt])
        tong_hd += r.so_hoa_don
        tong_dt += dt
    writer.writerow(["Tổng cộng", tong_hd, tong_dt])
    writer.writerow([])

    writer.writerow([f"II. THỐNG KÊ DỊCH VỤ ({ky_bao_cao})"])
    writer.writerow(["Mã dịch vụ", "Tên dịch vụ", "Số lượt", "Doanh thu (VNĐ)"])
    tong_luot = 0
    tong_dt_dv = 0
    for dv in tk_dich_vu:
        dt_dv = round(dv.doanh_thu or 0)
        writer.writerow([dv.ma_dich_vu, dv.ten_dich_vu, dv.so_luot, dt_dv])
        tong_luot += dv.so_luot
        tong_dt_dv += dt_dv
    writer.writerow(["", "Tổng cộng", tong_luot, tong_dt_dv])

    ten_file = f"bao_cao_spa_{nam}_T{thang}.csv" if thang else f"bao_cao_spa_{nam}.csv"
    return Response(
        output.getvalue().encode("utf-8-sig"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={ten_file}"}
    )


@app.route("/quan-tri/nhan-vien")
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_nhan_vien():
    vai_tro = request.args.get("vai_tro", "")
    kw = request.args.get("kw", "")
    edit_id = request.args.get("edit_id")
    nv_sua = dao.get_nhan_vien_by_id(int(edit_id)) if edit_id else None

    return render_template(
        "qtv_nhan_vien.html",
        page_name="Quản lý tài khoản nhân viên",
        msg=request.args.get("msg"),
        err_msg=request.args.get("err_msg"),
        vai_tro=vai_tro,
        kw=kw,
        ds_nhan_vien=dao.load_nhan_vien(vai_tro, kw),
        nv_sua=nv_sua
    )


@app.route("/quan-tri/nhan-vien/luu", methods=["POST"])
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_luu_nhan_vien():
    nv_id = request.form.get("id")
    ho_ten = request.form.get("ho_ten", "")
    tai_khoan = request.form.get("tai_khoan", "")
    mat_khau = request.form.get("mat_khau", "")
    vai_tro = request.form.get("vai_tro", "")

    err_msg = dao.luu_nhan_vien(nv_id, ho_ten, tai_khoan, mat_khau, vai_tro)
    if err_msg:
        return redirect(url_for("qtv_nhan_vien", err_msg=err_msg))
    return redirect(url_for("qtv_nhan_vien", msg="Đã lưu tài khoản nhân viên!"))


@app.route("/quan-tri/nhan-vien/xoa/<int:nv_id>", methods=["POST"])
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_xoa_nhan_vien(nv_id):
    err_msg = dao.xoa_nhan_vien(nv_id, current_user.id)
    if err_msg:
        return redirect(url_for("qtv_nhan_vien", err_msg=err_msg))
    return redirect(url_for("qtv_nhan_vien", msg="Đã xóa tài khoản nhân viên."))


# ==============================================================================
# 8. XỬ LÝ LỖI & CHẠY ỨNG DỤNG
# ==============================================================================
@app.errorhandler(403)
def forbidden(e):
    return "<h3>403 - Không có quyền truy cập</h3><a href='/'>Quay về trang của bạn</a>", 403


if __name__ == "__main__":
    app.run(debug=True)