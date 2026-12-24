from flask import Blueprint

modelhane_bp = Blueprint('modelhane', __name__, template_folder='templates')

from . import routes  # noqa: E402,F401
