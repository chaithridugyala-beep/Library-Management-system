import sqlite3
from datetime import date
from flask import Flask, render_template, request, redirect
from database import create_tables, get_db_connection

app = Flask(__name__)

create_tables()


@app.route('/')
def dashboard():
    conn = get_db_connection()
    total_books = conn.execute('SELECT SUM(quantity) FROM books').fetchone()[0] or 0
    issued_books = conn.execute("SELECT COUNT(*) FROM issued_books WHERE status='Issued'").fetchone()[0] or 0
    total_students = conn.execute('SELECT COUNT(*) FROM students').fetchone()[0]
    available_books = total_books - issued_books
    recent_books = conn.execute('SELECT * FROM books ORDER BY id DESC LIMIT 5').fetchall()
    conn.close()
    return render_template(
        'dashboard.html',
        total_books=total_books,
        available_books=available_books,
        issued_books=issued_books,
        total_students=total_students,
        recent_books=recent_books
    )


@app.route('/books')
def books():
    conn = get_db_connection()
    all_books = conn.execute('SELECT * FROM books ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('books.html', books=all_books)


@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        category = request.form['category']
        quantity = int(request.form['quantity'])
        conn = get_db_connection()
        conn.execute(
            'INSERT INTO books (title, author, category, quantity) VALUES (?, ?, ?, ?)',
            (title, author, category, quantity)
        )
        conn.commit()
        conn.close()
        return redirect('/books')
    return render_template('add_book.html')


@app.route('/delete_book/<int:id>')
def delete_book(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM books WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect('/books')


@app.route('/students')
def students():
    conn = get_db_connection()
    all_students = conn.execute('SELECT * FROM students ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('students.html', students=all_students)


@app.route('/add_student', methods=['GET', 'POST'])
def add_student():
    error = None
    if request.method == 'POST':
        name = request.form['name']
        roll_number = request.form['roll_number']
        department = request.form['department']
        conn = get_db_connection()
        try:
            conn.execute(
                'INSERT INTO students (name, roll_number, department) VALUES (?, ?, ?)',
                (name, roll_number, department)
            )
            conn.commit()
            conn.close()
            return redirect('/students')
        except sqlite3.IntegrityError:
            conn.close()
            error = 'Roll number already exists.'
    return render_template('add_student.html', error=error)


@app.route('/delete_student/<int:id>')
def delete_student(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM students WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect('/students')


@app.route('/issue_book', methods=['GET', 'POST'])
def issue_book():
    conn = get_db_connection()
    if request.method == 'POST':
        book_id = int(request.form['book_id'])
        student_id = int(request.form['student_id'])
        issue_date = request.form['issue_date']
        due_date = request.form['due_date']
        conn.execute(
            'INSERT INTO issued_books (book_id, student_id, issue_date, due_date, status) VALUES (?, ?, ?, ?, ?)',
            (book_id, student_id, issue_date, due_date, 'Issued')
        )
        conn.execute('UPDATE books SET quantity = quantity - 1 WHERE id = ? AND quantity > 0', (book_id,))
        conn.commit()
        conn.close()
        return redirect('/issued_books')
    available_books = conn.execute('SELECT * FROM books WHERE quantity > 0').fetchall()
    all_students = conn.execute('SELECT * FROM students').fetchall()
    conn.close()
    return render_template('issue_book.html', books=available_books, students=all_students, today=date.today().isoformat())


@app.route('/issued_books')
def issued_books():
    conn = get_db_connection()
    records = conn.execute('''
        SELECT issued_books.id, books.title, students.name, students.roll_number,
               issued_books.issue_date, issued_books.due_date,
               issued_books.return_date, issued_books.status
        FROM issued_books
        JOIN books ON issued_books.book_id = books.id
        JOIN students ON issued_books.student_id = students.id
        ORDER BY issued_books.id DESC
    ''').fetchall()
    conn.close()
    return render_template('issued_books.html', records=records)


@app.route('/return_book/<int:id>')
def return_book(id):
    conn = get_db_connection()
    record = conn.execute('SELECT book_id, status FROM issued_books WHERE id = ?', (id,)).fetchone()
    if record and record['status'] == 'Issued':
        conn.execute(
            'UPDATE issued_books SET status = ?, return_date = ? WHERE id = ?',
            ('Returned', date.today().isoformat(), id)
        )
        conn.execute('UPDATE books SET quantity = quantity + 1 WHERE id = ?', (record['book_id'],))
        conn.commit()
    conn.close()
    return redirect('/issued_books')


if __name__ == '__main__':
    app.run(debug=True, port=5001)
