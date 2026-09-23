from django.urls import path
from cadastro.views import index

app_name = 'cadastro'

urlpatterns = [
    path('', index, name='cadastro'),
]