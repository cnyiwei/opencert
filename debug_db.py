import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'opencert.settings')
django.setup()

from certificates.models import Certificate

def check_db_content():
    print("Checking database content...")
    last_cert = Certificate.objects.last()
    if last_cert:
        print(f"ID: {last_cert.id}")
        print(f"Name: {last_cert.name} (Type: {type(last_cert.name)})")
        print(f"Cert No: {last_cert.cert_no}")
        print(f"PDF Path: {last_cert.pdf_file.name if last_cert.pdf_file else 'None'}")
        
        # Check encoding
        try:
            print(f"Name Hex: {last_cert.name.encode('utf-8')}")
            print("Encoding seems correct (UTF-8).")
        except Exception as e:
            print(f"Encoding error: {e}")
            
        # Force clear PDF to test regeneration
        # print("Clearing PDF file to force regeneration...")
        # last_cert.pdf_file = None
        # last_cert.save()
    else:
        print("No certificates found.")

if __name__ == "__main__":
    check_db_content()
