# app.py
from __future__ import annotations
import os
from typing import Dict, List
from flask import Flask, render_template, request, redirect, url_for, flash
from dotenv import load_dotenv
from redis.exceptions import RedisError

from db_kv import get_r, next_id, get_book, save_book, delete_book, iter_books

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-please-change")

r = get_r()

def to_bool(s: str) -> bool:
    return str(s).strip().lower() in ("s","si","sí","y","yes","1","true","on")

@app.get("/")
def index():
    q = (request.args.get("q") or "").strip().lower()
    field = (request.args.get("field") or "titulo").lower()
    if field not in ("titulo","autor","genero"):
        field = "titulo"

    try:
        books = list(iter_books(r))
        if q:
            books = [(bid, d) for bid, d in books if q in str(d.get(field,"")).lower()]
        books.sort(key=lambda x: int(x[0]))
        return render_template("index.html", books=books, q=q, field=field)
    except RedisError as e:
        flash(f"No se pudo leer datos de KeyDB/Redis: {e}", "danger")
        return render_template("index.html", books=[], q=q, field=field)

@app.get("/add")
def add_form():
    return render_template("form.html", book=None)

@app.post("/add")
def add_post():
    titulo = (request.form.get("titulo") or "").strip()
    autor  = (request.form.get("autor") or "").strip()
    genero = (request.form.get("genero") or "").strip()
    leido  = to_bool(request.form.get("leido"))

    if not titulo or not autor or not genero:
        flash("Completa título, autor y género.", "warning")
        return redirect(url_for("add_form"))

    try:
        bid = next_id(r)
        save_book(r, bid, {"titulo": titulo, "autor": autor, "genero": genero, "leido": leido})
        flash("Libro agregado.", "success")
    except RedisError as e:
        flash(f"Error al agregar: {e}", "danger")
    return redirect(url_for("index"))

@app.get("/edit/<book_id>")
def edit_form(book_id: str):
    book = get_book(r, book_id)
    if not book:
        flash("Libro no encontrado.", "warning")
        return redirect(url_for("index"))
    return render_template("form.html", book={"id": book_id, **book})

@app.post("/edit/<book_id>")
def edit_post(book_id: str):
    book = get_book(r, book_id)
    if not book:
        flash("Libro no encontrado.", "warning")
        return redirect(url_for("index"))

    titulo = (request.form.get("titulo") or "").strip()
    autor  = (request.form.get("autor") or "").strip()
    genero = (request.form.get("genero") or "").strip()
    leido  = to_bool(request.form.get("leido"))

    if not titulo or not autor or not genero:
        flash("Completa título, autor y género.", "warning")
        return redirect(url_for("edit_form", book_id=book_id))

    try:
        book.update({"titulo": titulo, "autor": autor, "genero": genero, "leido": leido})
        save_book(r, book_id, book)
        flash("Libro actualizado.", "success")
    except RedisError as e:
        flash(f"Error al actualizar: {e}", "danger")
    return redirect(url_for("index"))

# Confirmación (GET) y eliminación (POST)
@app.get("/delete/<book_id>")
def delete_confirm(book_id: str):
    book = get_book(r, book_id)
    return render_template("confirm_delete.html", book=book, book_id=book_id)

@app.post("/delete/<book_id>")
def delete_post(book_id: str):
    try:
        deleted = delete_book(r, book_id)
        if deleted:
            flash("Libro eliminado.", "info")
        else:
            flash("Libro no encontrado.", "warning")
    except RedisError as e:
        flash(f"Error al eliminar: {e}", "danger")
    return redirect(url_for("index"))

if __name__ == "__main__":
    try:
        r.ping()
    except Exception as e:
        print(f"❌ No se pudo conectar a KeyDB/Redis: {e}")
        raise SystemExit(1)
    app.run(debug=True)