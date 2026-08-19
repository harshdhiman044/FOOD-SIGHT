from django import forms
from .models import Establishment, InspectionReport


class InspectionUploadForm(forms.ModelForm):
    class Meta:
        model = InspectionReport
        fields = ['establishment', 'date', 'inspector_name', 'pdf_report', 'notes']
        widgets = {
            'establishment': forms.Select(attrs={
                'class': 'w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'inspector_name': forms.TextInput(attrs={
                'class': 'w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': 'Inspector full name'
            }),
            'pdf_report': forms.ClearableFileInput(attrs={
                'class': 'w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-emerald-50 file:text-emerald-700 hover:file:bg-emerald-100',
                'accept': '.pdf'
            }),
            'notes': forms.Textarea(attrs={
                'rows': 3,
                'class': 'w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': 'Optional field notes...'
            }),
        }
