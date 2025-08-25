import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, F
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from .forms import AdminCourseForm
from .models import Course, Theory, Practise, UserCourse, LanguageProficiencyTests

logger = logging.getLogger(__name__)


@login_required
def update_course_progress(request, course_id, priority):
    course = get_object_or_404(Course, id=course_id)

    user_course = UserCourse.objects.filter(user=request.user, course=course).first()

    if user_course:
        total_lessons = Theory.objects.filter(course=course).count() + Practise.objects.filter(course=course).count()

        if priority < total_lessons:
            user_course.priority = priority + 1
            user_course.save()

            next_theory = Theory.objects.filter(course=course, number=user_course.priority).first()
            next_practise = Practise.objects.filter(course=course, number=user_course.priority).first()

            if next_theory:
                type_lesson = 'theory'
                lesson = next_theory
            else:
                type_lesson = 'practise'
                lesson = next_practise
                for question in lesson.questions:
                    question['options_str'] = ', '.join(question['options'])

            completion_percentage = ((priority - 1) / total_lessons) * 100 if total_lessons > 0 else 0
            return render(request, 'user/courses/course_lesson.html', {
                'course': course,
                'lesson': lesson,
                'type_lesson': type_lesson,
                'total_lessons': total_lessons,
                'completion_percentage': completion_percentage,
            })

        else:
            user_course.completed = True
            user_course.save()

            test = LanguageProficiencyTests.objects.filter(language=course.language).first()
            if test:
                test_id = test.id
                return render(request, 'user/courses/course_completed.html', {
                    'course': course,
                    'test_id': test_id
                })


@login_required
def check_user_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    user_course = UserCourse.objects.filter(user=request.user, course=course).first()

    if user_course:
        priority = user_course.priority

        theory = Theory.objects.filter(course=course, number=priority).first()
        practise = Practise.objects.filter(course=course, number=priority).first()

        if theory:
            type_lesson = 'theory'
            lesson = theory
        elif practise:
            type_lesson = 'practise'
            lesson = practise
            for question in lesson.questions:
                question['options_str'] = ', '.join(question['options'])
        else:
            type_lesson = None
            lesson = None

        total_lessons = Theory.objects.filter(course=course).count() + Practise.objects.filter(course=course).count()
        completion_percentage = ((priority - 1) / total_lessons) * 100 if total_lessons > 0 else 0
        return render(request, 'user/courses/course_lesson.html', {
            'course': course,
            'lesson': lesson,
            'type_lesson': type_lesson,
            'total_lessons': total_lessons,
            'completion_percentage': completion_percentage,
        })

    else:
        UserCourse.objects.create(user=request.user, course=course, priority=1)

        first_theory = Theory.objects.filter(course=course, number=1).first()
        first_practise = Practise.objects.filter(course=course, number=1).first()

        if first_theory:
            type_lesson = 'theory'
            lesson = first_theory
        else:
            type_lesson = 'practise'
            lesson = first_practise
            for question in lesson.questions:
                question['options_str'] = ', '.join(question['options'])

        total_lessons = Theory.objects.filter(course=course).count() + Practise.objects.filter(course=course).count()
        for question in lesson.questions:
            question['options_str'] = ', '.join(question['options'])

        return render(request, 'user/courses/course_lesson.html', {
            'course': course,
            'lesson': lesson,
            'type_lesson': type_lesson,
            'total_lessons': total_lessons,
            'completion_percentage': 0,
        })


@login_required
def get_user_courses(request):
    if request.user.role.name != 'user':
        return redirect('home')
    if request.method == 'GET':
        try:
            user = request.user

            completed_filter = request.GET.get('completed', None)
            sort_by_lessons = request.GET.get('sort', None)

            user_courses_query = UserCourse.objects.filter(user=user)

            if completed_filter == 'true':
                user_courses_query = user_courses_query.filter(completed=True)
            elif completed_filter == 'false':
                user_courses_query = user_courses_query.filter(completed=False)

            courses_data = []
            for user_course in user_courses_query:
                course = user_course.course

                total_lessons = Theory.objects.filter(course=course).count() + Practise.objects.filter(
                    course=course).count()
                remaining_lessons = total_lessons - user_course.priority

                courses_data.append({
                    'course_id': course.id,
                    'course_name': course.name,
                    'description': course.description,
                    'language': course.language.name,
                    'total_lessons': total_lessons,
                    'remaining_lessons': remaining_lessons,
                    'completed': user_course.completed,
                    'priority': user_course.priority,
                    'begin_date': user_course.begin_date,
                    'end_date': user_course.end_date,
                })

            if sort_by_lessons == 'asc':
                courses_data = sorted(courses_data, key=lambda x: x['remaining_lessons'])
            elif sort_by_lessons == 'desc':
                courses_data = sorted(courses_data, key=lambda x: x['remaining_lessons'], reverse=True)

            return JsonResponse({'courses': courses_data}, status=200, safe=False)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)


def get_courses(request):
    if request.method == 'GET':
        try:
            search_text = request.GET.get('search', '')
            sort_by = request.GET.get('sort_by', '')
            sort_order = request.GET.get('sort_order', 'asc')
            language_ids = request.GET.getlist('language_ids')
            level = request.GET.get('level', '')

            courses = Course.objects.filter(is_deleted=False)
            if search_text:
                courses = courses.filter(
                    Q(name__icontains=search_text) | Q(description__icontains=search_text)
                )

            if language_ids:
                courses = courses.filter(language__id__in=language_ids)

            if level:
                courses = courses.filter(proficiency_level=level)

            courses = courses.annotate(
                completed_users=Count('users', filter=Q(users__completed=True)),
                ongoing_users=Count('users', filter=Q(users__completed=False)),
                total_lessons=Count('theories') + Count('practices'),
                popularity=F('completed_users') + F('ongoing_users')
            )

            if sort_by in ['lessons', 'level', 'popularity']:
                sort_field = {
                    'lessons': 'total_lessons',
                    'level': 'proficiency_level',
                    'popularity': 'popularity'
                }.get(sort_by)
                if sort_order == 'desc':
                    sort_field = f'-{sort_field}'
                courses = courses.order_by(sort_field)

            courses_data = []
            for course in courses:
                courses_data.append({
                    'id': course.id,
                    'name': course.name,
                    'description': course.description,
                    'language': course.language.name,
                    'proficiency_level': course.get_proficiency_level_display(),
                    'completed_users': course.completed_users,
                    'ongoing_users': course.ongoing_users,
                    'total_lessons': course.total_lessons,
                    'popularity': course.popularity
                })

            return JsonResponse({'courses': courses_data}, status=200, safe=False)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required
def edit_lesson(request, pk):
    if request.user.role.name != 'admin':
        return redirect('home')

    course = get_object_or_404(Course, id=pk)

    theory_lessons = Theory.objects.filter(course=course)
    practise_lessons = Practise.objects.filter(course=course)

    if request.method == 'POST':
        if 'delete_theory' in request.POST:
            lesson_id = request.POST.get('delete_theory')
            lesson = get_object_or_404(Theory, id=lesson_id, course=course)
            lesson.delete()
            messages.success(request, 'Этап "Теория" удалён успешно!')
        elif 'delete_practise' in request.POST:
            lesson_id = request.POST.get('delete_practise')
            lesson = get_object_or_404(Practise, id=lesson_id, course=course)
            lesson.delete()
            messages.success(request, 'Этап "Практика" удалён успешно!')

        return redirect('edit_lesson', pk=pk)

    return render(request, 'admin/courses/edit_lesson.html', {
        'course': course,
        'theory_lessons': theory_lessons,
        'practise_lessons': practise_lessons,
    })


@login_required
def delete_course(request, course_id):
    if request.user.role.name != 'admin':
        return redirect('home')
    course = get_object_or_404(Course, id=course_id)

    if request.method == 'POST':
        course.is_deleted = True
        course.save()
        return redirect('course_list')

    return render(request, 'admin/courses/delete_course.html', {'course': course})


@login_required
def edit_course(request, course_id):
    if request.user.role.name != 'admin':
        return redirect('home')
    course = get_object_or_404(Course, id=course_id)
    if request.method == 'POST':
        form = AdminCourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            return redirect('course_list')
    else:
        form = AdminCourseForm(instance=course)

    return render(request, 'admin/courses/edit_course.html', {'form': form, 'course': course})


@login_required
def add_lesson(request, pk):
    if request.user.role.name != 'admin':
        return redirect('home')

    course = get_object_or_404(Course, id=pk)

    existing_numbers = list(
        Theory.objects.filter(course_id=pk).values_list('number', flat=True)
    ) + list(
        Practise.objects.filter(course_id=pk).values_list('number', flat=True)
    )
    existing_numbers = sorted(existing_numbers)
    if request.method == 'POST':
        lesson_type = request.POST.get('lesson_type')
        number = request.POST.get('number')
        name = request.POST.get('name')
        try:
            questions_data = []
            for key, value in request.POST.items():
                if key.startswith('questions[') and key.endswith('][question]'):
                    index = key.split('[')[1].split(']')[0]
                    question = request.POST.get(f'questions[{index}][question]')
                    correct_answer = request.POST.get(f'questions[{index}][correct_answer]')
                    if lesson_type == 'theory':
                        questions_data.append({
                            "question": question.strip(),
                            "correct_answer": correct_answer.strip(),
                        })
                    elif lesson_type == 'practise':
                        options = request.POST.get(f'questions[{index}][options]').split(',')
                        questions_data.append({
                            "question": question.strip(),
                            "correct_answer": correct_answer.strip(),
                            "options": [opt.strip() for opt in options],
                        })
            if not questions_data:
                return redirect('add_lesson', pk=pk)

            if lesson_type == 'theory':
                new_theory = Theory(course=course, name=name, number=number, questions=questions_data,
                                    info=request.POST.get('info'))
                new_theory.save()
            elif lesson_type == 'practise':
                new_practise = Practise(course=course, name=name, number=number, questions=questions_data,
                                        info=request.POST.get('info'))
                new_practise.save()

            return redirect('course_list')
        except Exception as e:
            messages.error(request, f'Произошла ошибка: {e}')
            return redirect('add_lesson', pk=pk)

    return render(request, 'admin/courses/add_lesson.html', {
        'course': course,
        'existing_numbers': existing_numbers,
    })


@login_required
def admin_create_course(request):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к созданию курса.')
        return redirect('home')

    if request.method == 'POST':
        form = AdminCourseForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Курс успешно создан!')
            return redirect('course_list')
        else:
            messages.error(request, 'Ошибка при создании курса. Пожалуйста, попробуйте снова.')
    else:
        form = AdminCourseForm()

    return render(request, 'admin/courses/create_course.html', {'form': form})


@login_required
def course_list(request):
    courses = Course.objects.filter(is_deleted=False).all()

    course_data = []
    for course in courses:
        number_of_stages = Theory.objects.filter(course=course).count() + Practise.objects.filter(course=course).count()
        course_data.append({
            'course': course,
            'number_of_stages': number_of_stages,
        })

    return render(request, 'admin/courses/course_list.html', {
        'course_data': course_data
    })


def get_lessons(request):
    if request.method == 'GET':
        try:
            course_id = int(request.GET.get('id'))
            print(f"Received course_id: {course_id}")
            if not course_id:
                return JsonResponse({'error': 'Course ID is required'}, status=400)

            theorys = Theory.objects.filter(course_id=course_id).order_by('number')
            practises = Practise.objects.filter(course_id=course_id).order_by('number')

            lessons = []

            for practise in practises:
                questions_data = practise.questions
                formatted_questions = [
                    {
                        'question': question['question'],
                        'options': question['options'],
                        'correct_answer': question['correct_answer']
                    }
                    for question in questions_data
                ]
                lessons.append({
                    'type': 'practise',
                    'info': practise.info,
                    'questions': formatted_questions,
                    'number': practise.number
                })

            for theory in theorys:
                questions_data = theory.questions
                formatted_questions = [
                    {
                        'question': question['question'],
                        'correct_answer': question['correct_answer']
                    }
                    for question in questions_data
                ]
                lessons.append({
                    'type': 'theory',
                    'info': theory.info,
                    'questions': formatted_questions,
                    'number': theory.number
                })

            lessons = sorted(lessons, key=lambda x: x['number'])

            return JsonResponse(lessons, safe=False)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)
