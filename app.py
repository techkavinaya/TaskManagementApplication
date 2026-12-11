
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

from config import Config
from models import db, User, Task

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route("/")
def home():
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if User.query.filter_by(email=email).first():
            flash("Email already registered!")
            return redirect(url_for("register"))

        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration successful! Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("dashboard"))

        flash("Invalid email or password!")

    return render_template("login.html")



@app.route("/dashboard")
@login_required
def dashboard():

    tasks = Task.query.filter_by(
        user_id=current_user.id
    ).order_by(Task.created_at.desc()).all()

    total_tasks = len(tasks)

    pending_tasks = sum(
        1 for task in tasks if task.status == "Pending"
    )

    progress_tasks = sum(
        1 for task in tasks if task.status == "In Progress"
    )

    completed_tasks = sum(
        1 for task in tasks if task.status == "Completed"
    )

    return render_template(
        "dashboard.html",
        tasks=tasks,
        total_tasks=total_tasks,
        pending_tasks=pending_tasks,
        progress_tasks=progress_tasks,
        completed_tasks=completed_tasks
    )


@app.route("/add_task", methods=["GET", "POST"])
@login_required
def add_task():
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form.get("description", "").strip()
        due_date_text = request.form.get("due_date", "")
        status = request.form.get("status", "Pending")

        if not title:
            flash("Task title is required!")
            return redirect(url_for("add_task"))

        if status not in ["Pending", "In Progress", "Completed"]:
            abort(400)

        try:
            due_date = datetime.strptime(
                due_date_text, "%Y-%m-%d"
            ).date() if due_date_text else None
        except ValueError:
            abort(400)

        task = Task(
            title=title,
            description=description,
            due_date=due_date,
            status=status,
            user_id=current_user.id
        )

        db.session.add(task)
        db.session.commit()

        flash("Task added successfully!")
        return redirect(url_for("dashboard"))

    return render_template("add_task.html")


@app.route("/edit_task/<int:task_id>", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    task = db.session.get(Task, task_id)

    if task is None or task.user_id != current_user.id:
        abort(404)

    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form.get("description", "").strip()
        due_date_text = request.form.get("due_date", "")
        status = request.form.get("status", "Pending")

        if not title:
            flash("Task title is required!")
            return redirect(url_for("edit_task", task_id=task.id))

        if status not in ["Pending", "In Progress", "Completed"]:
            abort(400)

        try:
            due_date = datetime.strptime(
                due_date_text, "%Y-%m-%d"
            ).date() if due_date_text else None
        except ValueError:
            abort(400)

        task.title = title
        task.description = description
        task.due_date = due_date
        task.status = status

        db.session.commit()

        flash("Task updated successfully!")
        return redirect(url_for("dashboard"))

    return render_template("edit_task.html", task=task)


@app.route("/delete_task/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    task = db.session.get(Task, task_id)

    if task is None or task.user_id != current_user.id:
        abort(404)

    db.session.delete(task)
    db.session.commit()

    flash("Task deleted successfully!")
    return redirect(url_for("dashboard"))


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
