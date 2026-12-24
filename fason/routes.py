from flask import render_template

from . import fason_bp
from shared.helpers import requires_permission


@fason_bp.route('/')
@requires_permission('FASON', 'GORUNTULE')
def index():
    return render_template('fason/index.html')
