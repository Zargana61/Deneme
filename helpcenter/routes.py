from flask import abort, jsonify, redirect, render_template, request, session, url_for

from shared.helpers import is_admin_user

from . import helpcenter_bp
from .content import FIELD_HELP, ARTICLES, categories, get_article, search_articles


@helpcenter_bp.before_request
def require_login():
    if session.get("user_id"):
        return None
    if request.path.startswith("/help/api/"):
        return jsonify({"success": False, "message": "Yardım içeriği için oturum açmalısınız."}), 401
    return redirect(url_for("auth.login"))


def _visible_articles():
    admin = is_admin_user()
    return [article for article in ARTICLES if not article.get("admin_only") or admin]


def _visible_article(article):
    if not article:
        return None
    if article.get("admin_only") and not is_admin_user():
        return None
    return article


@helpcenter_bp.get("/")
def index():
    query = request.args.get("q", "")
    category = request.args.get("category", "")
    visible = _visible_articles()
    filtered = search_articles(query, category)
    visible_slugs = {item["slug"] for item in visible}
    articles = [item for item in filtered if item["slug"] in visible_slugs]
    return render_template(
        "helpcenter/index.html",
        articles=articles,
        categories=categories(),
        query=query,
        selected_category=category,
        is_admin=is_admin_user(),
    )


@helpcenter_bp.get("/article/<slug>")
def article(slug):
    item = _visible_article(get_article(slug))
    if not item:
        abort(404)
    related = []
    for related_slug in item.get("related", []):
        related_item = _visible_article(get_article(related_slug))
        if related_item:
            related.append(related_item)
    return render_template(
        "helpcenter/article.html",
        article=item,
        related=related,
        is_admin=is_admin_user(),
    )


@helpcenter_bp.get("/api/field/<path:field_key>")
def field_help(field_key):
    item = FIELD_HELP.get(field_key)
    if not item or (item.get("admin_only") and not is_admin_user()):
        return jsonify({"success": False, "message": "Yardım içeriği bulunamadı."}), 404
    return jsonify({"success": True, "field": item})
