from flask_sqlalchemy import SQLAlchemy
from datetime import date

db = SQLAlchemy()

class Meal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day_date = db.Column(db.Date, nullable=False)
    meal_type = db.Column(db.String(20), default='daily')
    description = db.Column(db.Text, default='')

class Meeting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day_date = db.Column(db.Date, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    time_str = db.Column(db.String(20), default='')
    time_end = db.Column(db.String(20), default='')
    notes = db.Column(db.Text, default='')
    category = db.Column(db.String(30), default='general')

class TodoTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day_date = db.Column(db.Date, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    done = db.Column(db.Boolean, default=False)

class MealItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day_date = db.Column(db.Date, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    done = db.Column(db.Boolean, default=False)
