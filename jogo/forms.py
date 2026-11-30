from django import forms
from django.conf import settings

from .models import Disciplina


class ImportarQuestoesForm(forms.Form):
    arquivo = forms.FileField(label="Arquivo JSON")
    disciplina = forms.ModelChoiceField(
        label="Disciplina de destino",
        queryset=Disciplina.objects.all(),
        required=False,
    )

    def clean_arquivo(self):
        arquivo = self.cleaned_data["arquivo"]
        limite = getattr(settings, "JSON_IMPORT_MAX_SIZE", 50 * 1024 * 1024)
        if arquivo.size > limite:
            raise forms.ValidationError("O arquivo excede o limite de 50 MB.")
        if not arquivo.name.lower().endswith(".json"):
            raise forms.ValidationError("Envie um arquivo com extensão .json.")
        return arquivo
