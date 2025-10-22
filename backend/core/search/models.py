from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100)  # مثل 'غذا', 'ورزش'

    def __str__(self):
        return self.name

class Location(models.Model):
    name = models.CharField(max_length=200)  # مثل 'کافه نون'
    description = models.CharField(max_length=100)
    city = models.CharField(max_length=100)  # مثل 'تهران'
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    address = models.TextField()
    open_time = models.TimeField()
    close_time = models.TimeField()
    price_range_min = models.IntegerField()  # حداقل هزینه
    price_range_max = models.IntegerField()  # حداکثر هزینه
    latitude = models.FloatField(null=True, blank=True)  # برای نقشه
    longitude = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.name