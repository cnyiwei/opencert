import os
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def test_pdf_gen():
    print("Starting PDF generation test...")
    
    # Path to the font file
    base_dir = os.getcwd()
    font_path = os.path.join(base_dir, 'static', 'fonts', 'simhei.ttf')
    output_path = os.path.join(base_dir, 'test_output.pdf')
    
    print(f"Looking for font at: {font_path}")
    
    if not os.path.exists(font_path):
        print("ERROR: Font file not found!")
        return

    try:
        # Register Font
        pdfmetrics.registerFont(TTFont('SimHei', font_path))
        print("Font registered successfully.")
        
        # Create PDF
        c = canvas.Canvas(output_path)
        c.setFont('SimHei', 20)
        c.drawString(100, 700, "Hello World")
        c.drawString(100, 650, "你好，世界 (Chinese Test)")
        c.save()
        print(f"PDF saved to {output_path}. Please check it manually.")
        
    except Exception as e:
        print(f"Exception occurred: {e}")

if __name__ == "__main__":
    test_pdf_gen()
