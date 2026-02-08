import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'opencert.settings')
django.setup()

from certificates.models import Certificate

def clear_pdfs():
    print("Clearing cached PDF fields to force regeneration...")
    count = 0
    for cert in Certificate.objects.all():
        if cert.pdf_file:
            # Optional: Delete the actual file if you want to be clean
            # try:
            #     os.remove(cert.pdf_file.path)
            # except:
            #     pass
            
            # Clear the field reference
            cert.pdf_file = None
            cert.save()
            count += 1
    
    print(f"Cleared {count} certificates. They will be regenerated on next download.")

if __name__ == "__main__":
    clear_pdfs()
