from flask import render_template
from . import logs_bp
from adminpanel.utils import role_required


@logs_bp.route("/")
@role_required("SA")
def index():
    return render_template("adminpanel/logs/index.html")
