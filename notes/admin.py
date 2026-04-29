from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Category, Tag, Note, StudyPlan, UserProfile, NoteShare


class NoteInline(admin.StackedInline):
    model = Note
    extra = 0


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    readonly_fields = ['created_at', 'updated_at']


class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline, NoteInline]
    list_display = ['username', 'email', 'is_active', 'is_staff', 'is_superuser']
    list_filter = ['is_active', 'is_staff', 'is_superuser']


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'is_email_verified', 'created_at', 'updated_at']
    list_filter = ['is_email_verified', 'created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at', 'email_verification_token', 'password_reset_token']
    fieldsets = [
        ('用户信息', {'fields': ['user']}),
        ('验证状态', {'fields': ['is_email_verified']}),
        ('令牌信息', {'fields': ['email_verification_token', 'verification_token_expires_at', 'password_reset_token', 'reset_token_expires_at']}),
        ('时间戳', {'fields': ['created_at', 'updated_at']}),
    ]


@admin.register(NoteShare)
class NoteShareAdmin(admin.ModelAdmin):
    list_display = ['note', 'has_password', 'expires_at', 'is_expired', 'access_count', 'created_at']
    list_filter = ['created_at', 'expires_at']
    search_fields = ['note__title', 'note__user__username']
    readonly_fields = ['created_at', 'access_count']
    fieldsets = [
        ('笔记信息', {'fields': ['note']}),
        ('分享设置', {'fields': ['share_password', 'expires_at']}),
        ('访问统计', {'fields': ['access_count', 'created_at']}),
    ]

    def has_password(self, obj):
        return bool(obj.share_password)
    has_password.boolean = True
    has_password.short_description = '有密码'

    def is_expired(self, obj):
        return obj.is_expired()
    is_expired.boolean = True
    is_expired.short_description = '已过期'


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
