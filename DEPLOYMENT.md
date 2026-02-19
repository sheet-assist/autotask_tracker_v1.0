# Deployment Guide - Autotask Tracker

This guide covers deploying the Autotask Tracker application to production environments.

## Table of Contents

1. [Pre-deployment Checklist](#pre-deployment-checklist)
2. [Environment Configuration](#environment-configuration)
3. [Database Setup (PostgreSQL)](#database-setup-postgresql)
4. [Static Files Configuration](#static-files-configuration)
5. [Platform-Specific Deployment](#platform-specific-deployment)
   - [Heroku](#deploying-to-heroku)
   - [DigitalOcean](#deploying-to-digitalocean)
   - [AWS EC2](#deploying-to-aws-ec2)
6. [Post-Deployment](#post-deployment)
7. [Troubleshooting](#troubleshooting)

---

## Pre-deployment Checklist

Before deploying to production, ensure you have:

- [ ] Generated a strong `SECRET_KEY` (50+ random characters)
- [ ] Set `DEBUG=False` in production environment
- [ ] Configured `ALLOWED_HOSTS` with your domain
- [ ] Set up PostgreSQL database
- [ ] Configured environment variables (`.env` or platform-specific)
- [ ] Tested application locally with `DEBUG=False`
- [ ] Collected static files (`python manage.py collectstatic`)
- [ ] Run all migrations (`python manage.py migrate`)
- [ ] Created superuser account
- [ ] Reviewed security settings (HTTPS, HSTS, etc.)

---

## Environment Configuration

### Generate Secret Key

```python
# In Python shell
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

### Production Environment Variables

Create a `.env` file or configure platform environment variables:

```bash
# Core Settings
SECRET_KEY=<your-generated-secret-key>
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
DATABASE_URL=postgresql://username:password@host:port/database_name

# Security (Enable for HTTPS)
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True

# Email (Optional)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-app-password
```

---

## Database Setup (PostgreSQL)

### Local PostgreSQL Setup

```bash
# Install PostgreSQL (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib

# Create database and user
sudo -u postgres psql
CREATE DATABASE autotask_tracker;
CREATE USER autotask_user WITH PASSWORD 'strong_password_here';
GRANT ALL PRIVILEGES ON DATABASE autotask_tracker TO autotask_user;
ALTER USER autotask_user CREATEDB;  # For tests
\q

# Test connection
psql -U autotask_user -d autotask_tracker -h localhost
```

### Database Configuration in Django

Update `DATABASE_URL` in `.env`:

```
DATABASE_URL=postgresql://autotask_user:strong_password_here@localhost:5432/autotask_tracker
```

Or configure in `settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'autotask_tracker',
        'USER': 'autotask_user',
        'PASSWORD': 'strong_password_here',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Run Migrations

```bash
python manage.py migrate
python manage.py createsuperuser
```

---

## Static Files Configuration

### Update settings.py

```python
# Static files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'static_root'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Whitenoise configuration
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Add after SecurityMiddleware
    # ... other middleware
]

# Whitenoise storage
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

### Collect Static Files

```bash
python manage.py collectstatic --noinput
```

---

## Platform-Specific Deployment

### Deploying to Heroku

#### Prerequisites
- Heroku CLI installed
- Git repository initialized
- Heroku account

#### Steps

1. **Login to Heroku**
   ```bash
   heroku login
   ```

2. **Create Heroku App**
   ```bash
   heroku create autotask-tracker
   ```

3. **Add PostgreSQL Add-on**
   ```bash
   heroku addons:create heroku-postgresql:hobby-dev
   ```

4. **Set Environment Variables**
   ```bash
   heroku config:set SECRET_KEY="your-secret-key"
   heroku config:set DEBUG=False
   heroku config:set ALLOWED_HOSTS="autotask-tracker.herokuapp.com"
   ```

5. **Deploy**
   ```bash
   git add .
   git commit -m "Prepare for Heroku deployment"
   git push heroku main
   ```

6. **Run Migrations**
   ```bash
   heroku run python manage.py migrate
   heroku run python manage.py createsuperuser
   ```

7. **Open Application**
   ```bash
   heroku open
   ```

#### View Logs
```bash
heroku logs --tail
```

---

### Deploying to DigitalOcean

#### Using DigitalOcean App Platform

1. **Create App**
   - Go to DigitalOcean → Apps → Create App
   - Connect your GitHub repository
   - Select branch (main/master)

2. **Configure Build Settings**
   - Build Command: `pip install -r requirements.txt && python manage.py collectstatic --noinput`
   - Run Command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 3`

3. **Add Database**
   - Add PostgreSQL database component
   - Copy `DATABASE_URL` to environment variables

4. **Set Environment Variables**
   ```
   SECRET_KEY=your-secret-key
   DEBUG=False
   ALLOWED_HOSTS=your-app.ondigitalocean.app
   DATABASE_URL=${db.DATABASE_URL}
   ```

5. **Deploy**
   - Click "Deploy"
   - Wait for build to complete

6. **Run Migrations**
   - Use DigitalOcean Console
   - Run: `python manage.py migrate && python manage.py createsuperuser`

---

### Deploying to AWS EC2

#### Prerequisites
- AWS account
- EC2 instance (Ubuntu 20.04 LTS recommended)
- Domain name (optional)

#### Steps

1. **Connect to EC2 Instance**
   ```bash
   ssh -i your-key.pem ubuntu@your-ec2-ip
   ```

2. **Update System**
   ```bash
   sudo apt-get update
   sudo apt-get upgrade -y
   ```

3. **Install Dependencies**
   ```bash
   sudo apt-get install python3-pip python3-venv nginx postgresql postgresql-contrib -y
   ```

4. **Clone Repository**
   ```bash
   cd /var/www
   sudo git clone https://github.com/yourusername/autotask_tracker.git
   cd autotask_tracker
   ```

5. **Setup Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   pip install gunicorn
   ```

6. **Setup PostgreSQL**
   ```bash
   sudo -u postgres psql
   CREATE DATABASE autotask_tracker;
   CREATE USER autotask_user WITH PASSWORD 'password';
   GRANT ALL PRIVILEGES ON DATABASE autotask_tracker TO autotask_user;
   \q
   ```

7. **Configure Environment**
   ```bash
   cp .env.example .env
   nano .env  # Edit with production settings
   ```

8. **Run Migrations**
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   ```

9. **Setup Gunicorn Service**
   Create `/etc/systemd/system/autotask.service`:
   ```ini
   [Unit]
   Description=Autotask Tracker Gunicorn daemon
   After=network.target

   [Service]
   User=ubuntu
   Group=www-data
   WorkingDirectory=/var/www/autotask_tracker
   Environment="PATH=/var/www/autotask_tracker/venv/bin"
   ExecStart=/var/www/autotask_tracker/venv/bin/gunicorn \
             --workers 3 \
             --bind unix:/var/www/autotask_tracker/autotask.sock \
             config.wsgi:application

   [Install]
   WantedBy=multi-user.target
   ```

   Start service:
   ```bash
   sudo systemctl start autotask
   sudo systemctl enable autotask
   ```

10. **Configure Nginx**
    Create `/etc/nginx/sites-available/autotask`:
    ```nginx
    server {
        listen 80;
        server_name your-domain.com www.your-domain.com;

        location = /favicon.ico { access_log off; log_not_found off; }

        location /static/ {
            alias /var/www/autotask_tracker/static_root/;
        }

        location /media/ {
            alias /var/www/autotask_tracker/media/;
        }

        location / {
            include proxy_params;
            proxy_pass http://unix:/var/www/autotask_tracker/autotask.sock;
        }
    }
    ```

    Enable site:
    ```bash
    sudo ln -s /etc/nginx/sites-available/autotask /etc/nginx/sites-enabled
    sudo nginx -t
    sudo systemctl restart nginx
    ```

11. **Setup SSL (Optional but Recommended)**
    ```bash
    sudo apt-get install certbot python3-certbot-nginx
    sudo certbot --nginx -d your-domain.com -d www.your-domain.com
    ```

---

## Post-Deployment

### Create Initial Data

1. **Login to Admin Panel**
   - Navigate to `https://yourdomain.com/admin`
   - Login with superuser credentials

2. **Create Users**
   - Add Admin, Team Lead, and Freelancer users
   - Set hourly rates

3. **Add Clients**
   - Create client records

4. **Create Projects**
   - Add projects with budgets
   - Assign freelancers

### Monitoring

- **View Application Logs**
  ```bash
  # Heroku
  heroku logs --tail

  # DigitalOcean
  # Use app console

  # EC2
  sudo journalctl -u autotask -f
  ```

- **Monitor Database**
  ```bash
  # Connect to PostgreSQL
  psql -U autotask_user -d autotask_tracker

  # Check table sizes
  SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
  FROM pg_tables
  WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
  ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
  ```

---

## Troubleshooting

### Static Files Not Loading

```bash
# Verify STATIC_ROOT
python manage.py findstatic custom.css

# Re-collect static files
python manage.py collectstatic --clear --noinput

# Check Nginx configuration
sudo nginx -t
```

### Database Connection Errors

```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Test database connection
psql -U autotask_user -d autotask_tracker -h localhost

# Check DATABASE_URL format
echo $DATABASE_URL
```

### Permission Errors

```bash
# Fix file permissions (EC2)
sudo chown -R ubuntu:www-data /var/www/autotask_tracker
sudo chmod -R 755 /var/www/autotask_tracker

# Fix media directory permissions
sudo chmod -R 775 /var/www/autotask_tracker/media
```

### Application Not Starting

```bash
# Check Gunicorn logs
sudo journalctl -u autotask -n 50

# Test Gunicorn manually
gunicorn config.wsgi:application --bind 0.0.0.0:8000

# Check for Python errors
python manage.py check --deploy
```

### HTTPS/SSL Issues

```bash
# Renew SSL certificate
sudo certbot renew

# Test SSL configuration
sudo certbot certificates

# Check Nginx SSL configuration
sudo nginx -t
```

---

## Security Best Practices

1. **Use Environment Variables** - Never hardcode secrets
2. **Enable HTTPS** - Always use SSL/TLS in production
3. **Regular Updates** - Keep dependencies updated
4. **Database Backups** - Schedule regular backups
5. **Monitor Logs** - Set up log monitoring and alerts
6. **Strong Passwords** - Enforce password policies
7. **Rate Limiting** - Implement rate limiting on API endpoints
8. **Firewall Rules** - Configure firewall to allow only necessary ports

---

## Maintenance

### Backup Database

```bash
# PostgreSQL backup
pg_dump -U autotask_user -h localhost autotask_tracker > backup_$(date +%Y%m%d).sql

# Restore backup
psql -U autotask_user -h localhost autotask_tracker < backup_20260211.sql
```

### Update Application

```bash
# Pull latest changes
git pull origin main

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Restart service
sudo systemctl restart autotask  # EC2
heroku restart  # Heroku
```

---

## Support

For deployment issues or questions:
- Email: support@autotasktracker.com
- Documentation: See README.md

---

**Last Updated**: February 2026
