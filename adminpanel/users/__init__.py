from flask import Blueprint

users_bp = Blueprint(
    "admin_users",
    __name__,
    template_folder="templates",
    url_prefix="/users"
)

from . import routes
