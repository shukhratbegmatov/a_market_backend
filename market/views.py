from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.models import User
from django.db.models import Sum, Q, Count, F, ExpressionWrapper, DecimalField
from django.utils import timezone
from django.http import HttpResponse
from datetime import datetime, timedelta
from .models import Product, Sotuv, Qarz, QarzTolov
from .serializers import (
    ProductSerializer, SotuvSerializer, QarzSerializer, 
    UserSerializer, RegisterSerializer, QarzTolovSerializer
)
from .utils import create_excel_report, create_pdf_report


# ============================================
# Authentication Views
# ============================================

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """Yangi foydalanuvchi ro'yxatdan o'tkazish"""
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': UserSerializer(user).data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def current_user(request):
    """Joriy foydalanuvchi ma'lumotlari"""
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


# ============================================
# Product ViewSet
# ============================================

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def qidiruv(self, request):
        """Mahsulotni nomi yoki shtrix kodi orqali qidirish"""
        qidiruv = request.query_params.get('q', '').strip()
        
        if not qidiruv:
            return Response({'xabar': 'Qidiruv so\'zi kiriting'}, status=status.HTTP_400_BAD_REQUEST)
        
        mahsulotlar = Product.objects.filter(
            Q(nomi__icontains=qidiruv) | Q(shtrix_code__icontains=qidiruv)
        )
        
        if mahsulotlar.exists():
            serializer = self.get_serializer(mahsulotlar, many=True)
            return Response(serializer.data)
        
        return Response({'xabar': 'Mahsulot topilmadi'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['get'])
    def kam_qolgan(self, request):
        """Omborda kam qolgan mahsulotlar"""
        chegara = int(request.query_params.get('chegara', 10))
        mahsulotlar = Product.objects.filter(soni__lte=chegara).order_by('soni')
        serializer = self.get_serializer(mahsulotlar, many=True)
        return Response(serializer.data)


# ============================================
# Sales ViewSet
# ============================================

class SotuvViewSet(viewsets.ModelViewSet):
    queryset = Sotuv.objects.all()
    serializer_class = SotuvSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        serializer.save(sotuvchi=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Mahsulot sotish"""
        data = request.data.copy()
        mahsulot_id = data.get('mahsulot')
        miqdori = int(data.get('miqdori', 0))
        tolov_turi = data.get('tolov_turi')
        
        if miqdori <= 0:
            return Response({'xabar': 'Miqdor 0 dan katta bo\'lishi kerak'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            mahsulot = Product.objects.get(id=mahsulot_id)
            
            if mahsulot.soni < miqdori:
                return Response({
                    'xabar': f'Mahsulot soni yetarli emas. Omborda: {mahsulot.soni}ta'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Qarzga sotilsa qarzdor ismi majburiy
            if tolov_turi == 'qarz' and not data.get('qarzdor_ismi'):
                return Response({'xabar': 'Qarzdor ismi kiritilishi shart'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            # Mahsulot sonini kamaytirish
            mahsulot.soni -= miqdori
            mahsulot.save()
            
            # Sotuvni saqlash
            data['sotuvchi'] = request.user.id
            serializer = self.get_serializer(data=data)
            serializer.is_valid(raise_exception=True)
            sotuv = serializer.save()
            
            # Agar qarzga sotilsa, qarz yaratish
            if tolov_turi == 'qarz':
                Qarz.objects.create(
                    qarzdor_ismi=data.get('qarzdor_ismi'),
                    qarzdor_telefon=data.get('qarzdor_telefon', ''),
                    mahsulot_nomi=mahsulot.nomi,
                    summa=sotuv.jami_summa,
                    qolgan_qarz=sotuv.jami_summa,
                    sotuv=sotuv
                )
            
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Product.DoesNotExist:
            return Response({'xabar': 'Mahsulot topilmadi'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'xabar': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def hisobot(self, request):
        """Kunlik, oylik, yillik hisobot"""
        davr = request.query_params.get('davr', 'kunlik')
        
        hozir = timezone.now()
        
        if davr == 'kunlik':
            boshlanish = hozir.replace(hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'oylik':
            boshlanish = hozir.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'yillik':
            boshlanish = hozir.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            return Response({'xabar': 'Noto\'g\'ri davr. Faqat: kunlik, oylik, yillik'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        sotuvlar = Sotuv.objects.filter(sana__gte=boshlanish)
        
        jami_summa = sotuvlar.aggregate(Sum('jami_summa'))['jami_summa__sum'] or 0
        naxt = sotuvlar.filter(tolov_turi='naxt').aggregate(Sum('jami_summa'))['jami_summa__sum'] or 0
        click = sotuvlar.filter(tolov_turi='click').aggregate(Sum('jami_summa'))['jami_summa__sum'] or 0
        qarz = sotuvlar.filter(tolov_turi='qarz').aggregate(Sum('jami_summa'))['jami_summa__sum'] or 0
        
        return Response({
            'davr': davr,
            'boshlanish': boshlanish,
            'tugash': hozir,
            'jami_summa': float(jami_summa),
            'naxt': float(naxt),
            'click': float(click),
            'qarz': float(qarz),
            'sotuvlar_soni': sotuvlar.count(),
            'sotilgan_mahsulotlar': sotuvlar.aggregate(Sum('miqdori'))['miqdori__sum'] or 0
        })
    
    @action(detail=False, methods=['get'])
    def oxirgi_sotuvlar(self, request):
        """Oxirgi sotuvlar ro'yxati"""
        limit = int(request.query_params.get('limit', 10))
        sotuvlar = self.queryset.order_by('-sana')[:limit]
        serializer = self.get_serializer(sotuvlar, many=True)
        return Response(serializer.data)


# ============================================
# Debts ViewSet
# ============================================

class QarzViewSet(viewsets.ModelViewSet):
    queryset = Qarz.objects.all()
    serializer_class = QarzSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=True, methods=['post'])
    def tolov_qilish(self, request, pk=None):
        """Qarzga to'lov qilish"""
        qarz = self.get_object()
        tolov_summasi = float(request.data.get('summa', 0))
        izoh = request.data.get('izoh', '')
        
        if tolov_summasi <= 0:
            return Response({'xabar': 'To\'lov summasi 0 dan katta bo\'lishi kerak'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        if tolov_summasi > float(qarz.qolgan_qarz):
            return Response({
                'xabar': f'To\'lov summasi qolgan qarzdan katta. Qolgan qarz: {qarz.qolgan_qarz}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # To'lovni saqlash
        QarzTolov.objects.create(
            qarz=qarz,
            summa=tolov_summasi,
            qabul_qiluvchi=request.user,
            izoh=izoh
        )
        
        # Qarzdan ayirish
        qarz.qolgan_qarz -= tolov_summasi
        
        # Agar qarz to'liq to'langan bo'lsa
        if qarz.qolgan_qarz == 0:
            qarz.tolandi = True
            qarz.tolov_sanasi = timezone.now()
        
        qarz.save()
        
        serializer = self.get_serializer(qarz)
        return Response({
            'xabar': 'To\'lov muvaffaqiyatli amalga oshirildi',
            'qarz': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def qarzdorlar(self, request):
        """To'lanmagan qarzlar ro'yxati"""
        qarzlar = self.queryset.filter(tolandi=False).order_by('-qolgan_qarz')
        
        # Qarzdorlar bo'yicha guruhlash
        qarzdorlar_dict = {}
        for qarz in qarzlar:
            if qarz.qarzdor_ismi not in qarzdorlar_dict:
                qarzdorlar_dict[qarz.qarzdor_ismi] = {
                    'ismi': qarz.qarzdor_ismi,
                    'telefon': qarz.qarzdor_telefon,
                    'jami_qarz': 0,
                    'qarzlar_soni': 0,
                    'qarzlar': []
                }
            
            qarzdorlar_dict[qarz.qarzdor_ismi]['jami_qarz'] += float(qarz.qolgan_qarz)
            qarzdorlar_dict[qarz.qarzdor_ismi]['qarzlar_soni'] += 1
            qarzdorlar_dict[qarz.qarzdor_ismi]['qarzlar'].append(QarzSerializer(qarz).data)
        
        qarzdorlar = list(qarzdorlar_dict.values())
        qarzdorlar.sort(key=lambda x: x['jami_qarz'], reverse=True)
        
        return Response({
            'qarzdorlar_soni': len(qarzdorlar),
            'jami_qarz': sum(q['jami_qarz'] for q in qarzdorlar),
            'qarzdorlar': qarzdorlar
        })
    
    @action(detail=False, methods=['get'])
    def tolangan_qarzlar(self, request):
        """To'langan qarzlar"""
        qarzlar = self.queryset.filter(tolandi=True)
        serializer = self.get_serializer(qarzlar, many=True)
        return Response(serializer.data)


# ============================================
# Reports Views
# ============================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_sold_products(request):
    """Sotilgan mahsulotlar hisoboti (Excel/PDF)"""
    try:
        format_type = request.query_params.get('format', 'excel')
        davr = request.query_params.get('davr', 'kunlik')
        
        hozir = timezone.now()
        
        if davr == 'kunlik':
            boshlanish = hozir.replace(hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'oylik':
            boshlanish = hozir.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'yillik':
            boshlanish = hozir.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            boshlanish = hozir.replace(hour=0, minute=0, second=0, microsecond=0)
        
        sotuvlar = Sotuv.objects.filter(sana__gte=boshlanish).select_related('mahsulot')
        
        sotuvlar_data = []
        for sotuv in sotuvlar:
            sotuvlar_data.append({
                'mahsulot_nomi': sotuv.mahsulot.nomi,
                'shtrix_code': sotuv.mahsulot.shtrix_code,
                'miqdori': sotuv.miqdori,
                'sotish_narxi': sotuv.sotish_narxi,
                'jami_summa': sotuv.jami_summa,
                'sana': sotuv.sana.strftime('%Y-%m-%d %H:%M')
            })
        
        jami_summa = sotuvlar.aggregate(Sum('jami_summa'))['jami_summa__sum'] or 0
        
        data = {
            'sotuvlar': sotuvlar_data,
            'jami_summa': jami_summa,
            'davr': davr,
            'boshlanish': boshlanish.strftime('%Y-%m-%d'),
            'tugash': hozir.strftime('%Y-%m-%d')
        }
        
        if format_type == 'pdf':
            pdf_file = create_pdf_report(data, 'sold_products')
            response = HttpResponse(pdf_file, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="sotilgan_mahsulotlar_{datetime.now().strftime("%Y%m%d")}.pdf"'
        else:
            excel_file = create_excel_report(data, 'sold_products')
            response = HttpResponse(
                excel_file,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="sotilgan_mahsulotlar_{datetime.now().strftime("%Y%m%d")}.xlsx"'
        
        return response
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_out_of_stock(request):
    """Omborda tugagan mahsulotlar hisoboti"""
    try:
        format_type = request.query_params.get('format', 'excel')
        chegara = int(request.query_params.get('chegara', 0))
        
        mahsulotlar = Product.objects.filter(soni__lte=chegara)
        
        mahsulotlar_data = []
        for mahsulot in mahsulotlar:
            mahsulotlar_data.append({
                'nomi': mahsulot.nomi,
                'shtrix_code': mahsulot.shtrix_code,
                'tan_narxi': mahsulot.tan_narxi,
                'sotish_narxi': mahsulot.sotish_narxi,
                'soni': mahsulot.soni
            })
        
        data = {
            'mahsulotlar': mahsulotlar_data,
            'jami_soni': len(mahsulotlar_data)
        }
        
        if format_type == 'pdf':
            pdf_file = create_pdf_report(data, 'out_of_stock')
            response = HttpResponse(pdf_file, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="tugagan_mahsulotlar_{datetime.now().strftime("%Y%m%d")}.pdf"'
        else:
            excel_file = create_excel_report(data, 'out_of_stock')
            response = HttpResponse(
                excel_file,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="tugagan_mahsulotlar_{datetime.now().strftime("%Y%m%d")}.xlsx"'
        
        return response
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profit_summary(request):
    """Foyda hisoboti - JSON"""
    try:
        davr = request.query_params.get('davr', 'kunlik')
        
        hozir = timezone.now()
        
        if davr == 'kunlik':
            boshlanish = hozir.replace(hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'oylik':
            boshlanish = hozir.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'yillik':
            boshlanish = hozir.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            boshlanish = hozir.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Barcha mahsulotlarning jami tan narxi va potensial foyda
        mahsulotlar = Product.objects.all()
        jami_tan_narxi = sum(float(m.tan_narxi) * m.soni for m in mahsulotlar)
        jami_sotish_summasi = sum(float(m.sotish_narxi) * m.soni for m in mahsulotlar)
        kutilayotgan_foyda = jami_sotish_summasi - jami_tan_narxi
        
        # Sotilgan mahsulotlarning haqiqiy foydasi
        sotuvlar = Sotuv.objects.filter(sana__gte=boshlanish).select_related('mahsulot')
        
        sotilgan_tan_narxi = 0
        haqiqiy_foyda_summa = 0
        
        for sotuv in sotuvlar:
            mahsulot_tan_narxi = float(sotuv.mahsulot.tan_narxi) * sotuv.miqdori
            mahsulot_sotish_summa = float(sotuv.jami_summa)
            
            sotilgan_tan_narxi += mahsulot_tan_narxi
            haqiqiy_foyda_summa += (mahsulot_sotish_summa - mahsulot_tan_narxi)
        
        # Foyda foizi
        foyda_foizi = (haqiqiy_foyda_summa / sotilgan_tan_narxi * 100) if sotilgan_tan_narxi > 0 else 0
        
        return Response({
            'davr': davr,
            'boshlanish': boshlanish,
            'tugash': hozir,
            'jami_tan_narxi': jami_tan_narxi,
            'jami_sotish_summasi': jami_sotish_summasi,
            'kutilayotgan_foyda': kutilayotgan_foyda,
            'sotilgan_tan_narxi': sotilgan_tan_narxi,
            'haqiqiy_foyda': haqiqiy_foyda_summa,
            'foyda_foizi': foyda_foizi,
            'sotuvlar_soni': sotuvlar.count(),
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_profit_summary(request):
    """Foyda hisoboti - Excel/PDF export"""
    try:
        format_type = request.query_params.get('format', 'excel')
        davr = request.query_params.get('davr', 'kunlik')
        
        hozir = timezone.now()
        
        if davr == 'kunlik':
            boshlanish = hozir.replace(hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'oylik':
            boshlanish = hozir.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif davr == 'yillik':
            boshlanish = hozir.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            boshlanish = hozir.replace(hour=0, minute=0, second=0, microsecond=0)
        
        mahsulotlar = Product.objects.all()
        jami_tan_narxi = sum(float(m.tan_narxi) * m.soni for m in mahsulotlar)
        jami_sotish_summasi = sum(float(m.sotish_narxi) * m.soni for m in mahsulotlar)
        kutilayotgan_foyda = jami_sotish_summasi - jami_tan_narxi
        
        sotuvlar = Sotuv.objects.filter(sana__gte=boshlanish).select_related('mahsulot')
        
        sotilgan_tan_narxi = 0
        haqiqiy_foyda_summa = 0
        
        for sotuv in sotuvlar:
            mahsulot_tan_narxi = float(sotuv.mahsulot.tan_narxi) * sotuv.miqdori
            mahsulot_sotish_summa = float(sotuv.jami_summa)
            
            sotilgan_tan_narxi += mahsulot_tan_narxi
            haqiqiy_foyda_summa += (mahsulot_sotish_summa - mahsulot_tan_narxi)
        
        foyda_foizi = (haqiqiy_foyda_summa / sotilgan_tan_narxi * 100) if sotilgan_tan_narxi > 0 else 0
        
        data = {
            'davr': davr,
            'boshlanish': boshlanish.strftime('%Y-%m-%d'),
            'tugash': hozir.strftime('%Y-%m-%d'),
            'jami_tan_narxi': jami_tan_narxi,
            'jami_sotish_summasi': jami_sotish_summasi,
            'kutilayotgan_foyda': kutilayotgan_foyda,
            'sotilgan_tan_narxi': sotilgan_tan_narxi,
            'haqiqiy_foyda': haqiqiy_foyda_summa,
            'foyda_foizi': foyda_foizi,
        }
        
        if format_type == 'pdf':
            pdf_file = create_pdf_report(data, 'profit_summary')
            response = HttpResponse(pdf_file, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="foyda_hisoboti_{datetime.now().strftime("%Y%m%d")}.pdf"'
        else:
            excel_file = create_excel_report(data, 'profit_summary')
            response = HttpResponse(
                excel_file,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="foyda_hisoboti_{datetime.now().strftime("%Y%m%d")}.xlsx"'
        
        return response
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)