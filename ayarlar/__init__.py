from flask import Blueprint

ayarlar_bp = Blueprint('ayarlar', __name__, template_folder='templates')

from . import routes
