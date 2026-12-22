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


# --- 6 TRANG ĐÍCH TẠM THỜI CHO 6 VAI TRÒ ---
@app.route("/khach-hang")
@login_required
@role_required(VaiTro.KHACH_HANG)
def khach_hang_home():
    return render_template("index.html", page_name="Đặt lịch, lịch sử và hóa đơn của tôi")


@app.route("/le-tan/dat-lich")
@login_required
@role_required(VaiTro.LE_TAN)
def le_tan_dat_lich():
    return render_template("index.html", page_name="Danh sách đặt lịch")


@app.route("/ktv/lich-lam-viec")
@login_required
@role_required(VaiTro.KY_THUAT_VIEN)
def ktv_lich_lam_viec():
    return render_template("index.html", page_name="Lịch làm việc của tôi")


@app.route("/thu-ngan/lap-hoa-don")
@login_required
@role_required(VaiTro.THU_NGAN)
def thu_ngan_lap_hoa_don():
    return render_template("index.html", page_name="Lập hóa đơn thanh toán")


@app.route("/quan-tri/bao-cao")
@login_required
@role_required(VaiTro.QUAN_TRI_VIEN)
def qtv_bao_cao():
    return render_template("index.html", page_name="Báo cáo thống kê")


@app.route("/quan-ly/quy-dinh")
@login_required
@role_required(VaiTro.QUAN_LY)
def quan_ly_quy_dinh():
    return render_template("index.html", page_name="Quy định hệ thống")


@app.errorhandler(403)
def forbidden(e):
    return "<h3>403 - Không có quyền truy cập</h3><a href='/'>Quay về trang của bạn</a>", 403


if __name__ == "__main__":
    app.run(debug=True)