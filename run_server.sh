#!/bin/bash

# Activate virtual environment
source .venv/bin/activate

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create media directories
mkdir -p media/videos
mkdir -p media/visualizations
mkdir -p data

# Start development server
echo "Starting Django development server..."
echo "Access the application at: http://127.0.0.1:8000"
python manage.py runserver
