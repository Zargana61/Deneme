from flask import Blueprint

raporlar_bp = Blueprint('raporlar', __name__, template_folder='templates')

from . import routes
