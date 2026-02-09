from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

router = DefaultRouter()
router.register(r'mahsulotlar', views.ProductViewSet, basename='mahsulot')
router.register(r'sotuvlar', views.SotuvViewSet, basename='sotuv')
router.register(r'qarzlar', views.QarzViewSet, basename='qarz')

urlpatterns = [
    # Auth
    path('auth/register/', views.register, name='register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/user/', views.current_user, name='current_user'),
    
    # Reports - name parameter qo'shildi
    path('reports/sold-products/', views.export_sold_products, name='export_sold_products'),
    path('reports/out-of-stock/', views.export_out_of_stock, name='export_out_of_stock'),
    path('reports/profit-summary/', views.profit_summary, name='profit_summary'),
    path('reports/profit-export/', views.export_profit_summary, name='export_profit_summary'),
    
    # Router
    path('', include(router.urls)),
]