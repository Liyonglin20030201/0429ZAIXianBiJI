from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from .forms import (
    UserRegisterForm, NoteForm, CategoryForm, TagForm,
    StudyPlanForm, StudyProgressForm, SearchForm
)
from .models import Note, Category, Tag, StudyPlan


def register(request):
    if request.user.is_authenticated:
        return redirect('notes:dashboard')
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'账户创建成功！欢迎 {username}，您现在可以登录了。')
            return redirect('login')
    else:
        form = UserRegisterForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
def dashboard(request):
    user = request.user
    recent_notes = Note.objects.filter(user=user)[:5]
    total_notes = Note.objects.filter(user=user).count()
    total_categories = Category.objects.filter(user=user).count()
    total_tags = Tag.objects.filter(user=user).count()
    active_plans = StudyPlan.objects.filter(user=user, status='pending')
    
    context = {
        'recent_notes': recent_notes,
        'total_notes': total_notes,
        'total_categories': total_categories,
        'total_tags': total_tags,
        'active_plans': active_plans,
    }
    return render(request, 'notes/dashboard.html', context)


@login_required
def note_list(request):
    user = request.user
    notes = Note.objects.filter(user=user)
    form = SearchForm(request.GET or None, user=user)
    
    if form.is_valid():
        q = form.cleaned_data.get('q')
        category = form.cleaned_data.get('category')
        tag = form.cleaned_data.get('tag')
        date_from = form.cleaned_data.get('date_from')
        date_to = form.cleaned_data.get('date_to')
        
        if q:
            notes = notes.filter(
                Q(title__icontains=q) |
                Q(content__icontains=q) |
                Q(markdown_content__icontains=q) |
                Q(tags__name__icontains=q)
            ).distinct()
        
        if category:
            notes = notes.filter(category=category)
        
        if tag:
            notes = notes.filter(tags=tag)
        
        if date_from:
            notes = notes.filter(created_at__date__gte=date_from)
        
        if date_to:
            notes = notes.filter(created_at__date__lte=date_to)
    
    notes = notes.order_by('-updated_at')
    categories = Category.objects.filter(user=user)
    tags = Tag.objects.filter(user=user)
    
    context = {
        'notes': notes,
        'form': form,
        'categories': categories,
        'tags': tags,
    }
    return render(request, 'notes/note_list.html', context)


@login_required
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    context = {'note': note}
    return render(request, 'notes/note_detail.html', context)


def note_shared(request, share_uuid):
    note = get_object_or_404(Note, share_uuid=share_uuid, is_shared=True)
    if not note.is_public and request.user != note.user:
        messages.warning(request, '该笔记未公开或您没有访问权限。')
        return redirect('login')
    context = {'note': note}
    return render(request, 'notes/note_shared.html', context)


@login_required
def note_create(request):
    if request.method == 'POST':
        form = NoteForm(request.POST, user=request.user)
        if form.is_valid():
            note = form.save(commit=False)
            note.user = request.user
            note.save()
            form.save_m2m()
            messages.success(request, '笔记创建成功！')
            return redirect('notes:note_detail', pk=note.pk)
    else:
        form = NoteForm(user=request.user)
    context = {'form': form}
    return render(request, 'notes/note_form.html', context)


@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    if request.method == 'POST':
        form = NoteForm(request.POST, instance=note, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, '笔记更新成功！')
            return redirect('notes:note_detail', pk=note.pk)
    else:
        form = NoteForm(instance=note, user=request.user)
    context = {'form': form, 'note': note}
    return render(request, 'notes/note_form.html', context)


@login_required
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    if request.method == 'POST':
        note.delete()
        messages.success(request, '笔记已删除。')
        return redirect('notes:note_list')
    context = {'note': note}
    return render(request, 'notes/note_confirm_delete.html', context)


@login_required
def note_share(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    note.is_shared = True
    note.save()
    share_link = request.build_absolute_uri(
        reverse('notes:note_shared', kwargs={'share_uuid': note.share_uuid})
    )
    context = {
        'note': note,
        'share_link': share_link,
    }
    return render(request, 'notes/note_share.html', context)


@login_required
def category_list(request):
    user = request.user
    categories = Category.objects.filter(user=user)
    form = CategoryForm()
    context = {'categories': categories, 'form': form}
    return render(request, 'notes/category_list.html', context)


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            category.save()
            messages.success(request, '分类创建成功！')
            return redirect('notes:category_list')
    return redirect('notes:category_list')


@login_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, '分类更新成功！')
            return redirect('notes:category_list')
    return redirect('notes:category_list')


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        category.delete()
        messages.success(request, '分类已删除。')
        return redirect('notes:category_list')
    return redirect('notes:category_list')


@login_required
def tag_list(request):
    user = request.user
    tags = Tag.objects.filter(user=user)
    form = TagForm()
    context = {'tags': tags, 'form': form}
    return render(request, 'notes/tag_list.html', context)


@login_required
def tag_create(request):
    if request.method == 'POST':
        form = TagForm(request.POST)
        if form.is_valid():
            tag = form.save(commit=False)
            tag.user = request.user
            tag.save()
            messages.success(request, '标签创建成功！')
            return redirect('notes:tag_list')
    return redirect('notes:tag_list')


@login_required
def tag_edit(request, pk):
    tag = get_object_or_404(Tag, pk=pk, user=request.user)
    if request.method == 'POST':
        form = TagForm(request.POST, instance=tag)
        if form.is_valid():
            form.save()
            messages.success(request, '标签更新成功！')
            return redirect('notes:tag_list')
    return redirect('notes:tag_list')


@login_required
def tag_delete(request, pk):
    tag = get_object_or_404(Tag, pk=pk, user=request.user)
    if request.method == 'POST':
        tag.delete()
        messages.success(request, '标签已删除。')
        return redirect('notes:tag_list')
    return redirect('notes:tag_list')


@login_required
def study_plan_list(request):
    user = request.user
    plans = StudyPlan.objects.filter(user=user)
    form = StudyPlanForm(user=user)
    context = {'plans': plans, 'form': form}
    return render(request, 'notes/study_plan_list.html', context)


@login_required
def study_plan_detail(request, pk):
    plan = get_object_or_404(StudyPlan, pk=pk, user=request.user)
    progress_form = StudyProgressForm(instance=plan)
    context = {'plan': plan, 'progress_form': progress_form}
    return render(request, 'notes/study_plan_detail.html', context)


@login_required
def study_plan_create(request):
    if request.method == 'POST':
        form = StudyPlanForm(request.POST, user=request.user)
        if form.is_valid():
            plan = form.save(commit=False)
            plan.user = request.user
            plan.save()
            form.save_m2m()
            messages.success(request, '学习计划创建成功！')
            return redirect('notes:study_plan_list')
    return redirect('notes:study_plan_list')


@login_required
def study_plan_edit(request, pk):
    plan = get_object_or_404(StudyPlan, pk=pk, user=request.user)
    if request.method == 'POST':
        form = StudyPlanForm(request.POST, instance=plan, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, '学习计划更新成功！')
            return redirect('notes:study_plan_detail', pk=plan.pk)
    return redirect('notes:study_plan_detail', pk=plan.pk)


@login_required
def study_plan_delete(request, pk):
    plan = get_object_or_404(StudyPlan, pk=pk, user=request.user)
    if request.method == 'POST':
        plan.delete()
        messages.success(request, '学习计划已删除。')
        return redirect('notes:study_plan_list')
    return redirect('notes:study_plan_list')


@login_required
def study_plan_update_progress(request, pk):
    plan = get_object_or_404(StudyPlan, pk=pk, user=request.user)
    if request.method == 'POST':
        form = StudyProgressForm(request.POST, instance=plan)
        if form.is_valid():
            form.save()
            messages.success(request, '学习进度更新成功！')
            return redirect('notes:study_plan_detail', pk=plan.pk)
    return redirect('notes:study_plan_detail', pk=plan.pk)


@login_required
def search_notes(request):
    return note_list(request)
