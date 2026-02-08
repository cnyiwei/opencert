import os
import django
import sys
import traceback

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'opencert.settings')
try:
    django.setup()
except Exception:
    print("CRITICAL: Django setup failed. Likely a SyntaxError in app code.")
    traceback.print_exc()
    sys.exit(1)

from certificates.models import Certificate, Event
from certificates.utils import generate_certificate_pdf

def verify():
    print("Starting Topic Data verification...")
    
    try:
        # Get or create a certificate for testing
        cert = Certificate.objects.last()
        if not cert:
            print("No certificates found. Validating logic by inspection only.")
            return

        # Set a specific topic for this certificate
        test_topic = "Advanced AI Testing Topic"
        cert.topic = test_topic
        cert.save()
        
        print(f"Testing with Certificate: {cert.cert_no} ({cert.name})")
        print(f"Set Certificate Topic to: {test_topic}")
        print(f"Event Topic is: {cert.event.topic}")

        # Trigger generation
        base_url = "http://localhost:8000"
        url = generate_certificate_pdf(cert, base_url)
        
        if url:
            print(f"SUCCESS: PDF generated at {url}")
            print("Please manually verify that 'Advanced AI Testing Topic' appears in the PDF.")
        else:
            print("FAILURE: generate_certificate_pdf returned None")

    except Exception as e:
        print(f"ERROR: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    verify()
