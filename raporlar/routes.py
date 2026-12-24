from flask import render_template
from . import raporlar_bp
from shared.helpers import requires_permission


@raporlar_bp.route('/')
@requires_permission('RAPOR', 'GORUNTULE')
def index():
    return render_template('raporlar/index.html')
