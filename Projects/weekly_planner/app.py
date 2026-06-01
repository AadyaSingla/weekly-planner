from flask import Flask, render_template, request, redirect, url_for, session
from models import db, Meeting, TodoTask, MealItem
from datetime import date, timedelta, datetime
from sqlalchemy import text, inspect as db_inspect
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)

_db_url = os.environ.get('DATABASE_URL', 'sqlite:///planner.db')
if _db_url.startswith('postgres://'):
    _db_url = _db_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = _db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = os.environ.get('SECRET_KEY', 'dev-only-secret-change-in-prod')
db.init_app(app)

DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


@app.before_request
def _ensure_schema():
    if not hasattr(app, '_schema_ready'):
        with app.app_context():
            db.create_all()
            run_migrations()
        app._schema_ready = True


@app.before_request
def require_login():
    if not os.environ.get('PASSWORD'):
        return  # no password set — local dev, skip
    if request.path.startswith('/static') or request.endpoint in ('login', 'logout'):
        return
    if not session.get('logged_in'):
        return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        if request.form.get('password') == os.environ.get('PASSWORD'):
            session['logged_in'] = True
            session.permanent = True
            return redirect(url_for('index'))
        error = 'Wrong password — try again'
    return render_template('login.html', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


def run_migrations():
    insp = db_inspect(db.engine)
    if 'meeting' in insp.get_table_names():
        cols = [c['name'] for c in insp.get_columns('meeting')]
        if 'category' not in cols:
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE meeting ADD COLUMN category VARCHAR(30) DEFAULT 'general'"))
                conn.commit()
        if 'time_end' not in cols:
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE meeting ADD COLUMN time_end VARCHAR(20) DEFAULT ''"))
                conn.commit()


def get_week_start(ref_date=None):
    if ref_date is None:
        ref_date = date.today()
    return ref_date - timedelta(days=ref_date.weekday())


def get_week_offset(d):
    today = date.today()
    return (get_week_start(d) - get_week_start(today)).days // 7


def get_week_dates(week_start):
    return [week_start + timedelta(days=i) for i in range(7)]


def build_week_data(week_dates):
    days = []
    for d in week_dates:
        meetings = Meeting.query.filter_by(day_date=d).order_by(Meeting.time_str).all()
        todos = TodoTask.query.filter_by(day_date=d).all()
        meal_items = MealItem.query.filter_by(day_date=d).all()
        days.append({
            'date': d,
            'label': DAY_NAMES[d.weekday()],
            'meal_items': meal_items,
            'meetings': meetings,
            'todos': todos,
        })
    return days


@app.route('/')
def index():
    offset = int(request.args.get('offset', 0))
    today = date.today()
    week_start = get_week_start(today) + timedelta(weeks=offset)
    week_dates = get_week_dates(week_start)
    all_days = build_week_data(week_dates)
    # Only show today and future days
    days = [d for d in all_days if d['date'] >= today]
    return render_template('index.html',
                           days=days,
                           week_start=week_start,
                           week_end=week_dates[-1],
                           offset=offset,
                           today=today)


@app.route('/edit/<day_str>', methods=['GET', 'POST'])
def edit_day(day_str):
    day_date = datetime.strptime(day_str, '%Y-%m-%d').date()
    offset = int(request.args.get('offset', 0))

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add_meal_item':
            title = request.form.get('meal_item_title', '').strip()
            if title:
                db.session.add(MealItem(day_date=day_date, title=title))
                db.session.commit()

        elif action == 'toggle_meal_item':
            mid = request.form.get('meal_item_id')
            m = db.session.get(MealItem, mid)
            if m:
                m.done = not m.done
                db.session.commit()

        elif action == 'delete_meal_item':
            mid = request.form.get('meal_item_id')
            m = db.session.get(MealItem, mid)
            if m:
                db.session.delete(m)
                db.session.commit()

        elif action == 'add_meeting':
            title = request.form.get('meeting_title', '').strip()
            time_s = request.form.get('meeting_time', '').strip()
            time_e = request.form.get('meeting_time_end', '').strip()
            notes = request.form.get('meeting_notes', '').strip()
            category = request.form.get('meeting_category', 'general').strip()
            if title:
                db.session.add(Meeting(day_date=day_date, title=title, time_str=time_s,
                                       time_end=time_e, notes=notes, category=category))
                db.session.commit()

        elif action == 'delete_meeting':
            mid = request.form.get('meeting_id')
            m = db.session.get(Meeting, mid)
            if m:
                db.session.delete(m)
                db.session.commit()

        elif action == 'add_todo':
            title = request.form.get('todo_title', '').strip()
            if title:
                db.session.add(TodoTask(day_date=day_date, title=title))
                db.session.commit()

        elif action == 'toggle_todo':
            tid = request.form.get('todo_id')
            t = db.session.get(TodoTask, tid)
            if t:
                t.done = not t.done
                db.session.commit()

        elif action == 'delete_todo':
            tid = request.form.get('todo_id')
            t = db.session.get(TodoTask, tid)
            if t:
                db.session.delete(t)
                db.session.commit()

        return redirect(url_for('edit_day', day_str=day_str, offset=offset))


    meetings = Meeting.query.filter_by(day_date=day_date).order_by(Meeting.time_str).all()
    todos = TodoTask.query.filter_by(day_date=day_date).order_by(TodoTask.done.asc(), TodoTask.id.asc()).all()
    meal_items = MealItem.query.filter_by(day_date=day_date).order_by(MealItem.done.asc(), MealItem.id.asc()).all()

    today = date.today()
    prev_day = day_date - timedelta(days=1)
    next_day = day_date + timedelta(days=1)

    return render_template('edit_day.html',
                           day_date=day_date,
                           day_label=DAY_NAMES[day_date.weekday()],
                           meal_items=meal_items,
                           meetings=meetings,
                           todos=todos,
                           offset=offset,
                           today=today,
                           prev_day=prev_day,
                           next_day=next_day,
                           prev_offset=get_week_offset(prev_day),
                           next_offset=get_week_offset(next_day))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        run_migrations()
    app.run(host='0.0.0.0', port=5000, debug=True)