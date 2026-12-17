from flask import render_template, request, redirect, url_for
from flask_login import login_user, logout_user, login_required
from spaapp import app, login, dao


@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)


@app.route("/")
@login_required
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register_view():
    err_msg = None
    if request.method == "POST":
        name = request.form.get("name")
        username = request.form.get("username")
        password = request.form.get("password")
        confirm = request.form.get("confirm")
        phone = request.form.get("phone")

        if password == confirm:
            try:
                dao.add_user(name=name, username=username, password=password, phone=phone)
                # Đăng ký xong chuyển thẳng sang trang đăng nhập kèm thông báo.
                return redirect(url_for("login_view", msg="Đăng ký thành công! Vui lòng đăng nhập."))
            except Exception as ex:
                err_msg = str(ex)
        else:
            err_msg = "Mật khẩu xác nhận không khớp!"

    return render_template("register.html", err_msg=err_msg)


@app.route("/login", methods=["GET", "POST"])
def login_view():
    err_msg = None
    msg = request.args.get("msg")

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        user = dao.auth_user(username=username, password=password)

        if user:
            login_user(user=user)
            return redirect(url_for("index"))
        else:
            err_msg = "Tên đăng nhập hoặc mật khẩu không đúng!"

    return render_template("login.html", err_msg=err_msg, msg=msg)


@app.route("/logout")
def logout_view():
    logout_user()
    return redirect(url_for("login_view"))


if __name__ == "__main__":
    app.run(debug=True)