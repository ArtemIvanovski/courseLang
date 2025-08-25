from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.shortcuts import render, redirect

from .models import UserCourse, Course
from .models import UserProficiencyTestResults


@login_required
def course_stats(request):
    if request.user.role.name != 'admin':
        return redirect('home')

    courses = Course.objects.all()
    course_data = []

    language_popularity = (
        UserCourse.objects
        .values('course__language__name')
        .annotate(total_users=Count('id'))
        .order_by('-total_users')
    )

    for course in courses:
        started_count = UserCourse.objects.filter(course=course).count()

        completed_count = UserCourse.objects.filter(course=course, completed=True).count()

        priority_stats = UserCourse.objects.filter(course=course).values('priority').annotate(
            count=Count('id')).order_by('-count')
        stopped_at_task = priority_stats[0]['priority'] if priority_stats else 'Нет данных'

        daily_stats = UserCourse.objects.filter(course=course).annotate(
            day=TruncDate('begin_date')
        ).values('day').annotate(count=Count('id')).order_by('day')

        course_data.append({
            'name': course.name,
            'started': started_count,
            'completed': completed_count,
            'stoppedAtTask': stopped_at_task,
            'dailyStats': [{'date': item['day'], 'count': item['count']} for item in daily_stats]
        })

    return render(request, 'admin/courses/course_stats.html', {
        'courses': course_data,
        'language_popularity': language_popularity
    })


@login_required
def language_progress(request):
    results = UserProficiencyTestResults.objects.filter(user=request.user).order_by('test_date')

    languages_data = {}

    for result in results:
        language_name = result.language.name
        if language_name not in languages_data:
            languages_data[language_name] = {'dates': [], 'scores': []}

        languages_data[language_name]['dates'].append(result.test_date.strftime('%Y-%m-%d'))
        languages_data[language_name]['scores'].append(result.proficiency_level)

    chart_data = {language: {
        'dates': data['dates'],
        'scores': data['scores']
    } for language, data in languages_data.items()}

    return render(request, 'user/tests/language_progress.html', {
        'languages_data': chart_data
    })
