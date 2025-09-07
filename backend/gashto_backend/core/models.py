from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class SubCategory(models.Model):
    name = models.CharField(max_length=50)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='subcategories')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # جلوگیری از تکرار نام در یک دسته‌بندی
        unique_together = ['name', 'category']

    def __str__(self):
        return f"{self.category.name} - {self.name}"


class Location(models.Model):
    name = models.CharField(max_length=100)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True)
    subcategory = models.ForeignKey(
        SubCategory, on_delete=models.SET_NULL, null=True)
    address = models.TextField()
    price_range_min = models.IntegerField()  # حداقل قیمت (مثلاً به تومان)
    price_range_max = models.IntegerField()  # حداکثر قیمت
    rating = models.FloatField(default=0.0)
    description = models.TextField()
    images = models.JSONField(default=list)  # برای لینک تصاویر
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Event(models.Model):
    title = models.CharField(max_length=100)
    creator = models.ForeignKey(User, on_delete=models.CASCADE)
    locations = models.ManyToManyField(Location)
    tags = models.JSONField(default=list)  # برای تگ‌های سلیقه
    is_public = models.BooleanField(default=True)
    participants = models.ManyToManyField(User, related_name='events')
    share_link = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
