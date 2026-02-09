from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Product, Sotuv, Qarz, QarzTolov

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'}, label='Parolni tasdiqlang')
    
    class Meta:
        model = User
        fields = ['username', 'password', 'password2', 'email', 'first_name', 'last_name']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Parollar mos kelmadi"})
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user


class ProductSerializer(serializers.ModelSerializer):
    foydasi = serializers.ReadOnlyField()
    jami_foyda = serializers.ReadOnlyField()
    
    class Meta:
        model = Product
        fields = ['id', 'nomi', 'shtrix_code', 'tan_narxi', 'sotish_narxi', 'soni', 
                  'foydasi', 'jami_foyda', 'qoshilgan_vaqt', 'yangilangan_vaqt']
        read_only_fields = ['qoshilgan_vaqt', 'yangilangan_vaqt']


class SotuvSerializer(serializers.ModelSerializer):
    mahsulot_nomi = serializers.CharField(source='mahsulot.nomi', read_only=True)
    sotuvchi_ismi = serializers.CharField(source='sotuvchi.username', read_only=True)
    
    class Meta:
        model = Sotuv
        fields = ['id', 'mahsulot', 'mahsulot_nomi', 'miqdori', 'sotish_narxi', 
                  'jami_summa', 'tolov_turi', 'qarzdor_ismi', 'qarzdor_telefon', 
                  'sana', 'sotuvchi', 'sotuvchi_ismi', 'izoh']
        read_only_fields = ['jami_summa', 'sotuvchi']


class QarzTolovSerializer(serializers.ModelSerializer):
    qabul_qiluvchi_ismi = serializers.CharField(source='qabul_qiluvchi.username', read_only=True)
    
    class Meta:
        model = QarzTolov
        fields = ['id', 'qarz', 'summa', 'sana', 'qabul_qiluvchi', 'qabul_qiluvchi_ismi', 'izoh']
        read_only_fields = ['sana', 'qabul_qiluvchi']


class QarzSerializer(serializers.ModelSerializer):
    tolovlar = QarzTolovSerializer(many=True, read_only=True)
    tolangan_summa = serializers.ReadOnlyField()
    
    class Meta:
        model = Qarz
        fields = ['id', 'qarzdor_ismi', 'qarzdor_telefon', 'mahsulot_nomi', 'summa', 
                  'qolgan_qarz', 'tolangan_summa', 'sotuv', 'sana', 'tolandi', 
                  'tolov_sanasi', 'izoh', 'tolovlar']
        read_only_fields = ['summa', 'sana', 'tolov_sanasi']