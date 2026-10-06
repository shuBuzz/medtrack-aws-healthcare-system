"""
Gunicorn Production Server Configuration for MedTrack.
Usage: gunicorn -c gunicorn.conf.py wsgi:app
"""

import multiprocessing
import os

# Server socket
bind = os.getenv("GUNICORN_BIND", "127.0.0.1:8000")
backlog = 2048

# Worker processes
# Recommended: (2 x num_cores) + 1, capped for t2/t3.micro
workers = int(os.getenv("GUNICORN_WORKERS", "3"))
worker_class = "sync"
worker_connections = 1000
timeout = 120
keepalive = 2

# Process naming
proc_name = "medtrack_gunicorn"

# Logging configuration
accesslog = "-"  # Standard output (captured by systemd / CloudWatch)
errorlog = "-"   # Standard error
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" (%(L)ss)'
