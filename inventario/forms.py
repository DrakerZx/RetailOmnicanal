from django import forms
from .models import Producto
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class ProductoForm(forms.ModelForm):

    class Meta:
        model = Producto
        fields = [
            "sku",
            "nombre",
            "descripcion",
            "precio",
            "stock",
            "sucursal",
            "activo",
        ]

        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_sku(self):
        sku = self.cleaned_data["sku"].strip()

        if not sku:
            raise forms.ValidationError("El SKU es obligatorio.")

        return sku

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()

        if len(nombre) < 2:
            raise forms.ValidationError(
                "El nombre debe tener al menos 2 caracteres."
            )

        return nombre

    def clean_precio(self):
        precio = self.cleaned_data["precio"]

        if precio <= 0:
            raise forms.ValidationError(
                "El precio debe ser mayor que 0."
            )

        return precio

    def clean_stock(self):
        stock = self.cleaned_data["stock"]

        if stock < 0:
            raise forms.ValidationError(
                "El stock no puede ser negativo."
            )

        return stock

class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ("email",)

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Este correo electrónico ya está registrado."
            )

        return email

class ReservaForm(forms.Form):

    cantidad = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1
    )