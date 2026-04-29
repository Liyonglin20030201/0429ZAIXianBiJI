import uuid
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.contrib.auth.models import User
from .forms import (
    UserRegisterForm, NoteForm, CategoryForm, TagForm,
    StudyPlanForm, StudyProgressForm, SearchForm,
    NoteShareForm, ShareAccessForm, PasswordResetRequestForm,
    PasswordResetConfirmForm, EmailAuthenticationForm
)
from .models import Note, Category, Tag, StudyPlan, UserProfile, NoteShare


def send_verification_email(user, request):
    profile, created = UserProfile.objects.get_or_create(user=user)
    if not profile.is_verification_token_valid():
        profile.email_verification_token = uuid.uuid4()
        profile.verification_token_expires_at = timezone.now() + timezone.timedelta(hours=24)
        profile.save()
    
    verification_url = request.build_absolute_uri(
        reverse('notes:verify_email', kwargs={'token': profile.email_verification_token})
    )
    
    subject = '激活您的在线学习笔记账户'
    message = f'''
    您好 {user.username},

    欢迎注册在线学习笔记系统！

    请点击以下链接激活您的账户：
    {verification_url}

    此链接将在24小时后过期。

    如果您没有注册此账户，请忽略此邮件。

    此致,
    在线学习笔记系统
    '''
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=True,
    )


def send_password_reset_email(user, request):
    profile, created = UserProfile.objects.get_or_create(user=user)
    token = profile.generate_password_reset_token()
    
    reset_url = request.build_absolute_uri(
        reverse('notes:password_reset_confirm', kwargs={'token': token})
    )
    
    subject = '重置您的在线学习笔记密码'
    message = f'''
    您好 {user.username},

    您请求重置在线学习笔记系统的密码。

    请点击以下链接重置您的密码：
    {reset_url}

    此链接将在1小时后过期。

    如果您没有请求重置密码，请忽略此邮件。

    此致,
    在线学习笔记系统
    '''
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=True,
    )


def custom_login(request):
    if request.user.is_authenticated:
        return redirect('notes:dashboard')
    
    if request.method == 'POST':
        form = EmailAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            try:
                profile = UserProfile.objects.get(user=user)
                if not profile.is_email_verified:
                    messages.warning(request, '您的邮箱尚未验证，请先验证邮箱后登录。')
                    return render(request, 'registration/login.html', {'form': form})
            except UserProfile.DoesNotExist:
                UserProfile.objects.create(user=user, is_email_verified=True)
            
            login(request, user)
            messages.success(request, f'欢迎回来，{user.username}！')
            next_url = request.GET.get('next', 'notes:dashboard')
            return redirect(next_url)
    else:
        form = EmailAuthenticationForm()
    
    return render(request, 'registration/login.html', {'form': form})


def register(request):
    if request.user.is_authenticated:
        return redirect('notes:dashboard')
    
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.is_active = False
            user.save()
            
            profile = UserProfile.objects.create(user=user)
            
            send_verification_email(user, request)
            
            messages.success(
                request, 
                f'账户创建成功！验证邮件已发送至 {user.email}，请查收并激活账户。'
            )
            return redirect('login')
    else:
        form = UserRegisterForm()
    
    return render(request, 'registration/register.html', {'form': form})


def verify_email(request, token):
    try:
        profile = UserProfile.objects.get(email_verification_token=token)
    except UserProfile.DoesNotExist:
        messages.error(request, '无效的验证链接。')
        return redirect('login')
    
    if not profile.is_verification_token_valid():
        if request.method == 'POST':
            send_verification_email(profile.user, request)
            messages.success(request, '新的验证邮件已发送，请查收。')
            return redirect('login')
        
        return render(request, 'registration/verification_expired.html', {'user': profile.user})
    
    profile.is_email_verified = True
    profile.email_verification_token = None
    profile.verification_token_expires_at = None
    profile.user.is_active = True
    profile.user.save()
    profile.save()
    
    messages.success(request, '邮箱验证成功！您现在可以登录了。')
    return redirect('login')


def password_reset_request(request):
    if request.user.is_authenticated:
        return redirect('notes:dashboard')
    
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                send_password_reset_email(user, request)
                messages.success(
                    request, 
                    '密码重置邮件已发送到您的邮箱，请查收。'
                )
                return redirect('login')
            except User.DoesNotExist:
                messages.error(request, '该邮箱未注册。')
    else:
        form = PasswordResetRequestForm()
    
    return render(request, 'registration/password_reset.html', {'form': form})


def password_reset_confirm(request, token):
    try:
        profile = UserProfile.objects.get(password_reset_token=token)
    except UserProfile.DoesNotExist:
        messages.error(request, '无效的密码重置链接。')
        return redirect('login')
    
    if not profile.is_reset_token_valid():
        messages.error(request, '密码重置链接已过期，请重新请求。')
        return redirect('notes:password_reset_request')
    
    if request.method == 'POST':
        form = PasswordResetConfirmForm(profile.user, request.POST)
        if form.is_valid():
            form.save()
            profile.password_reset_token = None
            profile.reset_token_expires_at = None
            profile.save()
            messages.success(request, '密码重置成功！您现在可以使用新密码登录。')
            return redirect('login')
    else:
        form = PasswordResetConfirmForm(profile.user)
    
    return render(request, 'registration/password_reset_confirm.html', {'form': form, 'token': token})


def resend_verification(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            try:
                profile = UserProfile.objects.get(user=user)
                if profile.is_email_verified:
                    messages.info(request, '该邮箱已验证，请直接登录。')
                    return redirect('login')
            except UserProfile.DoesNotExist:
                profile = UserProfile.objects.create(user=user)
            
            send_verification_email(user, request)
            messages.success(request, '验证邮件已重新发送，请查收。')
            return redirect('login')
        except User.DoesNotExist:
            messages.error(request, '未找到该邮箱对应的账户。')
    
    return render(request, 'registration/resend_verification.html')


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
    
    try:
        share_info = note.share_info
    except NoteShare.DoesNotExist:
        share_info = None
    
    if share_info and share_info.is_expired():
        messages.error(request, '该分享链接已过期。')
        return redirect('login')
    
    if share_info and share_info.share_password:
        if 'share_accessed_' + str(note.id) not in request.session:
            if request.method == 'POST':
                form = ShareAccessForm(request.POST)
                if form.is_valid():
                    password = form.cleaned_data.get('password')
                    if share_info.check_password(password):
                        request.session['share_accessed_' + str(note.id)] = True
                        share_info.increment_access()
                    else:
                        messages.error(request, '密码错误，请重试。')
            else:
                form = ShareAccessForm()
            
            if 'share_accessed_' + str(note.id) not in request.session:
                return render(request, 'notes/note_share_access.html', {'form': form, 'note': note})
        else:
            share_info.increment_access()
    
    if not note.is_public and request.user != note.user:
        if 'share_accessed_' + str(note.id) not in request.session:
            if not share_info or not share_info.share_password:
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
    
    try:
        share_info = note.share_info
    except NoteShare.DoesNotExist:
        share_info = None
    
    if request.method == 'POST':
        if share_info:
            form = NoteShareForm(request.POST, instance=share_info)
        else:
            form = NoteShareForm(request.POST)
        
        if form.is_valid():
            share_info = form.save(commit=False)
            share_info.note = note
            share_info.save()
            
            note.is_shared = True
            note.save()
            
            messages.success(request, '分享设置已保存！')
            return redirect('notes:note_share', pk=note.pk)
    else:
        if share_info:
            form = NoteShareForm(instance=share_info)
        else:
            form = NoteShareForm()
    
    share_link = request.build_absolute_uri(
        reverse('notes:note_shared', kwargs={'share_uuid': note.share_uuid})
    )
    
    context = {
        'note': note,
        'form': form,
        'share_link': share_link,
        'share_info': share_info,
    }
    return render(request, 'notes/note_share.html', context)


@login_required
def category_list(request):
    user = request.user
    categories = Category.objects.filter(user=user)
    
    create_form = CategoryForm()
    edit_forms = {}
    
    if request.method == 'POST':
        if 'create_category' in request.POST:
            create_form = CategoryForm(request.POST)
            if create_form.is_valid():
                category = create_form.save(commit=False)
                category.user = user
                category.save()
                messages.success(request, '分类创建成功！')
                return redirect('notes:category_list')
            else:
                messages.error(request, '创建分类失败，请检查输入。')
        elif 'edit_category' in request.POST:
            category_id = request.POST.get('category_id')
            category = get_object_or_404(Category, pk=category_id, user=user)
            edit_form = CategoryForm(request.POST, instance=category)
            if edit_form.is_valid():
                edit_form.save()
                messages.success(request, '分类更新成功！')
                return redirect('notes:category_list')
            else:
                edit_forms[category_id] = edit_form
                messages.error(request, '更新分类失败，请检查输入。')
    
    for category in categories:
        if category.id not in edit_forms:
            edit_forms[category.id] = CategoryForm(instance=category)
    
    context = {
        'categories': categories,
        'create_form': create_form,
        'edit_forms': edit_forms,
    }
    return render(request, 'notes/category_list.html', context)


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
    
    create_form = TagForm()
    edit_forms = {}
    
    if request.method == 'POST':
        if 'create_tag' in request.POST:
            create_form = TagForm(request.POST)
            if create_form.is_valid():
                tag = create_form.save(commit=False)
                tag.user = user
                tag.save()
                messages.success(request, '标签创建成功！')
                return redirect('notes:tag_list')
            else:
                messages.error(request, '创建标签失败，请检查输入。')
        elif 'edit_tag' in request.POST:
            tag_id = request.POST.get('tag_id')
            tag = get_object_or_404(Tag, pk=tag_id, user=user)
            edit_form = TagForm(request.POST, instance=tag)
            if edit_form.is_valid():
                edit_form.save()
                messages.success(request, '标签更新成功！')
                return redirect('notes:tag_list')
            else:
                edit_forms[tag_id] = edit_form
                messages.error(request, '更新标签失败，请检查输入。')
    
    for tag in tags:
        if tag.id not in edit_forms:
            edit_forms[tag.id] = TagForm(instance=tag)
    
    context = {
        'tags': tags,
        'create_form': create_form,
        'edit_forms': edit_forms,
    }
    return render(request, 'notes/tag_list.html', context)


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
    
    create_form = StudyPlanForm(user=user)
    edit_forms = {}
    
    if request.method == 'POST':
        if 'create_plan' in request.POST:
            create_form = StudyPlanForm(request.POST, user=user)
            if create_form.is_valid():
                plan = create_form.save(commit=False)
                plan.user = user
                plan.save()
                create_form.save_m2m()
                messages.success(request, '学习计划创建成功！')
                return redirect('notes:study_plan_list')
            else:
                messages.error(request, '创建学习计划失败，请检查输入。')
        elif 'edit_plan' in request.POST:
            plan_id = request.POST.get('plan_id')
            plan = get_object_or_404(StudyPlan, pk=plan_id, user=user)
            edit_form = StudyPlanForm(request.POST, instance=plan, user=user)
            if edit_form.is_valid():
                edit_form.save()
                messages.success(request, '学习计划更新成功！')
                return redirect('notes:study_plan_list')
            else:
                edit_forms[plan_id] = edit_form
                messages.error(request, '更新学习计划失败，请检查输入。')
    
    for plan in plans:
        if plan.id not in edit_forms:
            edit_forms[plan.id] = StudyPlanForm(instance=plan, user=user)
    
    context = {
        'plans': plans,
        'create_form': create_form,
        'edit_forms': edit_forms,
    }
    return render(request, 'notes/study_plan_list.html', context)


@login_required
def study_plan_detail(request, pk):
    plan = get_object_or_404(StudyPlan, pk=pk, user=request.user)
    progress_form = StudyProgressForm(instance=plan)
    
    if request.method == 'POST':
        if 'update_progress' in request.POST:
            progress_form = StudyProgressForm(request.POST, instance=plan)
            if progress_form.is_valid():
                progress_form.save()
                messages.success(request, '学习进度更新成功！')
                return redirect('notes:study_plan_detail', pk=plan.pk)
        elif 'edit_plan' in request.POST:
            form = StudyPlanForm(request.POST, instance=plan, user=request.user)
            if form.is_valid():
                form.save()
                messages.success(request, '学习计划更新成功！')
                return redirect('notes:study_plan_detail', pk=plan.pk)
    
    edit_form = StudyPlanForm(instance=plan, user=request.user)
    
    context = {
        'plan': plan,
        'progress_form': progress_form,
        'edit_form': edit_form,
    }
    return render(request, 'notes/study_plan_detail.html', context)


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
