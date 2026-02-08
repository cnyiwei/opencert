import os
import urllib.request
import ssl

# Fix for SSL certificate verify failed
ssl._create_default_https_context = ssl._create_unverified_context

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')

DIRS = [
    os.path.join(STATIC_DIR, 'css'),
    os.path.join(STATIC_DIR, 'js'),
    os.path.join(STATIC_DIR, 'img'),
]

for d in DIRS:
    if not os.path.exists(d):
        os.makedirs(d)
        print(f"Created directory: {d}")

FILES = {
    'css/bootstrap.min.css': 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css',
    'js/bootstrap.bundle.min.js': 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js',
    'js/fabric.min.js': 'https://cdnjs.cloudflare.com/ajax/libs/fabric.js/5.3.1/fabric.min.js',
}

for path, url in FILES.items():
    file_path = os.path.join(STATIC_DIR, path)
    print(f"Downloading {url} to {file_path}...")
    try:
        urllib.request.urlretrieve(url, file_path)
        print(f"Success: {path}")
    except Exception as e:
        print(f"Failed to download {path}: {e}")
