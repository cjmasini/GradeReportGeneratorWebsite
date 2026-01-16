from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import json
import os
import sys
import tempfile
import base64
from werkzeug.utils import secure_filename
import logging

app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if app_root not in sys.path:
    sys.path.insert(0, app_root)

try:
    from backend.settings import Settings
    from backend.report_generator import (
        generate_report_for_selected,
        parse_students,
    )
    from backend.attendance import parse_attendance_data
    from backend.logo import create_logo_image
except ImportError:
    from settings import Settings
    from report_generator import (
        generate_report_for_selected,
        parse_students,
    )
    from attendance import parse_attendance_data
    from logo import create_logo_image

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = tempfile.mkdtemp()
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Load settings from user.settings in the project root
settings_path = os.path.join(app_root, "user.settings")
print("Settings path:", settings_path)
settings = Settings.load_from_file(settings_path)
print("Loaded settings at startup:", settings.to_dict())

@app.route('/api/load-settings', methods=['GET'])
def load_settings():
    print("Loading settings:", settings.to_dict())
    try:
        return jsonify(settings.to_dict())
    except Exception as e:
        print("Error loading settings:", e)
        return jsonify({'error': str(e)}), 500

@app.route('/api/save-settings', methods=['POST'])
def save_settings():
    try:
        data = request.get_json()
        settings.update_from_dict(data)
        settings.save_to_file(settings_path)
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/list-students', methods=['POST'])
def list_students():
    try:
        file = request.files['file']
        if not file:
            return jsonify({'error': 'No file provided'}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        students = parse_students(filepath, settings)
        items = [
            {"name": s.name, "percent": s.percent, "grade": s.grade, "first_name": s.first_name}
            for s in students
        ]
        return jsonify({'ok': True, 'data': items})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/process-attendance', methods=['POST'])
def process_attendance():
    try:
        file = request.files['file']
        if not file:
            return jsonify({'error': 'No file provided'}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        data = parse_attendance_data(filepath)
        return jsonify({'ok': True, 'data': data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate-selected', methods=['POST'])
def generate_selected():
    try:
        scoresheet_file = request.files.get('scoresheet')
        attendance_file = request.files.get('attendance')
        selection = json.loads(request.form.get('selection', '{}'))
        settings_data = json.loads(request.form.get('settings', '{}'))
        
        if not scoresheet_file:
            return jsonify({'error': 'No scoresheet file provided'}), 400
        
        # Save files temporarily
        scoresheet_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(scoresheet_file.filename))
        scoresheet_file.save(scoresheet_path)
        
        attendance_path = None
        if attendance_file:
            attendance_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(attendance_file.filename))
            attendance_file.save(attendance_path)
        
        # Update settings
        global settings
        settings.update_from_dict(settings_data)
        
        selected_map = selection.get("selected", {})
        lang_map = selection.get("languages", {})
        
        students = parse_students(scoresheet_path, settings)
        pairs = []
        for s in students:
            if selected_map.get(s.name, False):
                pairs.append((s, lang_map.get(s.name, settings.default_language)))
        
        output_dir = tempfile.mkdtemp()
        output_path = generate_report_for_selected(settings, pairs, output_dir, None, attendance_path or "")
        output_paths = [output_path] if output_path else []
        
        # Return files as base64
        files = []
        for path in output_paths:
            with open(path, 'rb') as f:
                files.append({
                    'filename': os.path.basename(path),
                    'data': base64.b64encode(f.read()).decode('utf-8')
                })
        
        return jsonify({'ok': True, 'data': files})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/pick-logo', methods=['POST'])
def pick_logo():
    try:
        file = request.files['file']
        if not file:
            return jsonify({'error': 'No file provided'}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Process logo
        logo_path = create_logo_image(filepath)
        with open(logo_path, 'rb') as f:
            logo_data = base64.b64encode(f.read()).decode('utf-8')
        
        return jsonify({'ok': True, 'data': logo_data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_file(os.path.join(app_root, 'assets', filename))

@app.route('/src/<path:filename>')
def serve_src(filename):
    return send_file(os.path.join(app_root, 'src', filename))

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_index(path):
    if path.startswith('api/'):
        return jsonify({'error': 'API route not found'}), 404
    return send_file(os.path.join(app_root, 'index.html'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)