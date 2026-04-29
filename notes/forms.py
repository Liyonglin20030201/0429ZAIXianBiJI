from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Note, Category, Tag, StudyPlan
from ckeditor.widgets import CKEditorWidget


class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(label='邮箱', required=True,
                             widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'username': '用户名',
            'password1': '密码',
            'password2': '确认密码',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(label='用户名', widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(label='密码', widget=forms.PasswordInput(attrs={'class': 'form-control'}))


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['title', 'format_type', 'content', 'markdown_content', 'category', 'tags', 'is_shared', 'is_public']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入笔记标题'}),
            'format_type': forms.Select(attrs={'class': 'form-select'}),
            'content': CKEditorWidget(attrs={'class': 'form-control'}),
            'markdown_content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 20,
                'placeholder': '在此输入Markdown格式的内容...',
                'data-toggle': 'markdown'
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'tags': forms.SelectMultiple(attrs={'class': 'form-select', 'multiple': 'multiple'}),
            'is_shared': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'title': '标题',
            'format_type': '内容格式',
            'content': '内容',
            'markdown_content': 'Markdown内容',
            'category': '分类',
            'tags': '标签',
            'is_shared': '分享笔记',
            'is_public': '设为公开',
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['category'].queryset = Category.objects.filter(user=user)
            self.fields['tags'].queryset = Tag.objects.filter(user=user)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入分类名称'}),
        }
        labels = {
            'name': '分类名称',
        }


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ['name', 'color']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入标签名称'}),
            'color': forms.TextInput(attrs={'class': 'form-control form-control-color', 'type': 'color'}),
        }
        labels = {
            'name': '标签名称',
            'color': '标签颜色',
        }


class StudyPlanForm(forms.ModelForm):
    class Meta:
        model = StudyPlan
        fields = ['title', 'description', 'notes', 'start_date', 'end_date', 'priority', 'status', 'target_hours']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入计划标题'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': '请输入计划描述'}),
            'notes': forms.SelectMultiple(attrs={'class': 'form-select', 'multiple': 'multiple'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'target_hours': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
        labels = {
            'title': '计划标题',
            'description': '计划描述',
            'notes': '关联笔记',
            'start_date': '开始日期',
            'end_date': '结束日期',
            'priority': '优先级',
            'status': '状态',
            'target_hours': '目标学习小时数',
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['notes'].queryset = Note.objects.filter(user=user)


class StudyProgressForm(forms.ModelForm):
    class Meta:
        model = StudyPlan
        fields = ['completed_hours']
        widgets = {
            'completed_hours': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
        labels = {
            'completed_hours': '已完成学习小时数',
        }


class SearchForm(forms.Form):
    q = forms.CharField(label='搜索关键词', required=False,
                        widget=forms.TextInput(attrs={
                            'class': 'form-control',
                            'placeholder': '搜索笔记标题、内容或标签...',
                            'aria-label': 'Search'
                        }))
    category = forms.ModelChoiceField(label='分类', queryset=Category.objects.none(), required=False,
                                       widget=forms.Select(attrs={'class': 'form-select'}))
    tag = forms.ModelChoiceField(label='标签', queryset=Tag.objects.none(), required=False,
                                 widget=forms.Select(attrs={'class': 'form-select'}))
    date_from = forms.DateField(label='从', required=False,
                                widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))
    date_to = forms.DateField(label='至', required=False,
                              widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['category'].queryset = Category.objects.filter(user=user)
            self.fields['tag'].queryset = Tag.objects.filter(user=user)
