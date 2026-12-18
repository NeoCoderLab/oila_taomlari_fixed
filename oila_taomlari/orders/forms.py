from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Profile, DishProposal, Category
from .services import BusinessError, normalize_phone


class SignUpForm(UserCreationForm):
    phone = forms.CharField(label='Telefon raqami', max_length=20, required=False,
                            help_text='Ixtiyoriy. Buyurtma berishda avtomatik to‘ldiriladi.')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username',)

    def clean_phone(self):
        raw = self.cleaned_data.get('phone', '')
        if not raw.strip():
            return ''
        try:
            return normalize_phone(raw)
        except BusinessError as exc:
            raise forms.ValidationError(exc.message)

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            Profile.objects.update_or_create(
                user=user, defaults={'role': 'customer', 'phone': self.cleaned_data['phone']})
        return user


class DishProposalForm(forms.ModelForm):
    class Meta:
        model = DishProposal
        fields = ('name', 'category', 'description', 'image_url', 'proposed_portions')
        labels = {
            'name': 'Taom nomi', 'category': 'Kategoriya', 'description': 'Tarkibi yoki tavsifi',
            'image_url': 'Rasm havolasi (ixtiyoriy)', 'proposed_portions': 'Tayyorlangan porsiyalar soni',
        }
        widgets = {'description': forms.Textarea(attrs={'rows': 3}), 'proposed_portions': forms.NumberInput(attrs={'min': 1, 'max': 500})}

    def clean_proposed_portions(self):
        value = self.cleaned_data['proposed_portions']
        if value < 1 or value > 500:
            raise forms.ValidationError('Porsiyalar soni 1 dan 500 gacha bo‘lishi kerak.')
        return value
