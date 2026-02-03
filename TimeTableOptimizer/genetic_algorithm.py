import random
import logging
import numpy as np
from datetime import datetime, timedelta
from app import db
from models import Course, Lecturer, Hall, LecturerAvailability, TimetableEntry, Settings
from deap import base, creator, tools, algorithms

# Configure logging
logger = logging.getLogger(__name__)

class TimetableScheduler:
    def __init__(self, population_size=100, generations=100, mutation_rate=0.1):
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        
        # Load data from database
        self.settings = Settings.query.first()
        self.courses = Course.query.all()
        self.halls = Hall.query.all()
        self.lecturers = Lecturer.query.all()
        
        # Parse settings
        self.days = self.settings.get_days_list()
        self.start_time = datetime.strptime(self.settings.start_time, '%H:%M').time()
        self.end_time = datetime.strptime(self.settings.end_time, '%H:%M').time()
        
        # Generate time slots (1-hour intervals)
        self.time_slots = self._generate_time_slots()
        
        # Initialize constraints
        self.lecturer_availabilities = self._get_lecturer_availabilities()
        
        # Initialize genetic algorithm components
        self._setup_genetic_algorithm()
    
    def _generate_time_slots(self):
        """Generate time slots from start_time to end_time with 1-hour intervals"""
        slots = []
        start_dt = datetime.combine(datetime.today(), self.start_time)
        end_dt = datetime.combine(datetime.today(), self.end_time)
        
        current = start_dt
        while current < end_dt:
            next_slot = current + timedelta(hours=1)
            if next_slot <= end_dt:
                slots.append((current.time(), next_slot.time()))
            current = next_slot
        
        return slots
    
    def _get_lecturer_availabilities(self):
        """Get lecturer availabilities from database"""
        availabilities = {}
        for lecturer in self.lecturers:
            lecturer_avail = {}
            for day in self.days:
                lecturer_avail[day] = []
                for avail in lecturer.availabilities:
                    if avail.day_of_week == day:
                        lecturer_avail[day].append((avail.start_time, avail.end_time))
            availabilities[lecturer.id] = lecturer_avail
        return availabilities
    
    def _is_lecturer_available(self, lecturer_id, day, start_time, end_time):
        """Check if lecturer is available during a specific time slot"""
        # If no availabilities are set, assume lecturer is available
        if lecturer_id not in self.lecturer_availabilities or not self.lecturer_availabilities[lecturer_id].get(day, []):
            return True
        
        # Check if time slot is within any of the lecturer's availability windows
        for avail_start, avail_end in self.lecturer_availabilities[lecturer_id].get(day, []):
            if avail_start <= start_time and end_time <= avail_end:
                return True
        
        return False
    
    def _setup_genetic_algorithm(self):
        """Set up the genetic algorithm components"""
        # Create fitness and individual classes
        creator.create("FitnessMax", base.Fitness, weights=(1.0,))
        creator.create("Individual", list, fitness=creator.FitnessMax)
        
        self.toolbox = base.Toolbox()
        
        # Define chromosome structure and initialization
        self.toolbox.register("indices", self._random_schedule)
        self.toolbox.register("individual", tools.initIterate, creator.Individual, self.toolbox.indices)
        self.toolbox.register("population", tools.initRepeat, list, self.toolbox.individual)
        
        # Define genetic operations
        self.toolbox.register("evaluate", self._evaluate_schedule)
        self.toolbox.register("mate", tools.cxTwoPoint)
        self.toolbox.register("mutate", self._mutate_schedule, indpb=self.mutation_rate)
        self.toolbox.register("select", tools.selTournament, tournsize=3)
    
    def _random_schedule(self):
        """Generate a random schedule (individual)"""
        schedule = []
        
        for course in self.courses:
            for session in range(course.sessions_per_week):
                # Randomly choose day, time slot, and hall
                day = random.choice(self.days)
                time_slot_idx = random.randint(0, len(self.time_slots) - 1)
                hall_idx = random.randint(0, len(self.halls) - 1)
                
                # Ensure we have enough consecutive time slots for course duration
                while (time_slot_idx + course.duration_hours > len(self.time_slots) and 
                      time_slot_idx > 0):
                    time_slot_idx -= 1
                
                # Append course assignment to schedule
                schedule.append((course.id, session + 1, day, time_slot_idx, hall_idx))
        
        return schedule
    
    def _evaluate_schedule(self, individual):
        """Evaluate the fitness of a schedule"""
        conflicts = 0
        hall_usage = {}  # track hall usage: {(day, time_slot, hall_idx): course_id}
        lecturer_assignments = {}  # track lecturer assignments: {(day, time_slot, lecturer_id): course_id}
        
        for i, assignment in enumerate(individual):
            course_id, session_num, day, time_slot_idx, hall_idx = assignment
            course = next((c for c in self.courses if c.id == course_id), None)
            
            if not course:
                conflicts += 100  # Invalid course ID
                continue
            
            # Check for overlapping sessions for the same course
            for j, other in enumerate(individual):
                if i != j and course_id == other[0] and session_num == other[1]:
                    conflicts += 100  # Same session scheduled multiple times
            
            # Check for hall conflicts (same hall, same time)
            for duration_hour in range(course.duration_hours):
                current_slot_idx = time_slot_idx + duration_hour
                
                if current_slot_idx >= len(self.time_slots):
                    conflicts += 50  # Course extends beyond available time slots
                    continue
                
                hall_key = (day, current_slot_idx, hall_idx)
                if hall_key in hall_usage:
                    conflicts += 10  # Hall already in use
                else:
                    hall_usage[hall_key] = course_id
                
                # Check lecturer availability and conflicts
                for lecturer in course.lecturers:
                    # Check if lecturer is available at this time
                    if not self._is_lecturer_available(
                        lecturer.id, 
                        day, 
                        self.time_slots[current_slot_idx][0], 
                        self.time_slots[current_slot_idx][1]
                    ):
                        conflicts += 5  # Lecturer not available
                    
                    # Check for lecturer double-booking
                    lecturer_key = (day, current_slot_idx, lecturer.id)
                    if lecturer_key in lecturer_assignments:
                        conflicts += 10  # Lecturer already assigned at this time
                    else:
                        lecturer_assignments[lecturer_key] = course_id
        
        # Convert conflicts to fitness (higher is better, so we use 1 / (1 + conflicts))
        fitness = 1.0 / (1.0 + conflicts)
        return (fitness,)
    
    def _mutate_schedule(self, individual, indpb):
        """Custom mutation operator"""
        for i in range(len(individual)):
            if random.random() < indpb:
                course_id, session_num, _, _, _ = individual[i]
                
                # Keep the course and session, but change day, time slot, or hall
                mutation_type = random.randint(0, 2)
                
                if mutation_type == 0:  # Change day
                    day = random.choice(self.days)
                    individual[i] = (course_id, session_num, day, individual[i][3], individual[i][4])
                elif mutation_type == 1:  # Change time slot
                    time_slot_idx = random.randint(0, len(self.time_slots) - 1)
                    individual[i] = (course_id, session_num, individual[i][2], time_slot_idx, individual[i][4])
                else:  # Change hall
                    hall_idx = random.randint(0, len(self.halls) - 1)
                    individual[i] = (course_id, session_num, individual[i][2], individual[i][3], hall_idx)
        
        return individual,
    
    def generate_schedule(self):
        """Run the genetic algorithm to generate the optimal timetable"""
        # Create initial population
        pop = self.toolbox.population(n=self.population_size)
        
        # Statistics trackers
        stats = tools.Statistics(lambda ind: ind.fitness.values)
        stats.register("avg", np.mean)
        stats.register("min", min)
        stats.register("max", max)
        
        # Run the genetic algorithm
        final_pop, logbook = algorithms.eaSimple(
            pop, 
            self.toolbox, 
            cxpb=0.7,  # Crossover probability
            mutpb=self.mutation_rate,  # Mutation probability
            ngen=self.generations,  # Number of generations
            stats=stats,
            verbose=True
        )
        
        # Get the best individual
        best_ind = tools.selBest(final_pop, 1)[0]
        fitness = best_ind.fitness.values[0]
        
        # Perform a sanity check on the best schedule
        if fitness < 0.1:
            return False, "Could not find a valid schedule. Try adding more halls or adjusting course/lecturer constraints."
        
        # Convert the best individual to a timetable and save to database
        self._save_timetable(best_ind)
        
        return True, "Timetable generated successfully"
    
    def _save_timetable(self, individual):
        """Save the generated timetable to the database"""
        for assignment in individual:
            course_id, session_num, day, time_slot_idx, hall_idx = assignment
            
            # Get the relevant objects
            course = next((c for c in self.courses if c.id == course_id), None)
            hall = self.halls[hall_idx] if hall_idx < len(self.halls) else None
            
            if not course or not hall:
                continue
            
            # Calculate start and end times based on time slot and duration
            start_slot = self.time_slots[time_slot_idx]
            end_slot_idx = min(time_slot_idx + course.duration_hours - 1, len(self.time_slots) - 1)
            end_slot = self.time_slots[end_slot_idx]
            
            # Create a new timetable entry
            entry = TimetableEntry(
                course_id=course.id,
                hall_id=hall.id,
                day_of_week=day,
                start_time=start_slot[0],
                end_time=end_slot[1],
                session_number=session_num
            )
            
            db.session.add(entry)
        
        db.session.commit()

def generate_timetable(population_size=100, generations=100, mutation_rate=0.1):
    """Generate a timetable using genetic algorithm"""
    try:
        # Check if we have the minimum required data
        if Course.query.count() == 0:
            return False, "No courses found. Please add courses before generating a timetable."
        
        if Hall.query.count() == 0:
            return False, "No halls found. Please add lecture halls before generating a timetable."
        
        if Lecturer.query.count() == 0:
            return False, "No lecturers found. Please add lecturers before generating a timetable."
        
        # Create scheduler and generate schedule
        scheduler = TimetableScheduler(
            population_size=population_size,
            generations=generations,
            mutation_rate=mutation_rate
        )
        
        return scheduler.generate_schedule()
    
    except Exception as e:
        logger.error(f"Error generating timetable: {str(e)}")
        return False, f"Error: {str(e)}"
