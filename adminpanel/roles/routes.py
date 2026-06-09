from flask import redirect, url_for
from . import roles_bp


@roles_bp.route("/")
def index():
    # Roles blueprint may be mounted separately; redirect to central admin roles page
    return redirect(url_for('admin.admin_roles'))
