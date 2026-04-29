from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Category, Tag, Note, StudyPlan


class NoteInline(admin.StackedInline):
    model = Note
    extra = 0


class UserAdmin(BaseUserAdmin):
    inlines = [NoteInline]


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'created_at', 'note_count']
    list_filter = ['user', 'created_at']
    search_fields = ['name']
    date_hierarchy = 'created_at'

    def note_count(self, obj):
        return obj.note_count()
    note_count.short_description = '笔记数量'


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'color', 'note_count']
    list_filter = ['user']
    search_fields = ['name']

    def note_count(self, obj):
        return obj.note_count()
    note_count.short_description = '笔记数量'


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'category', 'is_shared', 'is_public', 'created_at', 'updated_at']
    list_filter = ['user', 'category', 'is_shared', 'is_public', 'format_type', 'created_at']
    search_fields = ['title', 'content', 'markdown_content']
    filter_horizontal = ['tags']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'updated_at', 'share_uuid']
    fieldsets = [
        ('基本信息', {'fields': ['title', 'user', 'category', 'tags']}),
        ('内容', {'fields': ['format_type', 'content', 'markdown_content']}),
        ('分享设置', {'fields': ['is_shared', 'is_public', 'share_uuid']}),
        ('时间戳', {'fields': ['created_at', 'updated_at']}),
    ]


@admin.register(StudyPlan)
class StudyPlanAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'status', 'priority', 'start_date', 'end_date', 'progress_percentage']
    list_filter = ['user', 'status', 'priority', 'start_date']
    search_fields = ['title', 'description']
    filter_horizontal = ['notes']
    date_hierarchy = 'start_date'
    readonly_fields = ['created_at', 'updated_at']

    def progress_percentage(self, obj):
        return f"{obj.progress_percentage()}%"
    progress_percentage.short_description = '完成进度'
