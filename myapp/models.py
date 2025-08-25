# models.py
import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class ProficiencyLevel(models.TextChoices):
    A1 = "A1", "A1"
    A2 = "A2", "A2"
    B1 = "B1", "B1"
    B2 = "B2", "B2"
    C1 = "C1", "C1"
    C2 = "C2", "C2"


class UserProficiencyTestResults(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey('User', on_delete=models.SET_NULL, null=True)

    language = models.ForeignKey(
        'Language',
        on_delete=models.CASCADE,
        verbose_name="Язык"
    )
    test_date = models.DateTimeField(auto_now_add=True, verbose_name="Дата прохождения теста")
    proficiency_level = models.CharField(
        max_length=2,
        choices=ProficiencyLevel.choices,
        verbose_name="Результат теста (уровень)"
    )
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name="Процент правильных ответов",
        help_text="Укажите процент правильных ответов (например, 85.50)"
    )

    def __str__(self):
        return f"{self.user} - {self.language} - {self.proficiency_level} ({self.score}%)"

    class Meta:
        verbose_name = "Результат теста на знание языка"
        verbose_name_plural = "Результаты тестов на знание языка"
        ordering = ['-test_date']

    @classmethod
    def save_test_result(cls, user, language, score):
        if score >= 90:
            level = ProficiencyLevel.C2
        elif score >= 75:
            level = ProficiencyLevel.C1
        elif score >= 60:
            level = ProficiencyLevel.B2
        elif score >= 45:
            level = ProficiencyLevel.B1
        elif score >= 30:
            level = ProficiencyLevel.A2
        else:
            level = ProficiencyLevel.A1

        # cls.objects.filter(user=user, language=language).delete()

        return cls.objects.create(
            user=user,
            language=language,
            proficiency_level=level,
            score=score
        )


class LanguageProficiencyTests(models.Model):
    id = models.AutoField(primary_key=True)
    language = models.ForeignKey('Language', on_delete=models.CASCADE, verbose_name="Язык")
    questions = models.JSONField(verbose_name="Вопросы и варианты ответов")

    def __str__(self):
        return f"{self.language.name}"

    class Meta:
        verbose_name = "Тест на знание языка"
        verbose_name_plural = "Тесты на знание языка"

    @classmethod
    def create_test(cls, language, questions):
        test = cls.objects.create(language=language, questions=questions)
        return test

    def update_test(self, questions=None, language=None):
        if questions is not None:
            self.questions = questions
        if language is not None:
            self.language = language
        self.save()
        return self

    def delete_test(self):
        self.delete()

    def add_questions(self, new_questions):
        if not isinstance(self.questions, list):
            raise ValueError("Вопросы должны быть в формате списка")
        self.questions.extend(new_questions)
        self.save()


class Language(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "Легкий", "Легкий"
        MEDIUM = "Средний", "Средний"
        HARD = "Сложный", "Сложный"

    name = models.CharField(max_length=100, unique=True, verbose_name="Название языка")
    difficulty = models.CharField(
        max_length=10,
        choices=Difficulty.choices,
        default=Difficulty.MEDIUM,
        verbose_name="Сложность изучения"
    )
    description = models.TextField(blank=True, null=True, verbose_name="Описание")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Язык"
        verbose_name_plural = "Языки"


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class CustomUserManager(BaseUserManager):
    def create_user(self, login, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email обязателен')
        email = self.normalize_email(email)
        user = self.model(login=login, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, login, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(login, email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    login = models.CharField(max_length=255, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    role = models.ForeignKey('Role', on_delete=models.SET_NULL, null=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    last_login = models.DateTimeField(null=True, blank=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = ['email']

    def __str__(self):
        return self.name


class Course(models.Model):
    name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(db_index=True)
    language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='courses')
    is_deleted = models.BooleanField(default=False)
    proficiency_level = models.CharField(
        max_length=2,
        choices=ProficiencyLevel.choices,
        default=ProficiencyLevel.A1
    )

    def __str__(self):
        return self.name

    class Meta:
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['description']),
        ]


class Theory(models.Model):
    number = models.IntegerField()
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='theories')
    questions = models.JSONField()
    info = models.TextField()
    name = models.CharField(max_length=255, default="Урок")

    def __str__(self):
        return f"Theory {self.number} - {self.course.name}"


class Practise(models.Model):
    number = models.IntegerField()
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='practices')
    questions = models.JSONField()
    name = models.CharField(max_length=255, default="Урок")
    info = models.TextField(default=None)

    def __str__(self):
        return f"Practise {self.number} - {self.course.name}"


class UserCourse(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='users')
    priority = models.IntegerField()
    completed = models.BooleanField(default=False)
    begin_date = models.DateTimeField(auto_now_add=True, verbose_name="Дата начала прохождения")
    end_date = models.DateTimeField(auto_now_add=True, verbose_name="Дата конца прохождения")

    def __str__(self):
        return f"User {self.user.name} - Course {self.course.name} with priority {self.priority}"
