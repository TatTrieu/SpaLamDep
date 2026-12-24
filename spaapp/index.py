from datetime import date
from flask import render_template, request, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user
from spaapp import app, login, dao
from spaapp.models import VaiTro
from spaapp.decorator import anonymous_required, role_required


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
        user, errors, linked = dao.register_customer(
            data["ho_ten"],
            data["so_dien_thoai"],
            data["tai_khoan"],
            request.form.get("mat_khau", ""),
            request.form.get("nhap_lai", ""),
        )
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


# --- KHÁCH HÀNG: ĐẶT LỊCH & LỊCH SỬ ---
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

    ds_gio_trong = dao.goi_y_gio_trong(dich_vu_id, ngay)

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
        ds_gio_trong=ds_gio_trong,
        ds_lich=dao.load_lich_khach(current_user.id),
        ds_thong_bao=dao.load_thong_bao(current_user.id)
    )


@app.route("/khach-hang/huy/<int:lich_id>", methods=["POST"])
@login_required
@role_required(VaiTro.KHACH_HANG)
def khach_hang_huy(lich_id):
    err = dao.huy_lich(lich_id, khach_hang_id=current_user.id)
    if err:
        return redirect(url_for("khach_hang_home", err_msg=err))
    return redirect(url_for("khach_hang_home", msg="Đã hủy lịch hẹn."))


# --- LỄ TÂN: DANH SÁCH ĐẶT LỊCH ---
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


@app.route("/le-tan/phan-cong/<int:lich_id>", methods=["POST"])
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_phan_cong(lich_id):
    ktv_id = request.form.get("ky_thuat_vien_id")
    err = dao.phan_cong_ktv(lich_id, current_user.id, ktv_id)
    if err:
        return redirect(url_for("le_tan_dat_lich", err_msg=err))
    return redirect(url_for("le_tan_dat_lich", msg="Đã xác nhận và phân công KTV."))


@app.route("/le-tan/huy/<int:lich_id>", methods=["POST"])
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_huy(lich_id):
    err = dao.huy_lich(lich_id, le_tan_id=current_user.id)
    if err:
        return redirect(url_for("le_tan_dat_lich", err_msg=err))
    return redirect(url_for("le_tan_dat_lich", msg="Đã hủy lịch đặt."))


# --- LỄ TÂN: TẠO LỊCH TRỰC TIẾP ---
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

    ds_gio_trong = dao.goi_y_gio_trong(dich_vu_id, ngay, ktv_id)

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
        ds_gio_trong=ds_gio_trong
    )


# --- KỸ THUẬT VIÊN: LỊCH LÀM VIỆC & LẬP PHIẾU DỊCH VỤ ---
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


# --- CÁC TRANG KHUNG CHO CÁC VAI TRÒ CÒN LẠI ---
@app.route("/thu-ngan/lap-hoa-don")
@login_required
@role_required(VaiTro.THU_NGAN)
def thu_ngan_lap_hoa_don():
    return render_template("index.html", page_name="Lập hóa đơn thanh toán")


@app.route("/thu-ngan/hoa-don")
@login_required
@role_required(VaiTro.THU_NGAN)
def thu_ngan_hoa_don():
    return render_template("index.html", page_name="Hóa đơn đã lập")


@app.route("/quan-tri/bao-cao")
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_bao_cao():
    return render_template("index.html", page_name="Báo cáo thống kê")


@app.route("/quan-tri/nhan-vien")
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_nhan_vien():
    return render_template("index.html", page_name="Quản lý tài khoản nhân viên")


@app.route("/quan-ly/quy-dinh")
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_quy_dinh():
    return render_template("index.html", page_name="Quy định hệ thống")


@app.route("/quan-ly/dich-vu")
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_dich_vu():
    return render_template("index.html", page_name="Quản lý dịch vụ")


@app.errorhandler(403)
def forbidden(e):
    return "<h3>403 - Không có quyền truy cập</h3><a href='/'>Quay về trang của bạn</a>", 403


if __name__ == "__main__":
    app.run(debug=True)