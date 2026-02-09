from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Product(models.Model):
    nomi = models.CharField(max_length=200, verbose_name="Mahsulot nomi")
    shtrix_code = models.CharField(max_length=100, unique=True, verbose_name="Shtrix kod")
    tan_narxi = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Tan narxi")
    sotish_narxi = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Sotish narxi")
    soni = models.IntegerField(default=0, verbose_name="Mahsulot soni")
    qoshilgan_vaqt = models.DateTimeField(auto_now_add=True, verbose_name="Qo'shilgan vaqt")
    yangilangan_vaqt = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqt")
    
    @property
    def foydasi(self):
        """Bitta mahsulotdan olinadigan foyda"""
        return self.sotish_narxi - self.tan_narxi
    
    @property
    def jami_foyda(self):
        """Barcha mahsulotdan olinadigan foyda"""
        return (self.sotish_narxi - self.tan_narxi) * self.soni
    
    def __str__(self):
        return f"{self.nomi} - {self.shtrix_code}"
    
    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ['-qoshilgan_vaqt']


class Sotuv(models.Model):
    TOLOV_TURI = [
        ('naxt', 'Naxt'),
        ('qarz', 'Qarzga'),
        ('click', 'Click'),
    ]
    
    mahsulot = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Mahsulot", related_name='sotuvlar')
    miqdori = models.IntegerField(verbose_name="Miqdori")
    sotish_narxi = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Sotish narxi")
    jami_summa = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Jami summa", editable=False)
    tolov_turi = models.CharField(max_length=10, choices=TOLOV_TURI, verbose_name="To'lov turi")
    qarzdor_ismi = models.CharField(max_length=200, blank=True, null=True, verbose_name="Qarzdor ismi")
    qarzdor_telefon = models.CharField(max_length=20, blank=True, null=True, verbose_name="Qarzdor telefon")
    sana = models.DateTimeField(default=timezone.now, verbose_name="Sotuv sanasi")
    sotuvchi = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Sotuvchi")
    izoh = models.TextField(blank=True, null=True, verbose_name="Izoh")
    
    def save(self, *args, **kwargs):
        self.jami_summa = self.miqdori * self.sotish_narxi
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.mahsulot.nomi} - {self.miqdori}ta - {self.sana.strftime('%Y-%m-%d %H:%M')}"
    
    class Meta:
        verbose_name = "Sotuv"
        verbose_name_plural = "Sotuvlar"
        ordering = ['-sana']


class Qarz(models.Model):
    qarzdor_ismi = models.CharField(max_length=200, verbose_name="Qarzdor ismi")
    qarzdor_telefon = models.CharField(max_length=20, blank=True, null=True, verbose_name="Qarzdor telefon")
    mahsulot_nomi = models.CharField(max_length=200, verbose_name="Mahsulot nomi")
    summa = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Qarz summasi")
    qolgan_qarz = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Qolgan qarz")
    sotuv = models.ForeignKey(Sotuv, on_delete=models.CASCADE, related_name='qarzlar', verbose_name="Sotuv")
    sana = models.DateTimeField(default=timezone.now, verbose_name="Qarz olingan sana")
    tolandi = models.BooleanField(default=False, verbose_name="To'landi")
    tolov_sanasi = models.DateTimeField(null=True, blank=True, verbose_name="To'langan sana")
    izoh = models.TextField(blank=True, null=True, verbose_name="Izoh")
    
    @property
    def tolangan_summa(self):
        """To'langan summa"""
        return self.summa - self.qolgan_qarz
    
    def __str__(self):
        return f"{self.qarzdor_ismi} - {self.qolgan_qarz} so'm"
    
    class Meta:
        verbose_name = "Qarz"
        verbose_name_plural = "Qarzlar"
        ordering = ['-sana']


class QarzTolov(models.Model):
    """Qarzga to'lovlar tarixi"""
    qarz = models.ForeignKey(Qarz, on_delete=models.CASCADE, related_name='tolovlar', verbose_name="Qarz")
    summa = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="To'lov summasi")
    sana = models.DateTimeField(default=timezone.now, verbose_name="To'lov sanasi")
    qabul_qiluvchi = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Qabul qiluvchi")
    izoh = models.TextField(blank=True, null=True, verbose_name="Izoh")
    
    def __str__(self):
        return f"{self.qarz.qarzdor_ismi} - {self.summa} so'm - {self.sana.strftime('%Y-%m-%d')}"
    
    class Meta:
        verbose_name = "Qarz to'lov"
        verbose_name_plural = "Qarz to'lovlar"
        ordering = ['-sana']