from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, BooleanField, SelectField, SelectMultipleField, TimeField
from wtforms.validators import DataRequired, Email, Optional, NumberRange, ValidationError
from wtforms.widgets import CheckboxInput, ListWidget
from models import Course, Lecturer, Hall

class MultiCheckboxField(SelectMultipleField):
    widget = ListWidget(prefix_label=False)
    option_widget = CheckboxInput()

class CourseForm(FlaskForm):
    code = StringField('Course Code', validators=[DataRequired()])
    title = StringField('Course Title', validators=[DataRequired()])
    credits = IntegerField('Credits', validators=[DataRequired(), NumberRange(min=1, max=10)])
    duration_hours = IntegerField('Duration (hours)', validators=[DataRequired(), NumberRange(min=1, max=5)])
    sessions_per_week = IntegerField('Sessions Per Week', validators=[DataRequired(), NumberRange(min=1, max=5)])
    lecturers = MultiCheckboxField('Lecturers', coerce=int)
    
    def __init__(self, *args, **kwargs):
        super(CourseForm, self).__init__(*args, **kwargs)
        self.lecturers.choices = [(l.id, l.name) for l in Lecturer.query.all()]

class LecturerForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])

class LecturerAvailabilityForm(FlaskForm):
    lecturer_id = SelectField('Lecturer', coerce=int, validators=[DataRequired()])
    day_of_week = SelectField('Day', validators=[DataRequired()], 
                              choices=[('Monday', 'Monday'), ('Tuesday', 'Tuesday'), 
                                       ('Wednesday', 'Wednesday'), ('Thursday', 'Thursday'), 
                                       ('Friday', 'Friday')])
    start_time = TimeField('Start Time', validators=[DataRequired()])
    end_time = TimeField('End Time', validators=[DataRequired()])
    
    def __init__(self, *args, **kwargs):
        super(LecturerAvailabilityForm, self).__init__(*args, **kwargs)
        self.lecturer_id.choices = [(l.id, l.name) for l in Lecturer.query.all()]
    
    def validate_end_time(self, field):
        if self.start_time.data >= field.data:
            raise ValidationError('End time must be after start time')

class HallForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    capacity = IntegerField('Capacity', validators=[DataRequired(), NumberRange(min=1)])
    has_projector = BooleanField('Has Projector', default=False)
    has_ac = BooleanField('Has Air Conditioning', default=False)

class SettingsForm(FlaskForm):
    start_time = StringField('Start Time (HH:MM)', validators=[DataRequired()])
    end_time = StringField('End Time (HH:MM)', validators=[DataRequired()])
    days_of_week = MultiCheckboxField('Days of Week', choices=[
        ('Monday', 'Monday'), 
        ('Tuesday', 'Tuesday'), 
        ('Wednesday', 'Wednesday'), 
        ('Thursday', 'Thursday'), 
        ('Friday', 'Friday')
    ])
    
    def validate_end_time(self, field):
        if self.start_time.data >= field.data:
            raise ValidationError('End time must be after start time')

class TimetableGeneratorForm(FlaskForm):
    population_size = IntegerField('Population Size', validators=[DataRequired(), NumberRange(min=10, max=1000)], default=100)
    generations = IntegerField('Number of Generations', validators=[DataRequired(), NumberRange(min=10, max=1000)], default=100)
    mutation_rate = IntegerField('Mutation Rate (%)', validators=[DataRequired(), NumberRange(min=1, max=100)], default=10)
