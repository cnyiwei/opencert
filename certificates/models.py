import uuid
from django.db import models
from core.models import Organization

class CertificateTemplate(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='templates', verbose_name="所属机构")
    name = models.CharField(max_length=255, verbose_name="模板名称")
    background_image = models.ImageField(upload_to='templates/bg/', verbose_name="背景图片")
    layout_config = models.JSONField(verbose_name="布局配置", default=dict) # Stores {xy coordinates, etc}
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "证书模板"
        verbose_name_plural = verbose_name

class Event(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='events', verbose_name="所属机构")
    template = models.ForeignKey(CertificateTemplate, on_delete=models.SET_NULL, null=True, blank=True, related_name='events', verbose_name="使用的证书模板")
    name = models.CharField(max_length=255, verbose_name="活动名称")
    topic = models.CharField(max_length=255, verbose_name="课题/讲座题目", blank=True, null=True)
    date = models.DateField(verbose_name="活动日期")
    description = models.TextField(verbose_name="活动描述", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.organization.name}"

    class Meta:
        verbose_name = "活动"
        verbose_name_plural = verbose_name

class Certificate(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='certificates', verbose_name="所属活动")
    name = models.CharField(max_length=100, verbose_name="获得者姓名")
    recipient_org = models.CharField(max_length=255, verbose_name="所在单位", blank=True, null=True)
    topic = models.CharField(max_length=255, verbose_name="课题/讲座题目", blank=True, null=True)  # Added field
    cert_no = models.CharField(max_length=100, verbose_name="证书编号")
    identity_num = models.CharField(max_length=100, verbose_name="证件号/学号", help_text="用于查询匹配")
    issue_date = models.DateField(verbose_name="颁发日期")
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False, verbose_name="唯一验证码")
    
    # Optional files (generated later)
    pdf_file = models.FileField(upload_to='certs/pdfs/', blank=True, null=True, verbose_name="证书PDF")
    qr_code = models.ImageField(upload_to='certs/qrs/', blank=True, null=True, verbose_name="二维码")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.cert_no}"

    class Meta:
        verbose_name = "证书"
        verbose_name_plural = verbose_name
        unique_together = ('event', 'cert_no')
