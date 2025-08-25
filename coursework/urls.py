
from django.urls import path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

from myapp import views, views_language, views_statistics, views_test, views_course, views_user

schema_view = get_schema_view(
    openapi.Info(
        title="User Management API",
        default_version='v1',
        description="API для управления пользователями и ролями",
        terms_of_service="https://www.example.com/policies/terms/",
        contact=openapi.Contact(email="support@example.com"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('admin_panel/', views.admin_panel, name='admin_panel'),
    path('profile/', views.profile, name='profile'),
    path('admin_panel/languages/list', views_language.language_list, name='language_list'),
    path('getLanguages/', views_language.get_languages, name='get_languages'),
    path('get_courses/', views_course.get_courses, name='get_courses'),
    path('admin_panel/languages/add/', views_language.language_add, name='language_add'),
    path('admin_panel/languages/edit/<int:pk>/', views_language.language_edit, name='language_edit'),
    path('admin_panel/languages/delete/<int:pk>/', views_language.language_delete, name='language_delete'),
    path('check-login/', views.check_login, name='check_login'),
    path('check-email/', views.check_email, name='check_email'),
    path('getTest/', views_test.get_test, name='get_test'),
    path('isAuthenticated/', views.is_authenticated, name='is_authenticated'),
    path('getLessons/', views_course.get_lessons, name='get_lessons'),
    path('getUser/', views_user.get_user, name='get_user'),
    path('admin/tests/', views_test.admin_tests_list, name='tests_list'),
    path('admin/tests/add/', views_test.admin_add_test, name='admin_add_test'),
    path('tests/edit/<int:test_id>/', views_test.admin_edit_test, name='admin_edit_test'),
    path('tests/delete/<int:test_id>/', views_test.admin_delete_test, name='admin_delete_test'),
    path('user/tests/', views_test.user_test_list, name='user_test_list'),
    path('user/tests/take/<int:test_id>/', views_test.user_take_test, name='take_test'),
    path('update-profile/', views.update_profile, name='update_profile'),
    path('language_progress/', views_statistics.language_progress, name='language_progress'),
    path('admin/course_list/', views_course.course_list, name='course_list'),
    path('admin/create/', views_course.admin_create_course, name='create_course'),
    path('admin/edit/<int:course_id>/', views_course.edit_course, name='edit_course'),
    path('admin/delete/<int:course_id>/', views_course.delete_course, name='delete_course'),
    path('admin/edit_lesson/<int:pk>/', views_course.edit_lesson, name='edit_lesson'),
    path('admin/add_lesson/<int:pk>/', views_course.add_lesson, name='add_lesson'),
    path('admin/users/', views_user.user_list, name='user_list'),
    path('admin_panel/course_stats/', views_statistics.course_stats, name='course_stats'),
    path('user/courses/', views.user_courses, name='user_courses'),
    path('get_user_courses/', views_course.get_user_courses, name='get_user_courses'),
    path('home/', views.home, name='home'),
    path('', views.home, name='home'),
    path('about/', views.home_about, name='about'),
    path('courses/', views.home_courses, name='courses'),
    path('contact/', views.home_contact, name='contact'),
    path('languages/', views.home_languages, name='languages'),
    path('begin_start_course/<int:course_id>/', views.begin_start_course, name='begin_start_course'),
    path('check_user_course/<int:course_id>/', views_course.check_user_course, name='check_user_course'),
    path('update_course_progress/<int:course_id>/<int:priority>/', views_course.update_course_progress, name='update_course_progress'),
]

urlpatterns += [
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
]
