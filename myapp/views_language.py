import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from .forms import LanguageForm
from .models import Language

logger = logging.getLogger(__name__)


@login_required
def language_list(request):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('home')
    languages = Language.objects.all()
    return render(request, 'admin/language/language_list.html', {'languages': languages})


def get_languages(request):
    if request.method == 'GET':
        try:
            languages = Language.objects.all()

            languages_data = [
                {
                    'id': language.id,
                    'name': language.name,
                    'difficulty': language.get_difficulty_display(),
                    'description': language.description or "Описание отсутствует"
                }
                for language in languages
            ]

            return JsonResponse({'languages': languages_data}, status=200, safe=False)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required
def language_add(request):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('home')
    if request.method == 'POST':
        form = LanguageForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Язык успешно добавлен!')
            return redirect('language_list')
    else:
        form = LanguageForm()
    return render(request, 'admin/language/language_add.html', {'form': form})


@login_required
def language_edit(request, pk):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('home')
    language = get_object_or_404(Language, pk=pk)
    if request.method == 'POST':
        form = LanguageForm(request.POST, instance=language)
        if form.is_valid():
            form.save()
            messages.success(request, 'Язык успешно обновлен!')
            return redirect('language_list')
    else:
        form = LanguageForm(instance=language)
    return render(request, 'admin/language/language_edit.html', {'form': form})


@login_required
def language_delete(request, pk):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('home')
    language = get_object_or_404(Language, pk=pk)
    if request.method == 'POST':
        language.delete()
        messages.success(request, 'Язык успешно удален!')
        return redirect('language_list')
    return render(request, 'admin/language/language_delete.html', {'language': language})
