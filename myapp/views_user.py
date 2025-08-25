import uuid

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect

from .models import User, UserProficiencyTestResults, UserCourse


@login_required
def user_list(request):
    if request.user.role.name != 'admin':
        return redirect('home')

    users = User.objects.exclude(role_id=2).all()

    return render(request, 'admin/users/user_list.html', {
        'users': users,
    })


def get_user(request):
    if request.method == 'GET':
        try:
            user_id = request.GET.get('id')
            if not user_id:
                return JsonResponse({'error': 'User ID is required'}, status=400)

            try:
                user_id = uuid.UUID(user_id)
            except ValueError:
                return JsonResponse({'error': 'Invalid user ID format'}, status=400)
            print(user_id)
            user = User.objects.get(id=user_id)
            results = UserProficiencyTestResults.objects.filter(user=user).order_by('test_date')
            print(user.name)
            languages_data = {}

            for result in results:
                language_name = result.language.name
                if language_name not in languages_data:
                    languages_data[language_name] = result.proficiency_level

            user_courses = UserCourse.objects.filter(user=user).order_by('priority')
            courses_data = []

            for user_course in user_courses:
                course_info = {
                    'course_name': user_course.course.name,
                    'status': user_course.completed,
                    'priority': user_course.priority
                }
                courses_data.append(course_info)

            response_data = {
                'languages': languages_data,
                'courses': courses_data
            }

            return JsonResponse(response_data)

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)
