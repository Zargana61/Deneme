from flask import Blueprint

logs_bp = Blueprint(
    "admin_logs",
    __name__,
    template_folder="templates",
    url_prefix="/logs"
)

from . import routes
