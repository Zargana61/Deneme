from flask import render_template
from . import ayarlar_bp
from shared.helpers import requires_permission


@ayarlar_bp.route('/')
@requires_permission('AYARLAR', 'GORUNTULE')
def index():
    return render_template('ayarlar/index.html')
