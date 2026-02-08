import csv
import io
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, FileResponse, Http404
from django.contrib import messages
from django.core.files.base import ContentFile
import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import Event, Certificate, CertificateTemplate
from .utils import generate_certificate_pdf

@login_required
def template_list(request):
    templates = CertificateTemplate.objects.filter(organization=request.user.organization)
    return render(request, 'certificates/template_list.html', {'templates': templates})

@login_required
def template_create(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        bg_image = request.FILES.get('background_image')
        if name and bg_image:
            template = CertificateTemplate.objects.create(
                organization=request.user.organization,
                name=name,
                background_image=bg_image,
                layout_config={} # Empty initially
            )
            return redirect('template_design', template_id=template.id)
    return render(request, 'certificates/template_form.html')

@login_required
def template_design(request, template_id):
    template = get_object_or_404(CertificateTemplate, id=template_id, organization=request.user.organization)
    # Serialize layout_config to ensure valid JSON in frontend
    layout_json = json.dumps(template.layout_config) if template.layout_config else '[]'
    return render(request, 'certificates/template_design.html', {'template': template, 'layout_json': layout_json})

@login_required
@csrf_exempt
def save_template_layout(request, template_id):
    if request.method == 'POST':
        try:
            template = get_object_or_404(CertificateTemplate, id=template_id, organization=request.user.organization)
            data = json.loads(request.body)
            template.layout_config = data.get('layout', [])
            template.save()
            
            # Invalidate generated PDFs for events using this template
            # This forces regeneration on next download
            for event in template.events.all():
                event.certificates.update(pdf_file=None)
                
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)

@login_required
@csrf_exempt
def update_background_image(request, template_id):
    if request.method == 'POST' and request.FILES.get('background_image'):
        try:
            template = get_object_or_404(CertificateTemplate, id=template_id, organization=request.user.organization)
            template.background_image = request.FILES['background_image']
            template.save()
            return JsonResponse({'status': 'success', 'url': template.background_image.url})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)

@login_required
def download_csv_template(request):
    """
    Generate a CSV template for certificate import
    """
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="certificate_import_template.csv"'
    response.write(u'\ufeff'.encode('utf8')) # BOM for Excel
    
    writer = csv.writer(response)
    # Header
    writer.writerow(['获得者姓名', '证书编号', '证件号/学号', '课题 (可选)', '所在单位 (可选)'])
    # Example Row
    writer.writerow(['张三', 'CERT001', '20230101', '人工智能基础', '北京大学'])
    
    return response

@login_required
def event_create(request):
    org = request.user.organization
    if request.method == 'POST':
        name = request.POST.get('name')
        date = request.POST.get('date')
        description = request.POST.get('description')
        template_id = request.POST.get('template')
        
        template = None
        if template_id:
            template = CertificateTemplate.objects.filter(id=template_id, organization=org).first()

        Event.objects.create(organization=org, name=name, date=date, description=description, template=template)
        messages.success(request, '活动创建成功')
        return redirect('dashboard_home')
    
    templates = CertificateTemplate.objects.filter(organization=org)
    return render(request, 'certificates/event_form_fixed.html', {'templates': templates})

@login_required
def event_detail_dashboard(request, event_id):
    event = get_object_or_404(Event, id=event_id, organization=request.user.organization)
    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        file_data = csv_file.read()
        
        # Try decoding with utf-8 first, then gbk (common in Windows Excel)
        decoded_file = None
        for encoding in ['utf-8', 'gbk', 'gb18030']:
            try:
                decoded_file = file_data.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        
        if not decoded_file:
            messages.error(request, '文件编码错误，请上传 UTF-8 或 GBK 格式的 CSV 文件')
            return redirect('event_detail', event_id=event.id)

        io_string = io.StringIO(decoded_file)
        reader = csv.reader(io_string)
        
        # Attempt to detect header
        # We assume the first row uses valid delimiters.
        
        try:
             # Skip header logic: Check if first row looks like a header (optional, strictly we just skip first row)
            header = next(reader, None)
            if not header:
                messages.warning(request, 'CSV 文件为空')
                return redirect('event_detail', event_id=event.id)
        except csv.Error:
            messages.error(request, 'CSV 格式解析错误')
            return redirect('event_detail', event_id=event.id)
            
        success_count = 0
        duplicate_count = 0
        format_error_count = 0
        
        for i, row in enumerate(reader):
            # Clean row data
            row = [str(x).strip() for x in row]
            
            # Expected CSV format: Name, CertNo, IDNum, Subject (optional), Organization (optional)
            if len(row) >= 3:
                name, cert_no, identity_num = row[0], row[1], row[2]
                
                # Get optional fields
                subject = ''
                recipient_org = ''
                
                if len(row) >= 4:
                    subject = row[3]
                if len(row) >= 5:
                    recipient_org = row[4]
                
                # Check empty
                if not name or not cert_no:
                    format_error_count += 1
                    continue

                if Certificate.objects.filter(event=event, cert_no=cert_no).exists():
                    duplicate_count += 1
                else:
                    try:
                        # Create certificate
                        cert = Certificate.objects.create(
                            event=event,
                            name=name,
                            cert_no=cert_no,
                            identity_num=identity_num,
                            recipient_org=recipient_org,
                            topic=subject, # Save individual topic
                            issue_date=event.date 
                        )
                        
                        # Update event's topic if subject is provided and event's topic is empty
                        # This serves as a default fallback
                        if subject and not event.topic:
                            event.topic = subject
                            event.save()
                        
                        success_count += 1
                    except Exception as e:
                        print(f"Error creating cert row {i}: {e}")
                        format_error_count += 1
            else:
                format_error_count += 1
        
        msg_type = messages.success if success_count > 0 else messages.warning
        msg = f'导入结果: 成功 {success_count} 个'
        if duplicate_count > 0:
            msg += f'，跳过重复 {duplicate_count} 个'
        if format_error_count > 0:
            msg += f'，格式错误/跳过 {format_error_count} 个'
        
        if success_count == 0 and duplicate_count == 0 and format_error_count == 0:
             msg = "未读取到任何有效数据，请检查 CSV 格式。"

        msg_type(request, msg)
        return redirect('event_detail', event_id=event.id)
    
    certs = event.certificates.all()
    return render(request, 'certificates/event_dashboard.html', {'event': event, 'certs': certs})

def certificate_search(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == 'POST':
        name = request.POST.get('name')
        identity_num = request.POST.get('identity_num')
        cert = Certificate.objects.filter(event=event, name=name, identity_num=identity_num).first()
        if cert:
            return render(request, 'certificates/search_result.html', {'cert': cert, 'event': event})
        else:
            messages.error(request, '未找到匹配的证书，请检查输入信息')
    
    return render(request, 'certificates/search_form.html', {'event': event})

@csrf_exempt
def certificate_verify(request, uuid):
    # Optimize query with select_related
    cert = get_object_or_404(Certificate.objects.select_related('event__template', 'event__organization'), uuid=uuid)
    
    # Prepare data for preview
    template = cert.event.template
    layout_json = '[]'
    cert_data = {}
    
    if template:
        layout_json = json.dumps(template.layout_config) if template.layout_config else '[]'
        
from .utils import generate_certificate_pdf, get_certificate_data_map

@csrf_exempt
def certificate_verify(request, uuid):
    # Optimize query with select_related
    cert = get_object_or_404(Certificate.objects.select_related('event__template', 'event__organization'), uuid=uuid)
    
    # Prepare data for preview
    template = cert.event.template
    layout_json = '[]'
    cert_data = {}
    
    if template:
        layout_json = json.dumps(template.layout_config) if template.layout_config else '[]'
        
        # Use centralized data mapping helper
        cert_data = get_certificate_data_map(cert)
    
    cert_data_json = json.dumps(cert_data)
    
    return render(request, 'certificates/verify.html', {
        'cert': cert, 
        'layout_json': layout_json,
        'cert_data_json': cert_data_json
    })

def download_pdf(request, uuid):
    # Optimize query
    cert = get_object_or_404(Certificate.objects.select_related('event__template', 'event__organization'), uuid=uuid)
    
    # Always regenerate PDF for each download
    base_url = request.build_absolute_uri('/')[:-1] # Remove trailing slash
    generate_certificate_pdf(cert, base_url)
    
    # Check if PDF was generated successfully
    if cert.pdf_file:
        try:
            # Open and read file content
            f = cert.pdf_file.open()
            file_content = f.read()
            f.close()
            
            # Store file path for later deletion
            pdf_file_path = cert.pdf_file.path
            
            # Create response
            response = HttpResponse(file_content, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{cert.cert_no}.pdf"'
            
            # Strong Cache Control
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, post-check=0, pre-check=0'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
            
            # Clear cache after reading but before returning response
            cert.pdf_file = None
            cert.save()
            
            # Delete the actual file
            import os
            if os.path.exists(pdf_file_path):
                try:
                    os.remove(pdf_file_path)
                except Exception:
                    pass
            
            return response
        except FileNotFoundError:
            # If file ref exists but file gone (e.g. deleted manually), regenerate
            cert.pdf_file = None
            cert.save()
            return redirect(request.path) # Retry
    else:
        raise Http404("PDF generation failed")

# CRUD Views
@login_required
def template_edit(request, template_id):
    template = get_object_or_404(CertificateTemplate, id=template_id, organization=request.user.organization)
    if request.method == 'POST':
        template.name = request.POST.get('name')
        if request.FILES.get('background_image'):
            template.background_image = request.FILES.get('background_image')
        template.save()
        
        # Invalidate generated PDFs
        for event in template.events.all():
            event.certificates.update(pdf_file=None)
            
        messages.success(request, '模板更新成功')
        return redirect('template_list')
    return render(request, 'certificates/template_form.html', {'template': template})

@login_required
def template_delete(request, template_id):
    template = get_object_or_404(CertificateTemplate, id=template_id, organization=request.user.organization)
    if request.method == 'POST':
        template.delete()
        messages.success(request, '模板已删除')
        return redirect('template_list')
    return render(request, 'certificates/confirm_delete.html', {'object': template, 'cancel_url': 'template_list'})

@login_required
def event_edit(request, event_id):
    event = get_object_or_404(Event, id=event_id, organization=request.user.organization)
    if request.method == 'POST':
        event.name = request.POST.get('name')
        event.date = request.POST.get('date')
        event.topic = request.POST.get('topic') # New Field
        event.description = request.POST.get('description')
        template_id = request.POST.get('template')
        if template_id:
            event.template = CertificateTemplate.objects.filter(id=template_id, organization=request.user.organization).first()
        else:
            event.template = None
        event.save()
        
        # Invalidate generated PDFs (name, date, topic or template might have changed)
        event.certificates.update(pdf_file=None)
        
        messages.success(request, '活动更新成功')
        return redirect('dashboard_home')
    
    templates = CertificateTemplate.objects.filter(organization=request.user.organization)
    return render(request, 'certificates/event_form_fixed.html', {'event': event, 'templates': templates})

@login_required
def event_delete(request, event_id):
    event = get_object_or_404(Event, id=event_id, organization=request.user.organization)
    if request.method == 'POST':
        event.delete()
        messages.success(request, '活动已删除')
        return redirect('dashboard_home')
    return render(request, 'certificates/confirm_delete.html', {'object': event, 'cancel_url': 'dashboard_home'})

@login_required
def certificate_edit(request, cert_id):
    cert = get_object_or_404(Certificate, id=cert_id, event__organization=request.user.organization)
    if request.method == 'POST':
        cert.name = request.POST.get('name')
        cert.cert_no = request.POST.get('cert_no')
        cert.identity_num = request.POST.get('identity_num')
        # Check uniqueness manually within event scope for update
        if Certificate.objects.filter(event=cert.event, cert_no=cert.cert_no).exclude(id=cert.id).exists():
             messages.error(request, '该证书编号在当前活动中已存在')
        else:
            cert.save()
            # Invalidate PDF
            cert.pdf_file = None
            cert.save()
            messages.success(request, '证书信息更新成功')
            return redirect('event_detail', event_id=cert.event.id)
            
    return render(request, 'certificates/certificate_form.html', {'cert': cert})

@login_required
def certificate_delete(request, cert_id):
    cert = get_object_or_404(Certificate, id=cert_id, event__organization=request.user.organization)
    event_id = cert.event.id
    if request.method == 'POST':
        cert.delete()
        messages.success(request, '证书已删除')
        return redirect('event_detail', event_id=event_id)
    return render(request, 'certificates/confirm_delete.html', {'object': cert, 'cancel_url': 'event_detail', 'cancel_arg': event_id})
