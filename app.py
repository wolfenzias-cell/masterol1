"""
Master OL - Magistr ve Dövlet Qulluğu Hazırlığı Kursu
Professional Təhsil Platforması
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_from_directory, abort
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from datetime import datetime, timedelta
import os
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'master-ol-secret-key-2024-secure')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///master_ol.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB

# Upload folders
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_FILE_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'mp4'}

db = SQLAlchemy(app)

# ============================================
# DATABASE MODELS
# ============================================

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    avatar = db.Column(db.String(200), default='default-avatar.png')
    role = db.Column(db.String(20), nullable=False, default='student')  # admin, teacher, student
    is_active = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Student fields
    father_name = db.Column(db.String(100))
    university = db.Column(db.String(200))
    major = db.Column(db.String(200))
    course = db.Column(db.Integer)
    foreign_language = db.Column(db.String(50))
    
    # Teacher fields
    subject = db.Column(db.String(100))
    bio = db.Column(db.Text)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'full_name': self.full_name,
            'phone': self.phone,
            'avatar': self.avatar,
            'role': self.role,
            'is_active': self.is_active,
            'subject': self.subject,
            'bio': self.bio
        }

class Schedule(db.Model):
    __tablename__ = 'schedules'
    
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    day_type = db.Column(db.String(20), nullable=False)  # tek, cut
    lesson_type = db.Column(db.String(20), nullable=False)  # online, eyani
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    max_students = db.Column(db.Integer, default=45)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    teacher = db.relationship('User', backref='teacher_schedules')
    
    @property
    def day_label(self):
        return '1, 3, 5' if self.day_type == 'tek' else '2, 4, 6'

class StudentSchedule(db.Model):
    __tablename__ = 'student_schedules'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedules.id'), nullable=False)
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    student = db.relationship('User', backref='enrolled_schedules')
    schedule = db.relationship('Schedule', backref='enrolled_students')

class Attendance(db.Model):
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedules.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # present, absent, excused
    notes = db.Column(db.Text)
    marked_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    student = db.relationship('User', foreign_keys=[student_id], backref='attendance_records')
    schedule = db.relationship('Schedule', backref='attendance_records')
    marker = db.relationship('User', foreign_keys=[marked_by])

class Lesson(db.Model):
    __tablename__ = 'lessons'
    
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    video_url = db.Column(db.String(500))
    pdf_file = db.Column(db.String(200))
    subject = db.Column(db.String(100), nullable=False)
    is_public = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    teacher = db.relationship('User', backref='lessons')

class Exam(db.Model):
    __tablename__ = 'exams'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    exam_date = db.Column(db.DateTime, nullable=False)
    duration = db.Column(db.Integer, default=120)  # minutes
    max_students = db.Column(db.Integer, default=100)
    price_internal = db.Column(db.Float, default=3.0)
    price_external = db.Column(db.Float, default=7.0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def registered_count(self):
        return ExamRegistration.query.filter_by(exam_id=self.id).count()
    
    @property
    def is_full(self):
        return self.registered_count >= self.max_students

class ExamRegistration(db.Model):
    __tablename__ = 'exam_registrations'
    
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    is_paid = db.Column(db.Boolean, default=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    exam = db.relationship('Exam', backref='registrations')
    student = db.relationship('User', backref='exam_registrations')
    
    __table_args__ = (db.UniqueConstraint('exam_id', 'student_id'),)

class News(db.Model):
    __tablename__ = 'news'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(200))
    is_campaign = db.Column(db.Boolean, default=False)
    discount_percent = db.Column(db.Integer)
    original_price = db.Column(db.Float)
    discounted_price = db.Column(db.Float)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Setting(db.Model):
    __tablename__ = 'settings'
    
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    
    @staticmethod
    def get(key, default=None):
        setting = Setting.query.filter_by(key=key).first()
        return setting.value if setting else default
    
    @staticmethod
    def set(key, value):
        setting = Setting.query.filter_by(key=key).first()
        if setting:
            setting.value = value
        else:
            setting = Setting(key=key, value=value)
            db.session.add(setting)
        db.session.commit()

class Message(db.Model):
    __tablename__ = 'messages'
    
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages')
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_messages')

# ============================================
# HELPER FUNCTIONS
# ============================================

def hash_password(password):
    import hashlib
    return hashlib.sha256(password.encode()).hexdigest()

def check_password(stored, provided):
    return stored == hash_password(provided)

def allowed_file(filename, allowed_set):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_set

def save_file(file, prefix=''):
    if file and file.filename:
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{prefix}{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.urandom(4).hex()}.{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Zəhmət olmasa daxil olun', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Bu səhifəyə giriş icazəniz yoxdur', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'teacher':
            flash('Bu səhifəyə giriş icazəniz yoxdur', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'student':
            flash('Bu səhifəyə giriş icazəniz yoxdur', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================
# CONTEXT PROCESSORS
# ============================================

@app.context_processor
def inject_globals():
    return {
        'now': datetime.now(),
        'exam_results_link': Setting.get('exam_results_link', '#'),
        'site_name': 'Master OL',
        'site_description': 'Magistr və Dövlət Qulluğu Hazırlığı'
    }

# ============================================
# PUBLIC ROUTES
# ============================================

@app.route('/')
def index():
    news = News.query.filter_by(is_active=True).order_by(News.created_at.desc()).limit(6).all()
    stats = {
        'students': User.query.filter_by(role='student', is_active=True).count(),
        'teachers': User.query.filter_by(role='teacher').count(),
        'exams': Exam.query.filter(Exam.exam_date > datetime.now()).count()
    }
    return render_template('index.html', news=news, stats=stats)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password(user.password, password):
            if user.role == 'student' and not user.is_active:
                flash('Hesabınız hələ təsdiqlənməyib. Admin təsdiqini gözləyin.', 'warning')
                return redirect(url_for('login'))
            
            session['user_id'] = user.id
            session['role'] = user.role
            session['full_name'] = user.full_name
            session['avatar'] = user.avatar
            session.permanent = remember
            
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            flash(f'Xoş gəldiniz, {user.full_name}!', 'success')
            
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'teacher':
                return redirect(url_for('teacher_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('E-poçt və ya şifrə yanlışdır', 'error')
    
    return render_template('auth/login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        full_name = request.form.get('full_name', '').strip()
        father_name = request.form.get('father_name', '').strip()
        phone = request.form.get('phone', '').strip()
        university = request.form.get('university', '').strip()
        major = request.form.get('major', '').strip()
        course = request.form.get('course', type=int)
        foreign_language = request.form.get('foreign_language', '')
        
        # Validation
        errors = []
        if not email or '@' not in email:
            errors.append('Düzgün e-poçt ünvanı daxil edin')
        if len(password) < 6:
            errors.append('Şifrə minimum 6 simvol olmalıdır')
        if password != confirm_password:
            errors.append('Şifrələr uyğun gəlmir')
        if not full_name:
            errors.append('Ad soyad daxil edin')
        if not phone:
            errors.append('Telefon nömrəsi daxil edin')
        
        if User.query.filter_by(email=email).first():
            errors.append('Bu e-poçt artıq qeydiyyatdan keçib')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return redirect(url_for('register'))
        
        user = User(
            email=email,
            password=hash_password(password),
            full_name=full_name,
            father_name=father_name,
            phone=phone,
            university=university,
            major=major,
            course=course,
            foreign_language=foreign_language,
            role='student',
            is_active=False
        )
        
        db.session.add(user)
        db.session.commit()
        
        flash('Qeydiyyat uğurla tamamlandı! Admin təsdiqini gözləyin.', 'success')
        return redirect(url_for('login'))
    
    return render_template('auth/register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Çıxış etdiniz', 'info')
    return redirect(url_for('index'))

# ============================================
# ADMIN ROUTES
# ============================================

@app.route('/admin')
@admin_required
def admin_dashboard():
    stats = {
        'total_students': User.query.filter_by(role='student').count(),
        'active_students': User.query.filter_by(role='student', is_active=True).count(),
        'pending_students': User.query.filter_by(role='student', is_active=False).count(),
        'total_teachers': User.query.filter_by(role='teacher').count(),
        'total_schedules': Schedule.query.count(),
        'total_exams': Exam.query.count(),
        'total_news': News.query.count()
    }
    
    recent_students = User.query.filter_by(role='student').order_by(User.created_at.desc()).limit(5).all()
    recent_news = News.query.order_by(News.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html', stats=stats, 
                         recent_students=recent_students, recent_news=recent_news)

@app.route('/admin/students')
@admin_required
def admin_students():
    status = request.args.get('status', 'all')
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    query = User.query.filter_by(role='student')
    
    if status == 'pending':
        query = query.filter_by(is_active=False)
    elif status == 'active':
        query = query.filter_by(is_active=True)
    
    students = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('admin/students.html', students=students, status=status)

@app.route('/admin/students/<int:id>/approve', methods=['POST'])
@admin_required
def approve_student(id):
    student = User.query.get_or_404(id)
    student.is_active = True
    db.session.commit()
    flash(f'{student.full_name} təsdiqləndi', 'success')
    return redirect(url_for('admin_students', status='pending'))

@app.route('/admin/students/<int:id>/reject', methods=['POST'])
@admin_required
def reject_student(id):
    student = User.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash('Tələbə silindi', 'success')
    return redirect(url_for('admin_students', status='pending'))

@app.route('/admin/teachers', methods=['GET', 'POST'])
@admin_required
def admin_teachers():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        subject = request.form.get('subject', '')
        bio = request.form.get('bio', '')
        
        if User.query.filter_by(email=email).first():
            flash('Bu e-poçt artıq istifadə olunur', 'error')
            return redirect(url_for('admin_teachers'))
        
        teacher = User(
            email=email,
            password=hash_password(password),
            full_name=full_name,
            phone=phone,
            subject=subject,
            bio=bio,
            role='teacher',
            is_active=True
        )
        
        db.session.add(teacher)
        db.session.commit()
        
        flash('Müəllim uğurla əlavə edildi', 'success')
        return redirect(url_for('admin_teachers'))
    
    teachers = User.query.filter_by(role='teacher').order_by(User.created_at.desc()).all()
    return render_template('admin/teachers.html', teachers=teachers)

@app.route('/admin/teachers/<int:id>/edit', methods=['POST'])
@admin_required
def edit_teacher(id):
    teacher = User.query.get_or_404(id)
    
    teacher.full_name = request.form.get('full_name', '').strip()
    teacher.phone = request.form.get('phone', '').strip()
    teacher.subject = request.form.get('subject', '')
    teacher.bio = request.form.get('bio', '')
    
    new_password = request.form.get('password', '')
    if new_password:
        teacher.password = hash_password(new_password)
    
    avatar = request.files.get('avatar')
    if avatar and allowed_file(avatar.filename, ALLOWED_IMAGE_EXTENSIONS):
        teacher.avatar = save_file(avatar, 'avatar_')
    
    db.session.commit()
    flash('Müəllim məlumatları yeniləndi', 'success')
    return redirect(url_for('admin_teachers'))

@app.route('/admin/teachers/<int:id>/delete', methods=['POST'])
@admin_required
def delete_teacher(id):
    teacher = User.query.get_or_404(id)
    db.session.delete(teacher)
    db.session.commit()
    flash('Müəllim silindi', 'success')
    return redirect(url_for('admin_teachers'))

@app.route('/admin/schedules', methods=['GET', 'POST'])
@admin_required
def admin_schedules():
    if request.method == 'POST':
        teacher_id = request.form.get('teacher_id', type=int)
        subject = request.form.get('subject', '')
        day_type = request.form.get('day_type', '')
        lesson_type = request.form.get('lesson_type', '')
        start_time = request.form.get('start_time', '')
        max_students = request.form.get('max_students', 45, type=int)
        
        # Calculate end time (1:30)
        try:
            hour, minute = map(int, start_time.split(':'))
            end_hour = hour + 1
            end_minute = minute + 30
            if end_minute >= 60:
                end_hour += 1
                end_minute -= 60
            end_time = f"{end_hour:02d}:{end_minute:02d}"
        except:
            end_time = start_time
        
        schedule = Schedule(
            teacher_id=teacher_id,
            subject=subject,
            day_type=day_type,
            lesson_type=lesson_type,
            start_time=start_time,
            end_time=end_time,
            max_students=max_students
        )
        
        db.session.add(schedule)
        db.session.commit()
        
        flash('Dərs cədvəli əlavə edildi', 'success')
        return redirect(url_for('admin_schedules'))
    
    schedules = Schedule.query.order_by(Schedule.created_at.desc()).all()
    teachers = User.query.filter_by(role='teacher').all()
    return render_template('admin/schedules.html', schedules=schedules, teachers=teachers)

@app.route('/admin/schedules/<int:id>/delete', methods=['POST'])
@admin_required
def delete_schedule(id):
    schedule = Schedule.query.get_or_404(id)
    db.session.delete(schedule)
    db.session.commit()
    flash('Dərs cədvəli silindi', 'success')
    return redirect(url_for('admin_schedules'))

@app.route('/admin/schedules/<int:id>/students', methods=['GET', 'POST'])
@admin_required
def schedule_students(id):
    schedule = Schedule.query.get_or_404(id)
    
    if request.method == 'POST':
        student_ids = request.form.getlist('student_ids', type=int)
        
        # Remove existing
        StudentSchedule.query.filter_by(schedule_id=id).delete()
        
        # Add new
        for student_id in student_ids:
            if len(schedule.enrolled_students) < schedule.max_students:
                ss = StudentSchedule(student_id=student_id, schedule_id=id)
                db.session.add(ss)
        
        db.session.commit()
        flash('Tələbələr yeniləndi', 'success')
        return redirect(url_for('admin_schedules'))
    
    enrolled_ids = [ss.student_id for ss in schedule.enrolled_students]
    available_students = User.query.filter_by(role='student', is_active=True).all()
    
    return render_template('admin/schedule_students.html', 
                         schedule=schedule, 
                         available_students=available_students,
                         enrolled_ids=enrolled_ids)

@app.route('/admin/attendance/<int:schedule_id>', methods=['GET', 'POST'])
@admin_required
def admin_attendance(schedule_id):
    schedule = Schedule.query.get_or_404(schedule_id)
    
    if request.method == 'POST':
        date_str = request.form.get('date')
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        for ss in schedule.enrolled_students:
            status = request.form.get(f'status_{ss.student_id}', 'present')
            notes = request.form.get(f'notes_{ss.student_id}', '')
            
            existing = Attendance.query.filter_by(
                student_id=ss.student_id,
                schedule_id=schedule_id,
                date=date
            ).first()
            
            if existing:
                existing.status = status
                existing.notes = notes
            else:
                att = Attendance(
                    student_id=ss.student_id,
                    schedule_id=schedule_id,
                    date=date,
                    status=status,
                    notes=notes,
                    marked_by=session['user_id']
                )
                db.session.add(att)
        
        db.session.commit()
        flash('Davamiyyət qeyd edildi', 'success')
        return redirect(url_for('admin_attendance', schedule_id=schedule_id, date=date_str))
    
    selected_date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    date = datetime.strptime(selected_date, '%Y-%m-%d').date()
    
    attendances = {}
    for ss in schedule.enrolled_students:
        att = Attendance.query.filter_by(
            student_id=ss.student_id,
            schedule_id=schedule_id,
            date=date
        ).first()
        if att:
            attendances[ss.student_id] = att
    
    return render_template('admin/attendance.html',
                         schedule=schedule,
                         selected_date=selected_date,
                         attendances=attendances)

@app.route('/admin/exams', methods=['GET', 'POST'])
@admin_required
def admin_exams():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subject = request.form.get('subject', '')
        exam_date = request.form.get('exam_date', '')
        exam_time = request.form.get('exam_time', '')
        duration = request.form.get('duration', 120, type=int)
        max_students = request.form.get('max_students', 100, type=int)
        price_internal = request.form.get('price_internal', 3.0, type=float)
        price_external = request.form.get('price_external', 7.0, type=float)
        
        exam_datetime = datetime.strptime(f'{exam_date} {exam_time}', '%Y-%m-%d %H:%M')
        
        exam = Exam(
            title=title,
            subject=subject,
            exam_date=exam_datetime,
            duration=duration,
            max_students=max_students,
            price_internal=price_internal,
            price_external=price_external
        )
        
        db.session.add(exam)
        db.session.commit()
        
        flash('Sınaq imtahanı yaradıldı', 'success')
        return redirect(url_for('admin_exams'))
    
    exams = Exam.query.order_by(Exam.exam_date.desc()).all()
    return render_template('admin/exams.html', exams=exams)

@app.route('/admin/exams/<int:id>/delete', methods=['POST'])
@admin_required
def delete_exam(id):
    exam = Exam.query.get_or_404(id)
    db.session.delete(exam)
    db.session.commit()
    flash('İmtahan silindi', 'success')
    return redirect(url_for('admin_exams'))

@app.route('/admin/news', methods=['GET', 'POST'])
@admin_required
def admin_news():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        is_campaign = request.form.get('is_campaign') == 'on'
        discount_percent = request.form.get('discount_percent', type=int)
        original_price = request.form.get('original_price', type=float)
        discounted_price = request.form.get('discounted_price', type=float)
        
        image = request.files.get('image')
        image_filename = None
        if image and allowed_file(image.filename, ALLOWED_IMAGE_EXTENSIONS):
            image_filename = save_file(image, 'news_')
        
        news = News(
            title=title,
            content=content,
            image=image_filename,
            is_campaign=is_campaign,
            discount_percent=discount_percent,
            original_price=original_price,
            discounted_price=discounted_price
        )
        
        db.session.add(news)
        db.session.commit()
        
        flash('Xəbər əlavə edildi', 'success')
        return redirect(url_for('admin_news'))
    
    news = News.query.order_by(News.created_at.desc()).all()
    return render_template('admin/news.html', news=news)

@app.route('/admin/news/<int:id>/delete', methods=['POST'])
@admin_required
def delete_news(id):
    news = News.query.get_or_404(id)
    db.session.delete(news)
    db.session.commit()
    flash('Xəbər silindi', 'success')
    return redirect(url_for('admin_news'))

@app.route('/admin/settings', methods=['GET', 'POST'])
@admin_required
def admin_settings():
    if request.method == 'POST':
        exam_results_link = request.form.get('exam_results_link', '').strip()
        lesson_duration = request.form.get('lesson_duration', 90, type=int)
        
        Setting.set('exam_results_link', exam_results_link)
        Setting.set('lesson_duration', str(lesson_duration))
        
        flash('Tənzimləmələr yeniləndi', 'success')
        return redirect(url_for('admin_settings'))
    
    return render_template('admin/settings.html',
                         exam_results_link=Setting.get('exam_results_link', ''),
                         lesson_duration=int(Setting.get('lesson_duration', '90')))

@app.route('/admin/profile', methods=['GET', 'POST'])
@admin_required
def admin_profile():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.full_name = request.form.get('full_name', '').strip()
        user.email = request.form.get('email', '').strip().lower()
        user.phone = request.form.get('phone', '').strip()
        
        new_password = request.form.get('password', '')
        if new_password:
            user.password = hash_password(new_password)
        
        avatar = request.files.get('avatar')
        if avatar and allowed_file(avatar.filename, ALLOWED_IMAGE_EXTENSIONS):
            user.avatar = save_file(avatar, 'avatar_')
        
        db.session.commit()
        session['full_name'] = user.full_name
        session['avatar'] = user.avatar
        
        flash('Profil yeniləndi', 'success')
        return redirect(url_for('admin_profile'))
    
    return render_template('admin/profile.html', user=user)

# ============================================
# TEACHER ROUTES
# ============================================

@app.route('/teacher')
@teacher_required
def teacher_dashboard():
    teacher = User.query.get(session['user_id'])
    
    stats = {
        'total_students': db.session.query(StudentSchedule).join(Schedule).filter(
            Schedule.teacher_id == teacher.id
        ).distinct(StudentSchedule.student_id).count(),
        'total_schedules': Schedule.query.filter_by(teacher_id=teacher.id).count(),
        'total_lessons': Lesson.query.filter_by(teacher_id=teacher.id).count()
    }
    
    recent_lessons = Lesson.query.filter_by(teacher_id=teacher.id).order_by(
        Lesson.created_at.desc()
    ).limit(5).all()
    
    return render_template('teacher/dashboard.html', teacher=teacher, 
                         stats=stats, recent_lessons=recent_lessons)

@app.route('/teacher/students')
@teacher_required
def teacher_students():
    teacher = User.query.get(session['user_id'])
    schedules = Schedule.query.filter_by(teacher_id=teacher.id).all()
    
    student_ids = set()
    for schedule in schedules:
        for ss in schedule.enrolled_students:
            student_ids.add(ss.student_id)
    
    students = User.query.filter(User.id.in_(student_ids)).all() if student_ids else []
    
    return render_template('teacher/students.html', students=students)

@app.route('/teacher/schedules')
@teacher_required
def teacher_schedules():
    teacher = User.query.get(session['user_id'])
    schedules = Schedule.query.filter_by(teacher_id=teacher.id).order_by(
        Schedule.day_type, Schedule.start_time
    ).all()
    return render_template('teacher/schedules.html', schedules=schedules)

@app.route('/teacher/attendance/<int:schedule_id>')
@teacher_required
def teacher_attendance(schedule_id):
    schedule = Schedule.query.get_or_404(schedule_id)
    
    if schedule.teacher_id != session['user_id']:
        flash('Bu dərsə giriş icazəniz yoxdur', 'error')
        return redirect(url_for('teacher_schedules'))
    
    selected_date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    date = datetime.strptime(selected_date, '%Y-%m-%d').date()
    
    attendances = {}
    for ss in schedule.enrolled_students:
        att = Attendance.query.filter_by(
            student_id=ss.student_id,
            schedule_id=schedule_id,
            date=date
        ).first()
        if att:
            attendances[ss.student_id] = att
    
    return render_template('teacher/attendance.html',
                         schedule=schedule,
                         selected_date=selected_date,
                         attendances=attendances)

@app.route('/teacher/lessons', methods=['GET', 'POST'])
@teacher_required
def teacher_lessons():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        video_url = request.form.get('video_url', '').strip()
        subject = request.form.get('subject', '')
        
        pdf = request.files.get('pdf')
        pdf_filename = None
        if pdf and allowed_file(pdf.filename, ALLOWED_FILE_EXTENSIONS):
            pdf_filename = save_file(pdf, 'lesson_')
        
        lesson = Lesson(
            teacher_id=session['user_id'],
            title=title,
            description=description,
            video_url=video_url,
            pdf_file=pdf_filename,
            subject=subject
        )
        
        db.session.add(lesson)
        db.session.commit()
        
        flash('Dərs əlavə edildi', 'success')
        return redirect(url_for('teacher_lessons'))
    
    lessons = Lesson.query.filter_by(teacher_id=session['user_id']).order_by(
        Lesson.created_at.desc()
    ).all()
    return render_template('teacher/lessons.html', lessons=lessons)

@app.route('/teacher/lessons/<int:id>/delete', methods=['POST'])
@teacher_required
def delete_lesson(id):
    lesson = Lesson.query.get_or_404(id)
    
    if lesson.teacher_id != session['user_id']:
        flash('Bu dərsi silmək icazəniz yoxdur', 'error')
        return redirect(url_for('teacher_lessons'))
    
    db.session.delete(lesson)
    db.session.commit()
    flash('Dərs silindi', 'success')
    return redirect(url_for('teacher_lessons'))

@app.route('/teacher/profile', methods=['GET', 'POST'])
@teacher_required
def teacher_profile():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.full_name = request.form.get('full_name', '').strip()
        user.email = request.form.get('email', '').strip().lower()
        user.phone = request.form.get('phone', '').strip()
        user.bio = request.form.get('bio', '').strip()
        
        new_password = request.form.get('password', '')
        if new_password:
            user.password = hash_password(new_password)
        
        avatar = request.files.get('avatar')
        if avatar and allowed_file(avatar.filename, ALLOWED_IMAGE_EXTENSIONS):
            user.avatar = save_file(avatar, 'avatar_')
        
        db.session.commit()
        session['full_name'] = user.full_name
        session['avatar'] = user.avatar
        
        flash('Profil yeniləndi', 'success')
        return redirect(url_for('teacher_profile'))
    
    return render_template('teacher/profile.html', user=user)

# ============================================
# STUDENT ROUTES
# ============================================

@app.route('/student')
@student_required
def student_dashboard():
    student = User.query.get(session['user_id'])
    
    my_schedules = StudentSchedule.query.filter_by(student_id=student.id).all()
    
    # Get lessons from my teachers
    my_lessons = []
    teacher_ids = set()
    for ss in my_schedules:
        teacher_ids.add(ss.schedule.teacher_id)
    
    if teacher_ids:
        my_lessons = Lesson.query.filter(
            Lesson.teacher_id.in_(teacher_ids)
        ).order_by(Lesson.created_at.desc()).limit(6).all()
    
    upcoming_exams = Exam.query.filter(
        Exam.exam_date > datetime.now(),
        Exam.is_active == True
    ).order_by(Exam.exam_date).limit(3).all()
    
    return render_template('student/dashboard.html',
                         student=student,
                         my_schedules=my_schedules,
                         my_lessons=my_lessons,
                         upcoming_exams=upcoming_exams)

@app.route('/student/schedule')
@student_required
def student_schedule():
    student = User.query.get(session['user_id'])
    my_schedules = StudentSchedule.query.filter_by(student_id=student.id).all()
    return render_template('student/schedule.html', my_schedules=my_schedules)

@app.route('/student/lessons')
@student_required
def student_lessons():
    student = User.query.get(session['user_id'])
    
    my_schedules = StudentSchedule.query.filter_by(student_id=student.id).all()
    teacher_ids = set(ss.schedule.teacher_id for ss in my_schedules)
    
    lessons = []
    if teacher_ids:
        lessons = Lesson.query.filter(
            Lesson.teacher_id.in_(teacher_ids)
        ).order_by(Lesson.created_at.desc()).all()
    
    return render_template('student/lessons.html', lessons=lessons)

@app.route('/student/exams')
@student_required
def student_exams():
    student = User.query.get(session['user_id'])
    
    exams = Exam.query.filter(
        Exam.exam_date > datetime.now(),
        Exam.is_active == True
    ).order_by(Exam.exam_date).all()
    
    registered_exam_ids = [er.exam_id for er in 
                          ExamRegistration.query.filter_by(student_id=student.id).all()]
    
    return render_template('student/exams.html', 
                         exams=exams, 
                         registered_exam_ids=registered_exam_ids)

@app.route('/student/exams/<int:exam_id>/register', methods=['POST'])
@student_required
def register_exam(exam_id):
    student = User.query.get(session['user_id'])
    exam = Exam.query.get_or_404(exam_id)
    
    # Check if already registered
    existing = ExamRegistration.query.filter_by(
        exam_id=exam_id, 
        student_id=student.id
    ).first()
    
    if existing:
        flash('Artıq qeydiyyatdan keçmisiniz', 'warning')
        return redirect(url_for('student_exams'))
    
    # Check if exam is full
    if exam.is_full:
        flash('İmtahan üçün yer qalmayıb', 'error')
        return redirect(url_for('student_exams'))
    
    registration = ExamRegistration(exam_id=exam_id, student_id=student.id)
    db.session.add(registration)
    db.session.commit()
    
    flash('İmtahana uğurla qeydiyyatdan keçdiniz', 'success')
    return redirect(url_for('student_exams'))

@app.route('/student/profile', methods=['GET', 'POST'])
@student_required
def student_profile():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.full_name = request.form.get('full_name', '').strip()
        user.father_name = request.form.get('father_name', '').strip()
        user.email = request.form.get('email', '').strip().lower()
        user.phone = request.form.get('phone', '').strip()
        user.university = request.form.get('university', '').strip()
        user.major = request.form.get('major', '').strip()
        user.course = request.form.get('course', type=int)
        user.foreign_language = request.form.get('foreign_language', '')
        
        new_password = request.form.get('password', '')
        if new_password:
            user.password = hash_password(new_password)
        
        avatar = request.files.get('avatar')
        if avatar and allowed_file(avatar.filename, ALLOWED_IMAGE_EXTENSIONS):
            user.avatar = save_file(avatar, 'avatar_')
        
        db.session.commit()
        session['full_name'] = user.full_name
        session['avatar'] = user.avatar
        
        flash('Profil yeniləndi', 'success')
        return redirect(url_for('student_profile'))
    
    return render_template('student/profile.html', user=user)

# ============================================
# API ROUTES
# ============================================

@app.route('/api/exam/<int:exam_id>/count')
def api_exam_count(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    return jsonify({
        'registered': exam.registered_count,
        'max': exam.max_students,
        'is_full': exam.is_full
    })

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500

# ============================================
# INITIALIZATION
# ============================================

def init_db():
    with app.app_context():
        db.create_all()
        
        # Create default admin
        if not User.query.filter_by(email='admin@masterol.az').first():
            admin = User(
                email='admin@masterol.az',
                password=hash_password('admin123'),
                full_name='Administrator',
                phone='+994501234567',
                role='admin',
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print('Default admin created: admin@masterol.az / admin123')

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
