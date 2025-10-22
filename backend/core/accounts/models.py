from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(max_length=500, blank=True, verbose_name='بیوگرافی')
    phone_number = models.CharField(
        max_length=20, blank=True, verbose_name='شماره تلفن')
    birth_date = models.DateField(
        null=True, blank=True, verbose_name='تاریخ تولد')
    avatar = models.ImageField(
        upload_to='avatars/', null=True, blank=True, verbose_name='تصویر پروفایل')
    city = models.CharField(max_length=100, blank=True, verbose_name='شهر')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'پروفایل'
        verbose_name_plural = 'پروفایل‌ها'

    def __str__(self):
        return f'پروفایل {self.user.username}'


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
