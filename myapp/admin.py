from django.contrib import admin
from .models import Language


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'difficulty', 'description')
    list_display_links = ('id', 'name')
    search_fields = ('name', 'description')
    list_filter = ('difficulty',)
    ordering = ('name',)
    fields = ('name', 'difficulty', 'description')
    readonly_fields = ('id',)

    class Meta:
        verbose_name = "Язык"
        verbose_name_plural = "Языки"
