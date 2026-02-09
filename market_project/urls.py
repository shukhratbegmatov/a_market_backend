from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('market.urls')),
]

# Admin panel sarlavhasi
admin.site.site_header = "Market Boshqaruv Paneli"
admin.site.site_title = "Market Admin"
admin.site.index_title = "Xush kelibsiz"