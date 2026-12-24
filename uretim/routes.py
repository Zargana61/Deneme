from flask import render_template

from . import uretim_bp
from shared.helpers import requires_permission


@uretim_bp.route('/')
@requires_permission('URETIM', 'GORUNTULE')
def index():
    return render_template('uretim/index.html')


@uretim_bp.route('/planlama/')
@requires_permission('URETIM', 'GORUNTULE')
def planlama():
    return render_template('uretim/planlama.html')


@uretim_bp.route('/kesimhane/')
@requires_permission('URETIM', 'GORUNTULE')
def kesimhane():
    return render_template('uretim/kesimhane.html')
