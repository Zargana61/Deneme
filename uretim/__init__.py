from flask import Blueprint

uretim_bp = Blueprint('uretim', __name__, template_folder='templates')

from . import routes
