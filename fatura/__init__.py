from flask import Blueprint

fatura_bp = Blueprint('fatura', __name__, template_folder='templates')

from . import routes
