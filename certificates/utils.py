import qrcode
import io
import os
from django.conf import settings
from django.core.files.base import ContentFile
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

def generate_qr_code(url):
    """
    Generate a QR code for the given URL and return it as a Django ContentFile.
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to BytesIO
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    file_content = ContentFile(buffer.getvalue())
    return file_content

def format_date_cn(d):
    """Helper to format date to Chinese format"""
    if not d: return ''
    return d.strftime('%Y年%m月%d日')

def get_certificate_data_map(certificate):
    """
    Centralized mapping of certificate fields to placeholder keys.
    Used by both PDF Generator and Visual Preview.
    """
    return {
        '{姓名}': str(certificate.name),
        '{证书编号}': str(certificate.cert_no),
        '{活动名称}': str(certificate.event.name),
        '{颁发日期}': format_date_cn(certificate.issue_date),
        '{课题}': str(certificate.topic or certificate.event.topic or ''),
        '{讲座题目}': str(certificate.topic or certificate.event.topic or ''),
        '{课题名称}': str(certificate.topic or certificate.event.topic or ''),
        '{所在单位}': str(certificate.recipient_org or ''),
        '{主办方}': str(certificate.event.organization.name),
        '{活动日期}': format_date_cn(certificate.event.date),
        # Note: Removed legacy mappings without braces to avoid text recognition errors
        # Only placeholders with braces should be processed
    }

def generate_certificate_pdf(certificate, base_url):
    """
    Generate a PDF for the certificate using ReportLab.
    Supports dynamic layout if Event has a template.
    """
    # Construct QR Metadata
    # Format dates
    evt_date = certificate.event.date.strftime('%Y年%m月%d日') if certificate.event.date else ''
    iss_date = certificate.issue_date.strftime('%Y年%m月%d日') if certificate.issue_date else ''
    
    # Build data string (multi-line)
    qr_data = (
        f"姓名: {certificate.name}\n"
        f"活动名称: {certificate.event.name}\n"
        f"活动时间: {evt_date}\n"
        f"课题: {certificate.topic or certificate.event.topic or ''}\n"
        f"所在单位: {certificate.recipient_org or ''}\n"
        f"颁发单位: {certificate.event.organization.name}\n"
        f"颁发时间: {iss_date}\n"
        f"证书编号: {certificate.cert_no}"
    )
    
    # Always regenerate QR code to ensure it matches current metadata
    # This replaces the check 'if not certificate.qr_code:'
    qr_file = generate_qr_code(qr_data)
    
    # Save/Update QR image
    # Using save=False initially to control file naming if needed, but save=True is fine
    # We use a consistent name or let Django handle it.
    filename = f"qr_{certificate.uuid}.png"
    
    # Delete old file if exists to prevent accumulation (optional but good practice)
    # Since we are overwriting the field, Django might keep old file.
    # For now, just save new one.
    certificate.qr_code.save(filename, qr_file, save=True)

    # Check validation of template
    template = certificate.event.template
    
    # Create PDF buffer
    buffer = io.BytesIO()
    
    # Determine Page Size
    if template:
        # Dynamic Generation
        try:
            bg_path = template.background_image.path
            from PIL import Image
            with Image.open(bg_path) as img:
                width, height = img.size
            
            # Create canvas with original image dimensions
            # We will handle DPI scaling at the element level, not the canvas level
            p = canvas.Canvas(buffer, pagesize=(width, height))
            p.drawImage(bg_path, 0, 0, width=width, height=height)
            
            # Load Font Optimization
            font_name = "Helvetica"
            try:
                # Check if font is already registered
                if 'SimHei' not in pdfmetrics.getRegisteredFontNames():
                    f_path = os.path.join(settings.BASE_DIR, 'static', 'fonts', 'simhei.ttf')
                    if os.path.exists(f_path):
                        pdfmetrics.registerFont(TTFont('SimHei', f_path))
                        font_name = 'SimHei'
                else:
                    font_name = 'SimHei'
            except Exception as e:
                print(f"Font loading error: {e}")
                pass
            
            # Get Data Map
            data_map = get_certificate_data_map(certificate)
            
            # Render Items
            layout = template.layout_config
            if isinstance(layout, str):
                import json
                layout = json.loads(layout)

            from reportlab.lib.utils import simpleSplit
                
            for item in layout:
                content_key = item.get('content_key')
                x = item.get('x', 0)
                y = item.get('y', 0)
                
                if content_key == 'qrcode':
                    w = item.get('width', 100)
                    h = item.get('height', 100)
                    # Use original coordinates and dimensions without DPI scaling
                    # Fabric.js and PDF now use the same coordinate system
                    rl_y = height - float(y) - float(h)
                    if certificate.qr_code:
                        p.drawImage(certificate.qr_code.path, float(x), rl_y, width=float(w), height=float(h))
                        
                else:
                    # Text - Support Mail Merge
                    pattern = item.get('text', '')
                    if not pattern and content_key:
                         pattern = content_key
                          
                    # New approach: Simple and direct text replacement
                    # This avoids any issues with format() and ensures consistent replacement
                    text_content = pattern
                    
                    # First, replace all placeholders with actual values
                    # Process data_map in reverse order to handle nested placeholders correctly
                    for k in reversed(list(data_map.keys())):
                        v = data_map[k]
                        # Handle all possible space variations
                        variations = [
                            k,                  # {姓名}
                            f' {k} ',           # {姓名}
                            f' {k}',            # {姓名}
                            f'{k} '             # {姓名} 
                        ]
                        for variation in variations:
                            text_content = text_content.replace(variation, str(v))
                    
                    # Handle double braces case (e.g., {{姓名}}) that might result in {value}
                    # This removes any remaining outer braces around placeholder values
                    import re
                    # Remove outer braces around any content that looks like a placeholder value
                    # This handles cases where we might have {张三} instead of 张三
                    text_content = re.sub(r'\{([^}]+)\}', r'\1', text_content)
                    
                    # No longer needed: This cleanup was causing placeholder content loss
                    # The regex was removing all content in braces, including actual values
                    # 
                    # We now rely on the proper replacement logic above
                    # to handle all placeholder variations correctly
                    
                    # Use original font size without DPI scaling
                    # Fabric.js and PDF now use the same coordinate system
                    raw_font_size = item.get('fontSize', 20)
                    font_size = raw_font_size  # No DPI scaling needed
                    
                    color = item.get('color', '#000000')
                    font_family = item.get('fontFamily', 'SimHei')
                    
                    if font_family not in ['SimHei', 'Helvetica']:
                         font_family = 'SimHei' 
                         
                    p.setFont(font_family, font_size)
                    p.setFillColor(color)
                    
                    # Get box dimensions
                    box_width = item.get('width', 0)
                    box_height = item.get('height', 0)
                    
                    # Clean up text content
                    # text_content = text_content.replace('\n', ' ').replace('\r', '').strip()
                    # text_content = ' '.join(text_content.split())
                    
                    # Preserving whitespace as requested. Only sanitizing carriage returns.
                    text_content = text_content.replace('\r', '')
                    # Replace newlines with spaces for now to keep flow, but Preserve Spaces
                    text_content = text_content.replace('\n', ' ')
                    
                    # Text wrapping logic - Enhanced for reliable width adaptation
                    lines = []
                    
                    try:
                        box_width = float(box_width)
                        if box_width > 0:
                            # Use original box width without DPI scaling
                            # Fabric.js and PDF now use the same coordinate system
                            scaled_box_width = box_width
                            
                            # First, try using ReportLab's simpleSplit
                            from reportlab.lib.utils import simpleSplit
                            lines = simpleSplit(text_content, font_family, font_size, scaled_box_width)
                            
                            # If simpleSplit fails or returns empty, or if lines are still too long
                            if not lines or any(p.stringWidth(line, font_family, font_size) > scaled_box_width for line in lines):
                                # Enhanced fallback: More accurate manual splitting
                                lines = []
                                current_line = ""
                                current_width = 0
                                
                                # Calculate approximate width per character
                                # For Chinese text, each character is roughly 0.6 * font_size points wide
                                char_width_estimate = font_size * 0.6
                                
                                # Process each character individually
                                for char in text_content:
                                    # Calculate width of current character
                                    char_width = p.stringWidth(char, font_family, font_size)
                                    
                                    # Check if adding this character would exceed the width
                                    if current_width + char_width <= scaled_box_width:
                                        # Add character to current line
                                        current_line += char
                                        current_width += char_width
                                    else:
                                        # Start a new line
                                        if current_line:
                                            lines.append(current_line)
                                        current_line = char
                                        current_width = char_width
                                
                                # Add the last line
                                if current_line:
                                    lines.append(current_line)
                                
                                # If still no lines, use the whole text
                                if not lines:
                                    lines = [text_content]
                        else:
                            lines = [text_content]
                    except (ValueError, TypeError):
                        lines = [text_content]
                    
                    # Final validation: Ensure all lines fit within the width
                    validated_lines = []
                    try:
                        # Allow a small tolerance (5%) because PDF font rendering might be slightly wider
                        # than the theoretical calculation or browser rendering.
                        width_tolerance = 1.05
                        
                        # Use loose width constraint for wrapping validation
                        effective_width = float(box_width) * width_tolerance
                        
                        for line in lines:
                            # Check if line exceeds width
                            if p.stringWidth(line, font_family, font_size) > effective_width:
                                # Split this line further
                                sub_lines = []
                                current_sub_line = ""
                                current_sub_width = 0
                                
                                for char in line:
                                    char_width = p.stringWidth(char, font_family, font_size)
                                    if current_sub_width + char_width <= effective_width:
                                        current_sub_line += char
                                        current_sub_width += char_width
                                    else:
                                        if current_sub_line:
                                            sub_lines.append(current_sub_line)
                                        current_sub_line = char
                                        current_sub_width = char_width
                                
                                if current_sub_line:
                                    sub_lines.append(current_sub_line)
                                
                                validated_lines.extend(sub_lines)
                            else:
                                validated_lines.append(line)
                        
                        # Use validated lines
                        lines = validated_lines
                    except (ValueError, TypeError):
                        pass
                    
                    # Coordinate convert
                    # Fabric (x, y) is Top-Left. 
                    # ReportLab drawString (x, y) is Bottom-Left baseline.
                    # Also adjust coordinates for DPI difference (Fabric.js 96 DPI vs ReportLab 72 DPI)
                    
                    # Use original coordinates without DPI scaling
                    current_x = float(x)
                    current_y = float(y)
                    line_height = font_size * 1.2 # Reduced from 1.5 to match Fabric defaults better
                    
                    for line in lines:
                        # Direct conversion from Fabric.js coordinates to ReportLab coordinates
                        # Fabric.js: top-left origin, y increases downward
                        # ReportLab: bottom-left origin, y increases upward
                        
                        # Calculate ReportLab y-coordinate for BASELINE
                        # We need to subtract font ascent to position the text "below" the Top-Left point
                        # Standard PDF fonts have ascent around 80-90% of font size
                        rl_y = height - current_y - (font_size * 0.8)
                        
                        # Ensure the text is within the canvas bounds
                        if rl_y > 0 and rl_y < height:
                            # Draw the text based on alignment
                            align = item.get('textAlign', 'left')
                            
                            if align == 'center':
                                # Fabric X is Left edge. Center is X + Width/2
                                # Ensure scaled_box_width is available (default to 0 if not set)
                                box_w = float(item.get('width', 0))
                                center_x = current_x + (box_w / 2.0)
                                p.drawCentredString(center_x, rl_y, line)
                            elif align == 'right':
                                # Fabric X is Left edge. Right is X + Width
                                box_w = float(item.get('width', 0))
                                right_x = current_x + box_w
                                p.drawRightString(right_x, rl_y, line)
                            else:
                                # Default Left
                                p.drawString(current_x, rl_y, line)
                        
                        # Move to next line
                        current_y += line_height

            p.showPage()
            p.save()
            
        except Exception as e:
            print(f"Dynamic PDF generation failed: {e}")
            # Fallback? No, just raise or save error PDF
            return None

    else:
        # Fallback to Old Static Logic (Fixed A4 Landscape)
        p = canvas.Canvas(buffer, pagesize=landscape(A4))
        width, height = landscape(A4)

        # Font Registration Logic
        font_name = "Helvetica" # Default fallback
        try:
            # Use local, project-bundled font
            f_path = os.path.join(settings.BASE_DIR, 'static', 'fonts', 'simhei.ttf')
            
            if os.path.exists(f_path):
                pdfmetrics.registerFont(TTFont('SimHei', f_path))
                font_name = 'SimHei'
            else:
                 print(f"CRITICAL: Font file not found at {f_path}")
        except Exception as e:
            print(f"CRITICAL: Font loading failed: {e}")
        
        # Drawing content (OLD STYLE)
        p.setFont(font_name, 40)
        p.drawCentredString(width / 2, height - 100, "Certificate of Achievement") # English Title
        
        if certificate.event.organization.logo:
            try:
                logo_path = certificate.event.organization.logo.path
                p.drawImage(logo_path, 30, height - 100, width=80, preserveAspectRatio=True, mask='auto')
            except:
                pass
                
        p.setFont(font_name, 20)
        p.drawCentredString(width / 2, height - 160, "荣誉证书")
        
        p.setFont(font_name, 18)
        p.drawCentredString(width / 2, height - 200, "特此证明")
        
        p.setFont(font_name, 30)
        p.drawCentredString(width / 2, height - 250, str(certificate.name))
        
        p.setFont(font_name, 18)
        p.drawCentredString(width / 2, height - 300, f"在 【{certificate.event.name}】 活动中表现优异")
        p.drawCentredString(width / 2, height - 340, f"颁发日期: {certificate.issue_date}")
        p.drawCentredString(width / 2, height - 370, f"证书编号: {certificate.cert_no}")
        
        p.setFont(font_name, 20)
        p.drawCentredString(width / 2, 100, certificate.event.organization.name)
        
        try:
            qr_path = certificate.qr_code.path
            p.drawImage(qr_path, width - 130, 30, width=100, height=100)
        except:
            pass

        p.showPage()
        p.save()
    
    # Save PDF to model
    buffer.seek(0)
    certificate.pdf_file.save(f"{certificate.cert_no}.pdf", ContentFile(buffer.getvalue()), save=True)
    
    return certificate.pdf_file.url
