import logging
from flask import render_template, redirect, url_for, flash, request, jsonify
from app import app, db
from models import Course, Lecturer, Hall, LecturerAvailability, TimetableEntry, Settings
from forms import CourseForm, LecturerForm, HallForm, LecturerAvailabilityForm, SettingsForm, TimetableGeneratorForm
from genetic_algorithm import generate_timetable
from datetime import datetime, time

logger = logging.getLogger(__name__)

# Helper function to convert string time to time object
def str_to_time(time_str):
    return datetime.strptime(time_str, '%H:%M').time()

# Home page
@app.route('/')
def index():
    courses_count = Course.query.count()
    lecturers_count = Lecturer.query.count()
    halls_count = Hall.query.count()
    timetable_entries_count = TimetableEntry.query.count()
    
    return render_template('index.html', 
                          courses_count=courses_count,
                          lecturers_count=lecturers_count,
                          halls_count=halls_count,
                          timetable_entries_count=timetable_entries_count)

# Courses
@app.route('/courses')
def courses():
    courses = Course.query.all()
    return render_template('courses.html', courses=courses)

@app.route('/courses/add', methods=['GET', 'POST'])
def add_course():
    form = CourseForm()
    if form.validate_on_submit():
        course = Course(
            code=form.code.data,
            title=form.title.data,
            credits=form.credits.data,
            duration_hours=form.duration_hours.data,
            sessions_per_week=form.sessions_per_week.data
        )
        
        # Add lecturers
        for lecturer_id in form.lecturers.data:
            lecturer = Lecturer.query.get(lecturer_id)
            if lecturer:
                course.lecturers.append(lecturer)
        
        db.session.add(course)
        db.session.commit()
        flash('Course added successfully!', 'success')
        return redirect(url_for('courses'))
    
    return render_template('courses.html', form=form, add=True)

@app.route('/courses/edit/<int:id>', methods=['GET', 'POST'])
def edit_course(id):
    course = Course.query.get_or_404(id)
    form = CourseForm(obj=course)
    
    if form.validate_on_submit():
        course.code = form.code.data
        course.title = form.title.data
        course.credits = form.credits.data
        course.duration_hours = form.duration_hours.data
        course.sessions_per_week = form.sessions_per_week.data
        
        # Update lecturers
        course.lecturers = []
        for lecturer_id in form.lecturers.data:
            lecturer = Lecturer.query.get(lecturer_id)
            if lecturer:
                course.lecturers.append(lecturer)
        
        db.session.commit()
        flash('Course updated successfully!', 'success')
        return redirect(url_for('courses'))
    
    # Pre-select current lecturers
    form.lecturers.data = [l.id for l in course.lecturers]
    
    return render_template('courses.html', form=form, course=course, edit=True)

@app.route('/courses/delete/<int:id>', methods=['POST'])
def delete_course(id):
    course = Course.query.get_or_404(id)
    db.session.delete(course)
    db.session.commit()
    flash('Course deleted successfully!', 'success')
    return redirect(url_for('courses'))

# Lecturers
@app.route('/lecturers')
def lecturers():
    lecturers = Lecturer.query.all()
    return render_template('lecturers.html', lecturers=lecturers)

@app.route('/lecturers/add', methods=['GET', 'POST'])
def add_lecturer():
    form = LecturerForm()
    if form.validate_on_submit():
        lecturer = Lecturer(
            name=form.name.data,
            email=form.email.data
        )
        db.session.add(lecturer)
        db.session.commit()
        flash('Lecturer added successfully!', 'success')
        return redirect(url_for('lecturers'))
    
    return render_template('lecturers.html', form=form, add=True)

@app.route('/lecturers/edit/<int:id>', methods=['GET', 'POST'])
def edit_lecturer(id):
    lecturer = Lecturer.query.get_or_404(id)
    form = LecturerForm(obj=lecturer)
    
    if form.validate_on_submit():
        lecturer.name = form.name.data
        lecturer.email = form.email.data
        db.session.commit()
        flash('Lecturer updated successfully!', 'success')
        return redirect(url_for('lecturers'))
    
    return render_template('lecturers.html', form=form, lecturer=lecturer, edit=True)

@app.route('/lecturers/delete/<int:id>', methods=['POST'])
def delete_lecturer(id):
    lecturer = Lecturer.query.get_or_404(id)
    db.session.delete(lecturer)
    db.session.commit()
    flash('Lecturer deleted successfully!', 'success')
    return redirect(url_for('lecturers'))

# Lecturer Availability
@app.route('/lecturer/<int:id>/availability')
def lecturer_availability(id):
    lecturer = Lecturer.query.get_or_404(id)
    availabilities = LecturerAvailability.query.filter_by(lecturer_id=id).all()
    form = LecturerAvailabilityForm()
    form.lecturer_id.data = id
    
    return render_template('lecturers.html', 
                          lecturer=lecturer, 
                          availabilities=availabilities, 
                          availability_form=form, 
                          show_availability=True)

@app.route('/lecturer/availability/add', methods=['POST'])
def add_lecturer_availability():
    form = LecturerAvailabilityForm()
    
    if form.validate_on_submit():
        availability = LecturerAvailability(
            lecturer_id=form.lecturer_id.data,
            day_of_week=form.day_of_week.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data
        )
        db.session.add(availability)
        db.session.commit()
        flash('Availability added successfully!', 'success')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{getattr(form, field).label.text}: {error}", 'danger')
    
    return redirect(url_for('lecturer_availability', id=form.lecturer_id.data))

@app.route('/lecturer/availability/delete/<int:id>', methods=['POST'])
def delete_lecturer_availability(id):
    availability = LecturerAvailability.query.get_or_404(id)
    lecturer_id = availability.lecturer_id
    db.session.delete(availability)
    db.session.commit()
    flash('Availability deleted successfully!', 'success')
    return redirect(url_for('lecturer_availability', id=lecturer_id))

# Halls
@app.route('/halls')
def halls():
    halls = Hall.query.all()
    return render_template('halls.html', halls=halls)

@app.route('/halls/add', methods=['GET', 'POST'])
def add_hall():
    form = HallForm()
    if form.validate_on_submit():
        hall = Hall(
            name=form.name.data,
            capacity=form.capacity.data,
            has_projector=form.has_projector.data,
            has_ac=form.has_ac.data
        )
        db.session.add(hall)
        db.session.commit()
        flash('Hall added successfully!', 'success')
        return redirect(url_for('halls'))
    
    return render_template('halls.html', form=form, add=True)

@app.route('/halls/edit/<int:id>', methods=['GET', 'POST'])
def edit_hall(id):
    hall = Hall.query.get_or_404(id)
    form = HallForm(obj=hall)
    
    if form.validate_on_submit():
        hall.name = form.name.data
        hall.capacity = form.capacity.data
        hall.has_projector = form.has_projector.data
        hall.has_ac = form.has_ac.data
        db.session.commit()
        flash('Hall updated successfully!', 'success')
        return redirect(url_for('halls'))
    
    return render_template('halls.html', form=form, hall=hall, edit=True)

@app.route('/halls/delete/<int:id>', methods=['POST'])
def delete_hall(id):
    hall = Hall.query.get_or_404(id)
    db.session.delete(hall)
    db.session.commit()
    flash('Hall deleted successfully!', 'success')
    return redirect(url_for('halls'))

# Settings
@app.route('/settings', methods=['GET', 'POST'])
def settings():
    settings = Settings.query.first()
    form = SettingsForm(obj=settings)
    
    if request.method == 'GET':
        form.days_of_week.data = settings.days_of_week.split(',')
    
    if form.validate_on_submit():
        settings.start_time = form.start_time.data
        settings.end_time = form.end_time.data
        settings.days_of_week = ','.join(form.days_of_week.data)
        db.session.commit()
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('settings'))
    
    return render_template('settings.html', form=form, settings=settings)

# Timetable Generation and View
@app.route('/timetable')
def timetable():
    entries = TimetableEntry.query.all()
    days = Settings.query.first().get_days_list()
    form = TimetableGeneratorForm()
    
    return render_template('timetable.html', 
                          entries=entries, 
                          days=days,
                          form=form)

@app.route('/timetable/generate', methods=['POST'])
def generate():
    form = TimetableGeneratorForm()
    
    if form.validate_on_submit():
        # Clear existing timetable entries
        TimetableEntry.query.delete()
        db.session.commit()
        
        # Generate new timetable
        try:
            population_size = form.population_size.data
            generations = form.generations.data
            mutation_rate = form.mutation_rate.data / 100.0  # Convert percentage to decimal
            
            success, message = generate_timetable(population_size, generations, mutation_rate)
            
            if success:
                flash('Timetable generated successfully!', 'success')
            else:
                flash(f'Failed to generate timetable: {message}', 'danger')
        except Exception as e:
            logger.error(f"Error generating timetable: {str(e)}")
            flash(f'Error generating timetable: {str(e)}', 'danger')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{getattr(form, field).label.text}: {error}", 'danger')
    
    return redirect(url_for('timetable'))

@app.route('/timetable/clear', methods=['POST'])
def clear_timetable():
    TimetableEntry.query.delete()
    db.session.commit()
    flash('Timetable cleared successfully!', 'success')
    return redirect(url_for('timetable'))

# API endpoint for timetable data
@app.route('/api/timetable')
def timetable_data():
    entries = TimetableEntry.query.all()
    settings = Settings.query.first()
    
    data = []
    for entry in entries:
        data.append({
            'id': entry.id,
            'course_code': entry.course.code,
            'course_title': entry.course.title,
            'hall_name': entry.hall.name,
            'day_of_week': entry.day_of_week,
            'start_time': entry.start_time.strftime('%H:%M'),
            'end_time': entry.end_time.strftime('%H:%M'),
            'session_number': entry.session_number,
            'lecturers': [l.name for l in entry.course.lecturers]
        })
    
    return jsonify({
        'entries': data,
        'days': settings.get_days_list(),
        'start_time': settings.start_time,
        'end_time': settings.end_time
    })
