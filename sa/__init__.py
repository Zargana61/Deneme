"""Sistem Yöneticisi (SA) paneli."""

from flask import Blueprint

sa_bp = Blueprint("sa", __name__, url_prefix="/sa")

from . import routes  # noqa: E402,F401
