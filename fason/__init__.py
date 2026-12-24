from flask import Blueprint

fason_bp = Blueprint('fason', __name__, template_folder='templates')

from . import routes
