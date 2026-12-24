from flask import Blueprint

maildesk_bp = Blueprint("maildesk", __name__, template_folder="templates")

from . import routes  # noqa: E402,F401
