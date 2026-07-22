from django.contrib import admin
from .forms import RequiredVariant
from . import models


class VariantInline(admin.TabularInline):
    model = models.Variant
    formset = RequiredVariant
    min_num = 1
    extra = 0
    can_delete = True


class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'short_description',
                    'get_adjusted_price', 'get_adjusted_sale_price']
    inlines = [
        VariantInline
    ]


admin.site.register(models.Product, ProductAdmin)
admin.site.register(models.Variant)