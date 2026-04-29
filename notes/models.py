import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from ckeditor.fields import RichTextField


class Category(models.Model):
    name = models.CharField('分类名称', max_length=100)
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='所属用户')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '分类'
        verbose_name_plural = verbose_name
        ordering = ['name']
        unique_together = ['user', 'name']

    def __str__(self):
        return self.name

    def note_count(self):
        return self.notes.count()


class Tag(models.Model):
    name = models.CharField('标签名称', max_length=50)
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='所属用户')
    color = models.CharField('标签颜色', max_length=7, default='#007bff')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '标签'
        verbose_name_plural = verbose_name
        ordering = ['name']
        unique_together = ['user', 'name']

    def __str__(self):
        return self.name

    def note_count(self):
        return self.notes.count()


class Note(models.Model):
    FORMAT_CHOICES = [
        ('rich', '富文本'),
        ('markdown', 'Markdown'),
    ]

    title = models.CharField('标题', max_length=200)
    content = RichTextField('内容', blank=True, null=True)
    markdown_content = models.TextField('Markdown内容', blank=True, null=True)
    format_type = models.CharField('内容格式', max_length=20, choices=FORMAT_CHOICES, default='rich')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='notes', verbose_name='分类')
    tags = models.ManyToManyField(Tag, blank=True, related_name='notes', verbose_name='标签')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='作者')
    is_shared = models.BooleanField('是否分享', default=False)
    share_uuid = models.UUIDField('分享唯一标识', default=uuid.uuid4, editable=False, unique=True, null=True)
    is_public = models.BooleanField('是否公开', default=False)
    created_at = models.DateTimeField('创建时间', default=timezone.now)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '笔记'
        verbose_name_plural = verbose_name
        ordering = ['-updated_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.is_shared and not self.share_uuid:
            self.share_uuid = uuid.uuid4()
        super().save(*args, **kwargs)


class StudyPlan(models.Model):
    PRIORITY_CHOICES = [
        ('low', '低'),
        ('medium', '中'),
        ('high', '高'),
    ]

    STATUS_CHOICES = [
        ('pending', '进行中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    ]

    title = models.CharField('计划标题', max_length=200)
    description = models.TextField('计划描述', blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='所属用户')
    notes = models.ManyToManyField(Note, blank=True, related_name='study_plans', verbose_name='关联笔记')
    start_date = models.DateField('开始日期', default=timezone.now)
    end_date = models.DateField('结束日期', null=True, blank=True)
    priority = models.CharField('优先级', max_length=20, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='pending')
    target_hours = models.IntegerField('目标学习小时数', default=0)
    completed_hours = models.IntegerField('已完成学习小时数', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '学习计划'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def progress_percentage(self):
        if self.target_hours == 0:
            return 0
        return min(100, int((self.completed_hours / self.target_hours) * 100))
