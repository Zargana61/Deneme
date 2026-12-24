from flask import Blueprint

cari_bp = Blueprint('cari', __name__, template_folder='templates')

from . import routes

from . import hareket_routes
from . import doviz_routes
