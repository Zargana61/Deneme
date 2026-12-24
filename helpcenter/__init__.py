from flask import Blueprint

helpcenter_bp = Blueprint("helpcenter", __name__, url_prefix="/help")

from . import routes  # noqa: E402,F401
