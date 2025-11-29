from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.db.models import Q, Avg, Count
from .models import Course, Lesson, Problem, Solution, Comment, Grade, UserProfile, TestCase
from .forms import SolutionForm, CommentForm, CustomUserCreationForm, UserProfileForm
import subprocess
import os
from django.conf import settings
import tempfile


def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user)
            login(request, user)
            return redirect('profile')
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
def profile(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)

    # Статистика пользователя
    solutions = Solution.objects.filter(author=request.user)
    total_solutions = solutions.count()
    correct_solutions = solutions.filter(status='correct').count()
    average_score = solutions.aggregate(avg_score=Avg('score'))['avg_score'] or 0

    context = {
        'profile': profile,
        'form': form,
        'total_solutions': total_solutions,
        'correct_solutions': correct_solutions,
        'average_score': round(average_score, 2),
    }
    return render(request, 'profile.html', context)


@login_required
def courses(request):
    courses_list = Course.objects.filter(is_active=True)
    return render(request, 'courses.html', {'courses': courses_list})


@login_required
def course_lessons(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    lessons = course.lesson_set.all().order_by('order')

    # Пагинация
    paginator = Paginator(lessons, 5)  # 5 уроков на страницу
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'lessons.html', {
        'course': course,
        'page_obj': page_obj
    })


@login_required
def lesson_problems(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    problems = lesson.problem_set.all()

    # Пагинация
    paginator = Paginator(problems, 10)  # 10 задач на страницу
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'problems.html', {
        'lesson': lesson,
        'page_obj': page_obj
    })


@login_required
def problem_detail(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    solutions = problem.solution_set.filter(author=request.user)
    comments = problem.comment_set.all()
    test_cases = problem.testcase_set.filter(is_visible=True)

    # Получаем лучшую оценку пользователя
    best_solution = solutions.filter(status='correct').order_by('-score').first()

    if request.method == 'POST':
        if 'solution' in request.POST:
            solution_form = SolutionForm(request.POST, request.FILES)
            if solution_form.is_valid():
                solution = solution_form.save(commit=False)
                solution.problem = problem
                solution.author = request.user
                solution.save()

                # Автоматическая проверка решения
                check_solution(solution)
                return redirect('problem_detail', problem_id=problem.id)

        elif 'comment' in request.POST:
            comment_form = CommentForm(request.POST, request.FILES)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.problem = problem
                comment.author = request.user
                comment.save()
                return redirect('problem_detail', problem_id=problem.id)
    else:
        solution_form = SolutionForm()
        comment_form = CommentForm()

    return render(request, 'problem_detail.html', {
        'problem': problem,
        'solutions': solutions,
        'comments': comments,
        'test_cases': test_cases,
        'solution_form': solution_form,
        'comment_form': comment_form,
        'best_solution': best_solution,
    })


def check_solution(solution):
    """Автоматическая проверка решения"""
    try:
        # Для простоты будем проверять только текстовые решения
        if not solution.code:
            solution.status = 'error'
            solution.feedback = "Решение не содержит код"
            solution.save()
            return

        # Получаем тесты для задачи
        test_cases = TestCase.objects.filter(problem=solution.problem)
        passed_tests = 0
        total_tests = test_cases.count()

        feedback = []

        for i, test_case in enumerate(test_cases, 1):
            try:
                # Создаем временный файл с кодом
                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                    f.write(solution.code)
                    f.write(f"\n\n# Тест\ninput_data = '''{test_case.input_data}'''\n")
                    f.write("print('TEST_OUTPUT_START')\n")
                    f.write("exec(input_data)\n")
                    f.write("print('TEST_OUTPUT_END')\n")
                    temp_file = f.name

                # Запускаем код
                result = subprocess.run(
                    ['python', temp_file],
                    capture_output=True,
                    text=True,
                    timeout=solution.problem.time_limit
                )

                # Очищаем временный файл
                os.unlink(temp_file)

                if result.returncode == 0:
                    # Извлекаем вывод между маркерами
                    output = result.stdout
                    start_idx = output.find('TEST_OUTPUT_START') + len('TEST_OUTPUT_START')
                    end_idx = output.find('TEST_OUTPUT_END')

                    if start_idx != -1 and end_idx != -1:
                        actual_output = output[start_idx:end_idx].strip()
                        if actual_output == test_case.expected_output.strip():
                            passed_tests += 1
                            feedback.append(f"Тест {i}: ✅ Пройден")
                        else:
                            feedback.append(
                                f"Тест {i}: ❌ Не пройден. Ожидалось: {test_case.expected_output}, Получено: {actual_output}")
                    else:
                        feedback.append(f"Тест {i}: ❌ Ошибка формата вывода")
                else:
                    feedback.append(f"Тест {i}: ❌ Ошибка выполнения: {result.stderr}")

            except subprocess.TimeoutExpired:
                feedback.append(f"Тест {i}: ⏰ Превышено время выполнения")
            except Exception as e:
                feedback.append(f"Тест {i}: ❌ Ошибка: {str(e)}")

        # Вычисляем оценку
        if total_tests > 0:
            score = int((passed_tests / total_tests) * solution.problem.max_score)
        else:
            score = 0

        solution.score = score
        solution.feedback = "\n".join(feedback)
        solution.status = 'correct' if passed_tests == total_tests else 'incorrect'

    except Exception as e:
        solution.status = 'error'
        solution.feedback = f"Ошибка при проверке: {str(e)}"

    solution.save()


@login_required
def solution_history(request, problem_id):
    problem = get_object_or_404(Problem, id=problem_id)
    solutions = Solution.objects.filter(problem=problem, author=request.user).order_by('-created_at')

    paginator = Paginator(solutions, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'solution_history.html', {
        'problem': problem,
        'page_obj': page_obj
    })


@login_required
def leaderboard(request, course_id=None):
    if course_id:
        course = get_object_or_404(Course, id=course_id)
        problems = Problem.objects.filter(lesson__course=course)
        title = f"Рейтинг - {course.title}"
    else:
        problems = Problem.objects.all()
        title = "Общий рейтинг"

    # Получаем топ пользователей по среднему баллу
    leaders = User.objects.annotate(
        avg_score=Avg('solution__score'),
        solutions_count=Count('solution')
    ).filter(
        solutions_count__gt=0,
        avg_score__isnull=False
    ).order_by('-avg_score')[:20]

    return render(request, 'leaderboard.html', {
        'leaders': leaders,
        'title': title
    })