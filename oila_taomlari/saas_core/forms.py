from django import forms
from django.utils.text import slugify
from .models import Restaurant, MenuCategory, MenuProduct, Branch, RestaurantOrder

class RestaurantForm(forms.ModelForm):
    class Meta:
        model=Restaurant; fields=['name','description','phone']
    def clean_name(self):
        name=self.cleaned_data['name'].strip()
        base=slugify(name) or 'restaurant'
        if Restaurant.objects.filter(slug=base).exists():
            import uuid; self._slug=base+'-'+uuid.uuid4().hex[:5]
        else: self._slug=base
        return name

class ProductForm(forms.ModelForm):
    class Meta:
        model=MenuProduct; fields=['category','name','description','price','portions','available']
        widgets={'description':forms.Textarea(attrs={'rows':2})}

class CategoryForm(forms.ModelForm):
    class Meta: model=MenuCategory; fields=['name']

class BranchForm(forms.ModelForm):
    class Meta: model=Branch; fields=['name','address','phone']

class OrderStatusForm(forms.ModelForm):
    class Meta: model=RestaurantOrder; fields=['status']
