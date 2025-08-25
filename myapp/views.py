import json
import logging

from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from .forms import UserLoginForm, UserRegistrationForm, ProfileUpdateForm
from .models import Role, User, UserProficiencyTestResults, Course, Theory, Practise, LanguageProficiencyTests, \
    UserCourse

logger = logging.getLogger(__name__)


@login_required
def admin_panel(request):
    if request.user.role.name != 'admin':
        messages.error(request, 'У вас нет доступа к этой странице.')
        return redirect('profile')
    return render(request, 'admin/admin_panel.html', {'user': request.user})


@login_required
def profile(request):
    if request.user.role.name != 'user':
        messages.error(request, 'У вас нет доступа к профилю.')
        return redirect('admin_panel')

    results = UserProficiencyTestResults.objects.filter(user=request.user).order_by('test_date')
    languages_data = {}

    for result in results:
        language_name = result.language.name
        if language_name not in languages_data:
            languages_data[language_name] = result.proficiency_level

    completed_courses = UserCourse.objects.filter(user=request.user, completed=True)
    completed_courses_data = {
        'count': completed_courses.count(),
        'courses': [course.course.name for course in completed_courses]
    }

    ongoing_courses = UserCourse.objects.filter(user=request.user, completed=False)
    ongoing_courses_data = {
        'count': ongoing_courses.count(),
        'courses': [course.course.name for course in ongoing_courses]
    }

    return render(request, 'profile/profile.html', {
        'user': request.user,
        'languages_data': languages_data,
        'completed_courses_data': completed_courses_data,
        'ongoing_courses_data': ongoing_courses_data,
    })


@login_required
def update_profile(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST)
        if form.is_valid():
            field = form.cleaned_data['field']
            new_value = form.cleaned_data['new_value']
            user = request.user

            if field == 'login':
                user.login = new_value
            elif field == 'name':
                user.name = new_value
            elif field == 'email':
                user.email = new_value

            user.save()
            messages.success(request, 'Ваш профиль успешно обновлен.')
            return redirect('profile')

    else:
        form = ProfileUpdateForm()

    return render(request, 'profile/update_profile.html', {'form': form})


def home(request):
    return render(request, 'home/home.html')


def begin_start_course(request, course_id):
    if not request.user.is_authenticated:
        return redirect("login")

    course = get_object_or_404(Course, id=course_id)

    user_language_level = (
        UserProficiencyTestResults.objects.filter(user=request.user, language=course.language)
        .order_by('-test_date')
        .first()
    )

    test_id = None
    if not user_language_level:
        status = 401
        message = f'У Вас нет результатов тестов для языка {course.language.name}'
        test = LanguageProficiencyTests.objects.filter(language=course.language).first()
        if test:
            test_id = test.id
    else:
        proficiency_order = ["A1", "A2", "B1", "B2", "C1", "C2"]
        try:
            user_level_index = proficiency_order.index(user_language_level.proficiency_level)
        except ValueError:
            user_level_index = -1

        course_level_index = proficiency_order.index(course.proficiency_level)

        if user_level_index >= course_level_index:
            status = 200
            message = ''
        else:
            status = 402
            message = 'Недостаточно знаний для прохождения данного курса'

    user_course = UserCourse.objects.filter(user=request.user, course=course).first()

    if user_course:
        status = 403
        message = 'Вы уже проходите данный курс'

    if user_course and user_course.completed:
        status = 404
        message = 'Вы уже завершили данный курс'

    total_lessons = Theory.objects.filter(course=course).count() + Practise.objects.filter(course=course).count()

    return render(request, 'home/begin_start_course.html', {
        'course': course,
        'total_lessons': total_lessons,
        'message': message,
        'status': status,
        'test_id': test_id,
    })


@login_required
def user_courses(request):
    if request.user.role.name != 'user':
        return redirect('home')

    return render(request, 'user/courses/user_courses.html')


def home_about(request):
    return render(request, 'home/home_about.html')


def home_contact(request):
    return render(request, 'home/home_contact.html')


def home_courses(request):
    return render(request, 'home/home_courses.html')


def home_languages(request):
    return render(request, 'home/home_languages.html')


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            if request.user.is_authenticated:
                logout(request)
            user = form.save(commit=False)
            role, created = Role.objects.get_or_create(name='user')
            user.role = role
            user.set_password(form.cleaned_data['password'])
            user.save()
            login(request, user)
            messages.success(request, 'Пользователь успешно зарегистрирован!')
            return redirect('profile')
        else:
            print(form.errors)
    else:
        form = UserRegistrationForm()

    return render(request, 'registration/register.html', {'form': form})


def is_authenticated(request):
    if request.user.is_authenticated:
        return JsonResponse({'message': 'User is authenticated'}, status=200)
    else:
        return JsonResponse({'error': 'User is not authorized or role is invalid'}, status=403)


def login_user(request):
    if request.user.is_authenticated and request.user.role.name == 'user':
        return redirect('profile')
    elif request.user.is_authenticated and request.user.role.name == 'admin':
        return redirect('admin_panel')
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, 'Добро пожаловать!')
                if user.role.name == 'admin':
                    return redirect('admin_panel')
                else:
                    return redirect('profile')
            else:
                messages.error(request, 'Неверный логин или пароль')
        else:
            print(form.errors)
    else:
        form = UserLoginForm()

    return render(request, 'registration/login.html', {'form': form})


def check_email(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email')
            is_taken = User.objects.filter(email=email).exists()
            return JsonResponse({'is_taken': is_taken}, status=400)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)


def check_login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            login = data.get('login')
            is_taken = User.objects.filter(login=login).exists()
            return JsonResponse({'is_taken': is_taken}, status=400)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)


def logout_user(request):
    logout(request)
    messages.success(request, 'Вы успешно вышли из аккаунта.')
    return redirect('home')
