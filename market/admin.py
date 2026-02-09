from django.contrib import admin
from django.utils.html import format_html
from .models import Product, Sotuv, Qarz, QarzTolov

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['nomi', 'shtrix_code', 'tan_narxi', 'sotish_narxi', 'foydasi_display', 'soni', 'jami_foyda_display']
    list_filter = ['qoshilgan_vaqt']
    search_fields = ['nomi', 'shtrix_code']
    readonly_fields = ['qoshilgan_vaqt', 'yangilangan_vaqt']
    
    fieldsets = (
        ('Asosiy ma\'lumotlar', {
            'fields': ('nomi', 'shtrix_code', 'soni')
        }),
        ('Narx ma\'lumotlari', {
            'fields': ('tan_narxi', 'sotish_narxi')
        }),
        ('Qo\'shimcha', {
            'fields': ('qoshilgan_vaqt', 'yangilangan_vaqt'),
            'classes': ('collapse',)
        }),
    )
    
    def foydasi_display(self, obj):
        foyda = obj.foydasi
        color = 'green' if foyda > 0 else 'red'
        return format_html('<span style="color: {};">{} so\'m</span>', color, foyda)
    foydasi_display.short_description = 'Foydasi (1ta)'
    
    def jami_foyda_display(self, obj):
        jami_foyda = obj.jami_foyda
        color = 'green' if jami_foyda > 0 else 'red'
        return format_html('<span style="color: {}; font-weight: bold;">{} so\'m</span>', color, jami_foyda)
    jami_foyda_display.short_description = 'Jami foyda'


@admin.register(Sotuv)
class SotuvAdmin(admin.ModelAdmin):
    list_display = ['mahsulot', 'miqdori', 'sotish_narxi', 'jami_summa_display', 'tolov_turi_display', 'qarzdor_ismi', 'sana', 'sotuvchi']
    list_filter = ['tolov_turi', 'sana', 'sotuvchi']
    search_fields = ['mahsulot__nomi', 'qarzdor_ismi', 'qarzdor_telefon']
    date_hierarchy = 'sana'
    readonly_fields = ['jami_summa', 'sana']
    autocomplete_fields = ['mahsulot']
    
    fieldsets = (
        ('Mahsulot ma\'lumotlari', {
            'fields': ('mahsulot', 'miqdori', 'sotish_narxi', 'jami_summa')
        }),
        ('To\'lov ma\'lumotlari', {
            'fields': ('tolov_turi', 'qarzdor_ismi', 'qarzdor_telefon')
        }),
        ('Qo\'shimcha', {
            'fields': ('sotuvchi', 'izoh', 'sana')
        }),
    )
    
    def jami_summa_display(self, obj):
        return format_html('<span style="font-weight: bold; color: green;">{} so\'m</span>', obj.jami_summa)
    jami_summa_display.short_description = 'Jami summa'
    
    def tolov_turi_display(self, obj):
        colors = {
            'naxt': 'green',
            'click': 'blue',
            'qarz': 'orange'
        }
        color = colors.get(obj.tolov_turi, 'black')
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, obj.get_tolov_turi_display())
    tolov_turi_display.short_description = 'To\'lov turi'
    
    def save_model(self, request, obj, form, change):
        if not change:  # Yangi sotuv yaratilganda
            obj.sotuvchi = request.user
        super().save_model(request, obj, form, change)


class QarzTolovInline(admin.TabularInline):
    model = QarzTolov
    extra = 1
    readonly_fields = ['sana']
    fields = ['summa', 'sana', 'qabul_qiluvchi', 'izoh']


@admin.register(Qarz)
class QarzAdmin(admin.ModelAdmin):
    list_display = ['qarzdor_ismi', 'qarzdor_telefon', 'mahsulot_nomi', 'summa_display', 'tolangan_display', 'qolgan_display', 'holat_display', 'sana']
    list_filter = ['tolandi', 'sana']
    search_fields = ['qarzdor_ismi', 'qarzdor_telefon', 'mahsulot_nomi']
    date_hierarchy = 'sana'
    readonly_fields = ['summa', 'sana', 'tolov_sanasi']
    inlines = [QarzTolovInline]
    
    fieldsets = (
        ('Qarzdor ma\'lumotlari', {
            'fields': ('qarzdor_ismi', 'qarzdor_telefon')
        }),
        ('Qarz ma\'lumotlari', {
            'fields': ('mahsulot_nomi', 'summa', 'qolgan_qarz', 'sotuv')
        }),
        ('Holat', {
            'fields': ('tolandi', 'sana', 'tolov_sanasi', 'izoh')
        }),
    )
    
    def summa_display(self, obj):
        return format_html('<span style="font-weight: bold;">{} so\'m</span>', obj.summa)
    summa_display.short_description = 'Qarz summasi'
    
    def tolangan_display(self, obj):
        tolangan = obj.tolangan_summa
        return format_html('<span style="color: green;">{} so\'m</span>', tolangan)
    tolangan_display.short_description = 'To\'langan'
    
    def qolgan_display(self, obj):
        color = 'red' if obj.qolgan_qarz > 0 else 'green'
        return format_html('<span style="color: {}; font-weight: bold;">{} so\'m</span>', color, obj.qolgan_qarz)
    qolgan_display.short_description = 'Qolgan qarz'
    
    def holat_display(self, obj):
        if obj.tolandi:
            return format_html('<span style="color: green; font-weight: bold;">✓ To\'langan</span>')
        return format_html('<span style="color: red; font-weight: bold;">✗ To\'lanmagan</span>')
    holat_display.short_description = 'Holat'


@admin.register(QarzTolov)
class QarzTolovAdmin(admin.ModelAdmin):
    list_display = ['qarz', 'summa', 'sana', 'qabul_qiluvchi']
    list_filter = ['sana', 'qabul_qiluvchi']
    search_fields = ['qarz__qarzdor_ismi']
    date_hierarchy = 'sana'
    readonly_fields = ['sana']