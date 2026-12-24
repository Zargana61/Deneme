from flask import Blueprint

roles_bp = Blueprint(
    "admin_roles",
    __name__,
    template_folder="templates",
    url_prefix="/roles"
)

from . import routes
