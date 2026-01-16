# Grade Report Generator (Web Version)

This web application takes in a scoresheet file from PowerTeacherPro and generates letters to parents of each student, listing their name, grade, and number of missing assignments. Teacher/school specific fields can be saved for future use, and letters can be translated into Arabic/Spanish.

## Running Locally

1. Install Python 3.11+
2. Install dependencies: `pip install -r requirements.txt`
3. Run the server: `python backend/web_server.py`
4. Open http://localhost:5000 in your browser

## Docker Deployment

1. Build and run with Docker Compose:
   ```bash
   docker-compose up --build
   ```
2. Access at http://localhost

## Production Deployment

- Configure nginx.conf with your domain
- Set up SSL certificates
- Deploy to your server
