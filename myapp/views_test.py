import json
import logging
from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from .models import Language, LanguageProficiencyTests, UserProficiencyTestResults

logger = logging.getLogger(__name__)


def get_test(request):
    if request.method == 'GET':
        try:
            test_id = int(request.GET.get('id'))

            if not test_id:
                return JsonResponse({'error': 'Test ID is required'}, status=400)

            try:
                test = LanguageProficiencyTests.objects.get(id=test_id)
            except LanguageProficiencyTests.DoesNotExist:
                return JsonResponse({'error': 'Test not found'}, status=404)

            formatted_questions = [
                {
                    'question': question['question'],
                    'options': question['options'],
                    'correct_answer': question['correct_answer']
                }
                for question in test.questions
            ]
            return JsonResponse(formatted_questions, safe=False)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required
def admin_tests_list(request):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('home')
    tests = LanguageProficiencyTests.objects.all()
    return render(request, 'admin/tests/tests_list.html', {'tests': tests})


@login_required
def admin_add_test(request):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('home')

    languages = Language.objects.all()

    if request.method == 'POST':
        try:
            language = get_object_or_404(Language, id=request.POST['language'])

            questions_data = []
            for key, value in request.POST.items():
                if key.startswith('questions[') and key.endswith('][question]'):
                    index = key.split('[')[1].split(']')[0]
                    question = request.POST.get(f'questions[{index}][question]')
                    options = request.POST.get(f'questions[{index}][options]').split(',')
                    correct_answer = request.POST.get(f'questions[{index}][correct_answer]')
                    questions_data.append({
                        "question": question.strip(),
                        "options": [opt.strip() for opt in options],
                        "correct_answer": correct_answer.strip(),
                    })

            if not questions_data:
                messages.error(request, 'Необходимо добавить хотя бы один вопрос.')
                return redirect('admin_add_test')

            LanguageProficiencyTests.objects.create(language=language, questions=questions_data)
            messages.success(request, 'Тест успешно добавлен.')
            return redirect('tests_list')
        except Exception as e:
            messages.error(request, f'Произошла ошибка: {e}')
            return redirect('admin_add_test')

    return render(request, 'admin/tests/add_test.html', {
        'languages': languages,
        'action': 'Добавить',
    })


@login_required
def admin_edit_test(request, test_id):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('home')

    test = get_object_or_404(LanguageProficiencyTests, id=test_id)
    languages = Language.objects.all()
    formatted_questions = [
        {
            'question': question['question'],
            'options': question['options'],
            'correct_answer': question['correct_answer']
        }
        for question in test.questions
    ]

    if request.method == 'POST':
        try:
            language = get_object_or_404(Language, id=request.POST['language'])

            questions = []
            for key, value in request.POST.items():
                if key.startswith('questions[') and key.endswith('][question]'):
                    index = key.split('[')[1].split(']')[0]
                    question_text = value
                    options_key = f'questions[{index}][options]'
                    correct_answer_key = f'questions[{index}][correct_answer]'
                    options = request.POST.get(options_key, '').split(',')
                    correct_answer = request.POST.get(correct_answer_key, '')

                    questions.append({
                        'question': question_text,
                        'options': [opt.strip() for opt in options],
                        'correct_answer': correct_answer.strip(),
                    })

            if not questions:
                messages.error(request, 'Необходимо добавить хотя бы один вопрос.')
                return redirect('admin_edit_test', test_id=test.id)

            test.language = language
            test.questions = questions
            test.save()

            messages.success(request, 'Тест успешно обновлен.')
            return redirect('tests_list')
        except Exception as e:
            messages.error(request, f'Произошла ошибка: {e}')
            return redirect('admin_edit_test', test_id=test.id)

    return render(request, 'admin/tests/edit_test.html', {
        'test': test,
        'languages': languages,
        'questions': formatted_questions,
        'action': 'Редактировать',
    })


def admin_delete_test(request, test_id):
    test = get_object_or_404(LanguageProficiencyTests, id=test_id)
    if request.method == "POST":
        test.delete()
        return redirect('tests_list')
    return render(request, 'admin/tests/delete_test.html', {'test': test})


@login_required
def user_test_list(request):
    today = datetime.today().date()
    tests = LanguageProficiencyTests.objects.all()
    test_info = []

    for test in tests:
        last_test_result = UserProficiencyTestResults.objects.filter(
            user=request.user,
            language=test.language
        ).order_by('-test_date').first()

        if last_test_result:
            last_test_date = last_test_result.test_date.date()
            if last_test_date == today:
                next_test_available = datetime.combine(today, datetime.min.time()) + timedelta(days=1)
                time_diff = next_test_available - datetime.now()

                minutes = (time_diff.seconds // 60)

                status = f'Тест станет доступен через {minutes} минут'
                can_take = False
            else:
                status = ''
                can_take = True
        else:
            status = ''
            can_take = True

        test_info.append({
            'test': test,
            'status': status,
            'can_take': can_take
        })

    return render(request, 'user/tests/user_test_list.html', {'test_info': test_info})


@login_required
def user_take_test(request, test_id):
    test = get_object_or_404(LanguageProficiencyTests, id=test_id)

    questions = test.questions

    if request.method == 'POST':
        total_questions = len(questions)
        correct_answers = 0

        for i, question in enumerate(questions):
            user_answer = request.POST.get(f'question_{i + 1}')
            if user_answer == question['correct_answer']:
                correct_answers += 1

        score = (correct_answers / total_questions) * 100

        result = UserProficiencyTestResults.save_test_result(
            user=request.user,
            language=test.language,
            score=score
        )

        return render(request, 'user/tests/test_result.html', {
            'result': result,
            'language_name': test.language.name,
        })

    return render(request, 'user/tests/take_test.html', {'test': test, 'questions': questions})
