from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import cloudinary

app = Flask(__name__)
app.secret_key = "spa_secret_key_ou_2026"
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:root@localhost/spadb?charset=utf8mb4"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login = LoginManager(app)
login.login_view = "login_view"
login.login_message = "Vui lòng đăng nhập để tiếp tục."

cloudinary.config(
    cloud_name='dobee9dlb',
    api_key='479973514734755',
    api_secret='GuaGUXjwd0vJRE77M6wkBQ6tkdQ'
)