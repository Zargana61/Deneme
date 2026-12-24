from flask import Blueprint

siparis_bp = Blueprint('siparis', __name__, template_folder='templates')

from . import routes
