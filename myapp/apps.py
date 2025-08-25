# apps.py
import json
import os

from django.apps import AppConfig
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ObjectDoesNotExist
from django.db import IntegrityError
from django.db.models.signals import post_migrate


class MyAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'myapp'

    def ready(self):
        def create_roles_and_admin(sender, **kwargs):
            from .models import Role, User, Language, LanguageProficiencyTests, Course, Theory, Practise, \
                UserProficiencyTestResults, UserCourse
            import random
            from django.utils.timezone import now

            roles = ['user', 'admin']
            for role_name in roles:
                if not Role.objects.filter(name=role_name).exists():
                    Role.objects.create(name=role_name)
                    print(f"Роль '{role_name}' была создана.")

            admin_login = getattr(settings, 'ADMIN_LOGIN', 'ADMIN')
            admin_password = getattr(settings, 'ADMIN_PASSWORD', 'ADMIN')

            try:
                admin_role = Role.objects.get(name='admin')
            except ObjectDoesNotExist:
                print("Роль 'admin' не найдена!")
                return

            if not User.objects.filter(login=admin_login).exists():
                try:
                    user = User.objects.create(
                        name="Administrator",
                        login=admin_login,
                        phone="1234567890",
                        address="Example Street 123",
                        email="admin@example.com",
                        password=admin_password,
                        role=admin_role
                    )
                    user.password = make_password(admin_password)
                    user.save()
                    print(f"Создан пользователь-администратор с логином {admin_login}")
                except IntegrityError:
                    print(f"Пользователь-администратор с логином {admin_login} уже существует.")

            languages = [
                {"name": "Английский", "difficulty": "Средний", "description": "Один из самых популярных языков мира."},
                {"name": "Французский", "difficulty": "Сложный", "description": "Официальный язык дипломатии."},
                {"name": "Испанский", "difficulty": "Легкий", "description": "Язык страсти и культуры."},
                {"name": "Немецкий", "difficulty": "Средний", "description": "Логичный и структурированный язык."},
                {"name": "Китайский", "difficulty": "Сложный",
                 "description": "Один из самых трудных языков для изучения."},
            ]

            for lang in languages:
                language, created = Language.objects.get_or_create(
                    name=lang['name'],
                    defaults={
                        'difficulty': lang['difficulty'],
                        'description': lang['description']
                    }
                )
                if created:
                    print(f"Язык '{lang['name']}' был добавлен.")
                else:
                    print(f"Язык '{lang['name']}' уже существует.")

                if not LanguageProficiencyTests.objects.filter(language=language).exists():
                    test_file_path = os.path.join(
                        settings.BASE_DIR, 'myapp\\tests', f"{language.name}.json"
                    )
                    if os.path.exists(test_file_path):
                        with open(test_file_path, 'r', encoding='utf-8') as file:
                            try:
                                test_questions = json.load(file)
                                LanguageProficiencyTests.objects.create(
                                    language=language,
                                    questions=test_questions
                                )
                                print(f"Тест для языка '{language.name}' был создан из файла {test_file_path}.")
                            except json.JSONDecodeError:
                                print(f"Ошибка декодирования JSON в файле {test_file_path}.")
                    else:
                        print(f"Файл с тестами для языка '{language.name}' не найден: {test_file_path}.")

                for i in range(1, 4):
                    course_name = f"Курс {i} ({language.name})"
                    course_description = f"Это курс уровня {['A1', 'A2', 'B1'][i - 1]} для изучения языка {language.name}."
                    proficiency_level = ['A1', 'A2', 'B1'][i - 1]

                    course, course_created = Course.objects.get_or_create(
                        name=course_name,
                        language=language,
                        defaults={
                            'description': course_description,
                            'proficiency_level': proficiency_level
                        }
                    )

                    if course_created:
                        print(f"Курс '{course_name}' был создан для языка '{language.name}'.")

            user_role, _ = Role.objects.get_or_create(name="user")
            for i in range(1, 11):
                login = f"user{i}"
                email = f"user{i}@example.com"
                if not User.objects.filter(login=login).exists():
                    user = User.objects.create(
                        name=f"User {i}",
                        login=login,
                        email=email,
                        password=make_password("password"),
                        role=user_role
                    )
                    print(f"Создан пользователь: {user.name}")

                    for language in Language.objects.all():
                        proficiency_level = random.choice(["A1", "A2", "B1", "B2", "C1", "C2"])
                        score = random.randint(50, 100)
                        UserProficiencyTestResults.objects.create(
                            user=user,
                            language=language,
                            proficiency_level=proficiency_level,
                            score=score
                        )
                        print(f"Результат теста добавлен для пользователя {user.name} и языка {language.name}.")

                    for course in Course.objects.filter(language__in=Language.objects.all()):
                        priority = random.randint(1, 3)
                        completed = priority == 3
                        UserCourse.objects.create(
                            user=user,
                            course=course,
                            priority=priority,
                            completed=completed,
                            begin_date=now(),
                            end_date=now() if completed else None
                        )
                        print(f"Пользователь {user.name} добавлен на курс {course.name} (приоритет {priority}).")

        post_migrate.connect(create_roles_and_admin, sender=self)

