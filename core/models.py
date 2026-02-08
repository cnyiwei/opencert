from django.db import models
from django.contrib.auth.models import User

class Organization(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='organization')
    name = models.CharField(max_length=255, verbose_name="机构名称")
    description = models.TextField(verbose_name="机构简介", blank=True)
    logo = models.ImageField(upload_to='org_logos/', verbose_name="机构Logo", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "机构"
        verbose_name_plural = verbose_name
