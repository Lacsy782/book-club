"""Book Club — учебный проект по дисциплине «Базы данных».

Веб-приложение на Flask и PostgreSQL: участники клуба, книги,
встречи, рецензии и угощения.
"""

import os

from flask import Flask, flash, redirect, render_template, request, url_for
from dotenv import load_dotenv
from psycopg import connect, errors as pg_errors
from psycopg.rows import dict_row

load_dotenv()

DB_SETTINGS = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "bookclub"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

app = Flask(__name__)
app.secret_key = "book-club-flash"


def query(sql, args=()):
    with connect(**DB_SETTINGS, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()


def run(sql, args=()):
    """Выполняет запрос на изменение и переводит ошибки БД в сообщения."""
    try:
        with connect(**DB_SETTINGS, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, args)
        return True
    except pg_errors.UniqueViolation:
        flash("Такая запись уже существует.", "error")
    except pg_errors.ForeignKeyViolation:
        flash("Операция невозможна: нарушена связь с другими данными.", "error")
    except pg_errors.CheckViolation:
        flash("Значение не проходит проверку ограничений.", "error")
    except pg_errors.Error as exc:
        flash(f"Ошибка базы данных: {str(exc).splitlines()[0]}", "error")
    return False


BOOK_SELECT = """
SELECT b.*, a.name AS author_name, g.title AS genre_title
FROM books b
JOIN authors a ON a.id = b.author_id
LEFT JOIN genres g ON g.id = b.genre_id
"""

# ---------------------------------------------------------------- Главная

@app.route("/")
def index():
    stats = query(
        """
        SELECT (SELECT count(*) FROM members)  AS members,
               (SELECT count(*) FROM books)    AS books,
               (SELECT count(*) FROM meetings) AS meetings,
               (SELECT count(*) FROM reviews)  AS reviews
        """
    )[0]
    meetings = query(
        """
        SELECT m.id, m.held_on, b.title AS book, v.title AS venue,
               count(a.id) AS attendees
        FROM meetings m
        JOIN books b ON b.id = m.book_id
        LEFT JOIN venues v ON v.id = m.venue_id
        LEFT JOIN attendance a ON a.meeting_id = m.id
        GROUP BY m.id, m.held_on, b.title, v.title
        ORDER BY m.held_on DESC
        LIMIT 5
        """
    )
    return render_template("index.html", stats=stats, meetings=meetings)

# ---------------------------------------------------------------- Книги

@app.route("/books")
def books():
    search = request.args.get("search", "").strip()
    sql = BOOK_SELECT
    args = ()
    if search:
        sql += " WHERE b.title ILIKE %s OR a.name ILIKE %s"
        args = (f"%{search}%", f"%{search}%")
    sql += " ORDER BY b.title"
    return render_template("books.html", books=query(sql, args), search=search)


@app.route("/books/add", methods=("GET", "POST"))
def book_add():
    if request.method == "POST":
        ok = run(
            """
            INSERT INTO books (title, author_id, genre_id, year, pages)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                request.form["title"].strip(),
                request.form["author_id"],
                request.form["genre_id"] or None,
                request.form["year"] or None,
                request.form["pages"] or None,
            ),
        )
        if ok:
            flash("Книга добавлена.", "success")
            return redirect(url_for("books"))
    return render_template(
        "book_form.html",
        book={},
        authors=query("SELECT * FROM authors ORDER BY name"),
        genres=query("SELECT * FROM genres ORDER BY title"),
    )


@app.route("/books/<int:book_id>")
def book_detail(book_id):
    book = query(BOOK_SELECT + " WHERE b.id = %s", (book_id,))[0]
    reviews = query(
        """
        SELECT r.*, m.name AS member_name
        FROM reviews r
        JOIN members m ON m.id = r.member_id
        WHERE r.book_id = %s
        ORDER BY r.created_on DESC
        """,
        (book_id,),
    )
    members = query("SELECT * FROM members ORDER BY name")
    return render_template("book_detail.html", book=book, reviews=reviews, members=members)


@app.route("/books/<int:book_id>/edit", methods=("GET", "POST"))
def book_edit(book_id):
    if request.method == "POST":
        ok = run(
            """
            UPDATE books
            SET title = %s, author_id = %s, genre_id = %s, year = %s, pages = %s
            WHERE id = %s
            """,
            (
                request.form["title"].strip(),
                request.form["author_id"],
                request.form["genre_id"] or None,
                request.form["year"] or None,
                request.form["pages"] or None,
                book_id,
            ),
        )
        if ok:
            flash("Изменения сохранены.", "success")
            return redirect(url_for("book_detail", book_id=book_id))
    book = query("SELECT * FROM books WHERE id = %s", (book_id,))[0]
    return render_template(
        "book_form.html",
        book=book,
        authors=query("SELECT * FROM authors ORDER BY name"),
        genres=query("SELECT * FROM genres ORDER BY title"),
    )


@app.route("/books/<int:book_id>/delete", methods=("POST",))
def book_delete(book_id):
    if run("DELETE FROM books WHERE id = %s", (book_id,)):
        flash("Книга удалена.", "success")
    return redirect(url_for("books"))


@app.route("/books/<int:book_id>/review", methods=("POST",))
def review_add(book_id):
    ok = run(
        """
        INSERT INTO reviews (book_id, member_id, rating, body)
        VALUES (%s, %s, %s, %s)
        """,
        (
            book_id,
            request.form["member_id"],
            request.form["rating"],
            request.form["body"].strip(),
        ),
    )
    if ok:
        flash("Рецензия добавлена.", "success")
    return redirect(url_for("book_detail", book_id=book_id))


@app.route("/reviews/<int:review_id>/delete", methods=("POST",))
def review_delete(review_id):
    run("DELETE FROM reviews WHERE id = %s", (review_id,))
    flash("Рецензия удалена.", "success")
    return redirect(url_for("book_detail", book_id=request.form["book_id"]))

# ---------------------------------------------------------------- Участники

@app.route("/members")
def members():
    rows = query(
        """
        SELECT m.*,
               (SELECT count(*) FROM attendance a WHERE a.member_id = m.id) AS visits,
               (SELECT count(*) FROM reviews r WHERE r.member_id = m.id)    AS reviews
        FROM members m
        ORDER BY m.name
        """
    )
    return render_template("members.html", members=rows)


@app.route("/members/add", methods=("GET", "POST"))
def member_add():
    if request.method == "POST":
        ok = run(
            "INSERT INTO members (name, email, joined_on) VALUES (%s, %s, %s)",
            (
                request.form["name"].strip(),
                request.form["email"].strip(),
                request.form["joined_on"] or None,
            ),
        )
        if ok:
            flash("Участник добавлен.", "success")
            return redirect(url_for("members"))
    return render_template("member_form.html", member={})


@app.route("/members/<int:member_id>/edit", methods=("GET", "POST"))
def member_edit(member_id):
    if request.method == "POST":
        ok = run(
            "UPDATE members SET name = %s, email = %s, joined_on = %s WHERE id = %s",
            (
                request.form["name"].strip(),
                request.form["email"].strip(),
                request.form["joined_on"] or None,
                member_id,
            ),
        )
        if ok:
            flash("Изменения сохранены.", "success")
            return redirect(url_for("members"))
    member = query("SELECT * FROM members WHERE id = %s", (member_id,))[0]
    return render_template("member_form.html", member=member)


@app.route("/members/<int:member_id>/delete", methods=("POST",))
def member_delete(member_id):
    if run("DELETE FROM members WHERE id = %s", (member_id,)):
        flash("Участник удалён.", "success")
    return redirect(url_for("members"))

# ---------------------------------------------------------------- Встречи

@app.route("/meetings")
def meetings():
    rows = query(
        """
        SELECT m.*, b.title AS book, v.title AS venue,
               count(a.id) AS attendees
        FROM meetings m
        JOIN books b ON b.id = m.book_id
        LEFT JOIN venues v ON v.id = m.venue_id
        LEFT JOIN attendance a ON a.meeting_id = m.id
        GROUP BY m.id, b.title, v.title
        ORDER BY m.held_on DESC
        """
    )
    return render_template("meetings.html", meetings=rows)


@app.route("/meetings/<int:meeting_id>")
def meeting_detail(meeting_id):
    meeting = query(
        """
        SELECT m.*, b.title AS book, b.id AS book_id, v.title AS venue
        FROM meetings m
        JOIN books b ON b.id = m.book_id
        LEFT JOIN venues v ON v.id = m.venue_id
        WHERE m.id = %s
        """,
        (meeting_id,),
    )[0]
    attendees = query(
        """
        SELECT a.id, m.id AS member_id, m.name
        FROM attendance a
        JOIN members m ON m.id = a.member_id
        WHERE a.meeting_id = %s
        ORDER BY m.name
        """,
        (meeting_id,),
    )
    refreshments = query(
        """
        SELECT f.id, m.name AS member_name, f.dish
        FROM refreshments f
        JOIN members m ON m.id = f.member_id
        WHERE f.meeting_id = %s
        ORDER BY m.name
        """,
        (meeting_id,),
    )
    members = query("SELECT * FROM members ORDER BY name")
    return render_template(
        "meeting_detail.html",
        meeting=meeting,
        attendees=attendees,
        refreshments=refreshments,
        members=members,
    )


@app.route("/meetings/add", methods=("GET", "POST"))
def meeting_add():
    if request.method == "POST":
        ok = run(
            """
            INSERT INTO meetings (book_id, venue_id, held_on, notes)
            VALUES (%s, %s, %s, %s)
            """,
            (
                request.form["book_id"],
                request.form["venue_id"] or None,
                request.form["held_on"],
                request.form["notes"].strip(),
            ),
        )
        if ok:
            flash("Встреча добавлена.", "success")
            return redirect(url_for("meetings"))
    return render_template(
        "meeting_form.html",
        meeting={},
        books=query("SELECT * FROM books ORDER BY title"),
        venues=query("SELECT * FROM venues ORDER BY title"),
    )


@app.route("/meetings/<int:meeting_id>/edit", methods=("GET", "POST"))
def meeting_edit(meeting_id):
    if request.method == "POST":
        ok = run(
            """
            UPDATE meetings
            SET book_id = %s, venue_id = %s, held_on = %s, notes = %s
            WHERE id = %s
            """,
            (
                request.form["book_id"],
                request.form["venue_id"] or None,
                request.form["held_on"],
                request.form["notes"].strip(),
                meeting_id,
            ),
        )
        if ok:
            flash("Изменения сохранены.", "success")
            return redirect(url_for("meeting_detail", meeting_id=meeting_id))
    meeting = query("SELECT * FROM meetings WHERE id = %s", (meeting_id,))[0]
    return render_template(
        "meeting_form.html",
        meeting=meeting,
        books=query("SELECT * FROM books ORDER BY title"),
        venues=query("SELECT * FROM venues ORDER BY title"),
    )


@app.route("/meetings/<int:meeting_id>/delete", methods=("POST",))
def meeting_delete(meeting_id):
    if run("DELETE FROM meetings WHERE id = %s", (meeting_id,)):
        flash("Встреча удалена.", "success")
    return redirect(url_for("meetings"))


@app.route("/meetings/<int:meeting_id>/attend", methods=("POST",))
def attend_add(meeting_id):
    ok = run(
        "INSERT INTO attendance (meeting_id, member_id) VALUES (%s, %s)",
        (meeting_id, request.form["member_id"]),
    )
    if ok:
        flash("Отметка о посещении добавлена.", "success")
    return redirect(url_for("meeting_detail", meeting_id=meeting_id))


@app.route("/attendance/<int:record_id>/delete", methods=("POST",))
def attend_delete(record_id):
    run("DELETE FROM attendance WHERE id = %s", (record_id,))
    return redirect(url_for("meeting_detail", meeting_id=request.form["meeting_id"]))


@app.route("/meetings/<int:meeting_id>/refreshment", methods=("POST",))
def refreshment_add(meeting_id):
    ok = run(
        "INSERT INTO refreshments (meeting_id, member_id, dish) VALUES (%s, %s, %s)",
        (
            meeting_id,
            request.form["member_id"],
            request.form["dish"].strip(),
        ),
    )
    if ok:
        flash("Угощение добавлено.", "success")
    return redirect(url_for("meeting_detail", meeting_id=meeting_id))


@app.route("/refreshments/<int:record_id>/delete", methods=("POST",))
def refreshment_delete(record_id):
    run("DELETE FROM refreshments WHERE id = %s", (record_id,))
    return redirect(url_for("meeting_detail", meeting_id=request.form["meeting_id"]))

# ---------------------------------------------------------------- Места

@app.route("/venues")
def venues():
    rows = query(
        """
        SELECT v.*, count(m.id) AS meetings
        FROM venues v
        LEFT JOIN meetings m ON m.venue_id = v.id
        GROUP BY v.id
        ORDER BY v.title
        """
    )
    return render_template("venues.html", venues=rows)


@app.route("/venues/add", methods=("POST",))
def venue_add():
    ok = run(
        "INSERT INTO venues (title, address) VALUES (%s, %s)",
        (request.form["title"].strip(), request.form["address"].strip()),
    )
    if ok:
        flash("Место добавлено.", "success")
    return redirect(url_for("venues"))


@app.route("/venues/<int:venue_id>/delete", methods=("POST",))
def venue_delete(venue_id):
    if run("DELETE FROM venues WHERE id = %s", (venue_id,)):
        flash("Место удалено.", "success")
    return redirect(url_for("venues"))


if __name__ == "__main__":
    app.run(debug=True)
