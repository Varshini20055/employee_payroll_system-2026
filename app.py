from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from io import BytesIO
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.secret_key = "employee_secret_key"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///employee.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    employees = db.relationship("Employee", backref="department", lazy=True)

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    designation = db.Column(db.String(100), nullable=False)
    salary_per_day = db.Column(db.Float, nullable=False)
    attendance_days = db.Column(db.Integer, nullable=False)
    month = db.Column(db.String(20), nullable=False)
    total_salary = db.Column(db.Float, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("department.id"), nullable=False)
    date_added = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/')
def index():
    employees = Employee.query.all()
    return render_template('index.html', employees=employees)

@app.route('/add_employee', methods=['GET', 'POST'])
def add_employee():
    departments = Department.query.all()

    if request.method == 'POST':
        name = request.form['name']
        designation = request.form['designation']
        salary_per_day = float(request.form['salary_per_day'])
        attendance_days = int(request.form['attendance_days'])
        month = request.form['month']
        department_id = int(request.form['department_id'])

        total_salary = salary_per_day * attendance_days

        existing_entry = Employee.query.filter_by(name=name, month=month).first()
        if existing_entry:
            existing_entry.salary_per_day = salary_per_day
            existing_entry.attendance_days = attendance_days
            existing_entry.total_salary = total_salary
            existing_entry.designation = designation
            existing_entry.department_id = department_id
            db.session.commit()
            flash(f"{name}'s salary updated for {month}!", "info")
        else:
            new_emp = Employee(
                name=name,
                designation=designation,
                salary_per_day=salary_per_day,
                attendance_days=attendance_days,
                month=month,
                total_salary=total_salary,
                department_id=department_id
            )
            db.session.add(new_emp)
            db.session.commit()
            flash(f"{name} added successfully for {month}!", "success")

        return redirect(url_for('index'))

    return render_template('add_employee.html', departments=departments)

@app.route('/delete_employee/<int:id>')
def delete_employee(id):
    emp = Employee.query.get_or_404(id)
    db.session.delete(emp)
    db.session.commit()
    flash("Employee record deleted!", "danger")
    return redirect(url_for('index'))

@app.route('/payslip/<int:id>')
def payslip(id):
    emp = Employee.query.get_or_404(id)

    pdf_buffer = BytesIO()
    p = canvas.Canvas(pdf_buffer)
    p.setFont("Helvetica-Bold", 18)
    p.drawString(200, 800, "Employee Payslip")

    p.setFont("Helvetica", 12)
    p.drawString(100, 760, f"Name: {emp.name}")
    p.drawString(100, 740, f"Designation: {emp.designation}")
    p.drawString(100, 720, f"Department: {emp.department.name}")
    p.drawString(100, 700, f"Month: {emp.month}")
    p.drawString(100, 680, f"Salary/Day: ₹{emp.salary_per_day}")
    p.drawString(100, 660, f"Days Present: {emp.attendance_days}")
    p.drawString(100, 640, f"Total Salary: ₹{emp.total_salary}")
    p.drawString(100, 600, f"Generated On: {datetime.now().strftime('%d-%m-%Y')}")

    p.showPage()
    p.save()
    pdf_buffer.seek(0)

    filename = f"{emp.name}_{emp.month}_Payslip.pdf"
    return send_file(pdf_buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')

with app.app_context():
    db.create_all()
  
    if Department.query.count() == 0:
        db.session.add_all([
            Department(name="HR"),
            Department(name="Finance"),
            Department(name="IT"),
            Department(name="Marketing")
        ])
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)


