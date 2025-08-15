from flask import Flask, render_template, redirect, url_for, request, Response, flash, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, bcrypt, User, Camera
from yolo_detect import generate_frames
import os
import threading, time
from yolo_detect import model, labels
import cv2
import requests

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
bcrypt.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    cameras = Camera.query.limit(4).all()
    return render_template('dashboard.html', cameras=cameras)

@app.route('/video_feed/<int:cam_id>')
@login_required
def video_feed(cam_id):
    camera = Camera.query.get(cam_id)
    if camera:
        return Response(generate_frames(camera.link), mimetype='multipart/x-mixed-replace; boundary=frame')
    return "Camera not found", 404

@app.route('/config', methods=['GET', 'POST'])
@login_required
def config():
    cameras = Camera.query.all()
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            name = request.form['name']
            link = request.form['link']
            cam = Camera(name=name, link=link)
            db.session.add(cam)
            db.session.commit()
        elif action == 'remove':
            cam_id = int(request.form['cam_id'])
            cam = Camera.query.get(cam_id)
            if cam:
                db.session.delete(cam)
                db.session.commit()
        elif action == 'edit':
            cam_id = int(request.form['cam_id'])
            name = request.form['name']
            link = request.form['link']
            cam = Camera.query.get(cam_id)
            if cam:
                cam.name = name
                cam.link = link
                db.session.commit()
        return redirect(url_for('config'))
    return render_template('config.html', cameras=cameras)

# Traffic light states: 0=Green, 1=Yellow, 2=Red
traffic_states = [2, 2, 2, 2]  # All red at start
state_lock = threading.Lock()
car_counts = [0, 0, 0, 0]

# Helper to count cars in a frame

def count_cars(cam_url):
    cap = cv2.VideoCapture(cam_url)
    ret, frame = cap.read()
    cap.release()
    if not ret or frame is None:
        return 0
    results = model(frame, verbose=False)
    detections = results[0].boxes
    count = 0
    for i in range(len(detections)):
        classidx = int(detections[i].cls.item())
        classname = labels[classidx]
        conf = detections[i].conf.item()
        if conf > 0.5 and classname == 'car':
            count += 1
    return count

# Test function to simulate car detection for 4 cameras
def test_car_counts():
    # Simulate car detection for 4 cameras
    import random
    return [random.randint(0, 5) for _ in range(4)]

# Traffic light logic based on simulated car detection
def traffic_light_simulator():
    import datetime
    while True:
        with state_lock:
            # Use simulated car counts for testing
            car_counts[:] = test_car_counts()
            print(f"[{datetime.datetime.now()}] Simulated car counts: {car_counts}")
            # Loop through all cameras, giving green/yellow/red respecting car count
            for green_idx in range(4):
                cars = car_counts[green_idx]
                green_time = cars * 3 if cars > 0 else 3
                # Set all to red
                for i in range(4):
                    traffic_states[i] = 2
                # Set current to green
                traffic_states[green_idx] = 0
                # Set next to yellow
                yellow_idx = (green_idx + 1) % 4
                traffic_states[yellow_idx] = 1
                print(f"[{datetime.datetime.now()}] Camera {green_idx}: GREEN for {green_time}s, Camera {yellow_idx}: YELLOW")
                print(f"[{datetime.datetime.now()}] Traffic states: {traffic_states}")
                time.sleep(green_time)
                # Switch green to yellow
                with state_lock:
                    traffic_states[green_idx] = 1
                    print(f"[{datetime.datetime.now()}] Camera {green_idx} switched to YELLOW")
                time.sleep(2)
                # Switch both to red
                with state_lock:
                    traffic_states[green_idx] = 2
                    traffic_states[yellow_idx] = 2
                    print(f"[{datetime.datetime.now()}] Camera {green_idx} and {yellow_idx} switched to RED")
                time.sleep(1)

@app.route('/traffic_states')
def get_traffic_states():
    try:
        resp = requests.get('http://127.0.0.1:5001/traffic_states', timeout=2)
        data = resp.json()
        # Only return the traffic_states array for dashboard AJAX
        return jsonify(data['traffic_states'])
    except Exception as e:
        print(f"Error fetching traffic states: {e}")
        return jsonify([2,2,2,2]), 503

@app.errorhandler(401)
def unauthorized(e):
    return redirect(url_for('login'))

sim_thread = threading.Thread(target=traffic_light_simulator, daemon=True)
sim_thread.start()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create default admin user if not exists
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True, host='0.0.0.0')
