# Smart Job Portal

A Django-based job portal connecting job seekers with employers. Final project for web design class showcasing full-stack development.

## 🚀 Features

**Job Seekers**: User registration, profile management, job search & filtering, applications, status tracking
**Employers**: Job posting, application management, candidate profiles, status updates, analytics
**System**: Admin panel, email notifications, REST API, async processing, caching, security, responsive design

## 🛠️ Tech Stack

**Backend**: Django 5.2.1, DRF, Celery, Redis, SQLite, Pillow
**Frontend**: HTML5/CSS3, Tailwind CSS, JavaScript, Django Templates
**Tools**: python-decouple, django-tailwind, django-redis, django-sslserver

## 📋 Prerequisites

Python 3.8+, pip, Redis server, Git

## 🚀 Quick Start

```bash
# Clone and setup
git clone https://github.com/yourusername/smart-job-portal.git
cd smart-job-portal
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Environment setup
# Create .env file with: SECRET_KEY, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, REDIS_HOST

# Database setup
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser

# Start services
redis-server  # In separate terminal
python manage.py runserver
celery -A smart_job_portal worker --loglevel=info  # In separate terminal
```

Visit `http://127.0.0.1:8000/`

## 📱 API

**Auth**: `POST /api/auth/login/`, `POST /api/auth/register/`, `POST /api/auth/refresh/`
**Jobs**: `GET /api/jobs/`, `GET /api/jobs/{id}/`, `POST /api/jobs/`, `PUT /api/jobs/{id}/`, `DELETE /api/jobs/{id}/`
**Applications**: `POST /api/jobs/{id}/apply/`, `GET /api/applications/my/`

## 🗂️ Structure

```
smart_job_portal/
├── accounts/          # User auth & profiles
├── jobs/              # Job management
├── dashboard/         # User dashboards
├── core/              # Core functionality
├── templates/         # HTML templates
├── static/            # CSS, JS files
└── smart_job_portal/  # Settings & config
```

## ✨ Features

**Design**: Modern UI/UX, responsive layout, Tailwind CSS, Font Awesome icons
**Security**: CSRF protection, secure uploads, JWT auth, email verification, role-based access

## 🚀 Deployment

Set `DEBUG=False`, configure PostgreSQL, SMTP, static files, Redis, Celery, HTTPS

## 👨‍💻 Author

Ali Budparva - [@budparva](https://github.com/budparva)

## 📝 License

MIT License

---

*Final project for web design class - Django job portal with full-stack functionality*