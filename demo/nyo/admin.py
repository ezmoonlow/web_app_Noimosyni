from django.contrib import admin
from .models import *

class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1

class ProblemInline(admin.TabularInline):
    model = Problem
    extra = 1

class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 1

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['title', 'description']
    inlines = [LessonInline]

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'order', 'created_at']
    list_filter = ['course', 'created_at']
    search_fields = ['title', 'content']
    inlines = [ProblemInline]

@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ['title', 'lesson', 'difficulty', 'max_score', 'created_at']
    list_filter = ['difficulty', 'lesson__course', 'created_at']
    search_fields = ['title', 'description']
    inlines = [TestCaseInline]

@admin.register(Solution)
class SolutionAdmin(admin.ModelAdmin):
    list_display = ['author', 'problem', 'status', 'score', 'created_at']
    list_filter = ['status', 'created_at', 'problem__lesson__course']
    search_fields = ['author__username', 'problem__title']
    readonly_fields = ['created_at', 'checked_at']

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['author', 'problem', 'created_at']
    list_filter = ['created_at']
    search_fields = ['author__username', 'problem__title']

@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    list_display = ['problem', 'is_visible', 'order']
    list_filter = ['is_visible', 'problem']

@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ['student', 'problem', 'score', 'graded_by', 'graded_at']
    list_filter = ['graded_at', 'problem__lesson__course']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'bio']
    search_fields = ['user__username']