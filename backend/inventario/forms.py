from django import forms
from .models import Producto
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class ProductoForm(forms.ModelForm):
    """Formulario web de Producto con validaciones extra (SKU, nombre, precio, stock)."""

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
        """Quita espacios y exige que el SKU no quede vacío."""
        sku = self.cleaned_data["sku"].strip()

        if not sku:
            raise forms.ValidationError("El SKU es obligatorio.")

        return sku

    def clean_nombre(self):
        """El nombre debe tener al menos 2 caracteres."""
        nombre = self.cleaned_data["nombre"].strip()

        if len(nombre) < 2:
            raise forms.ValidationError(
                "El nombre debe tener al menos 2 caracteres."
            )

        return nombre

    def clean_precio(self):
        """El precio debe ser mayor que 0."""
        precio = self.cleaned_data["precio"]

        if precio <= 0:
            raise forms.ValidationError(
                "El precio debe ser mayor que 0."
            )

        return precio

    def clean_stock(self):
        """El stock no puede ser negativo."""
        stock = self.cleaned_data["stock"]

        if stock < 0:
            raise forms.ValidationError(
                "El stock no puede ser negativo."
            )

        return stock

class RegistroForm(UserCreationForm):
    """Formulario de registro de usuario: exige correo único."""
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ("email",)

    def clean_email(self):
        """Normaliza el correo a minúsculas y verifica que no esté repetido."""
        email = self.cleaned_data.get("email", "").strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Este correo electrónico ya está registrado."
            )

        return email

class ReservaForm(forms.Form):
    """Formulario simple para indicar la cantidad de una reserva (1 a 10)."""

    cantidad = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1
    )