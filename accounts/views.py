from django.shortcuts import redirect, render
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.models import User
from django.views import View
from django.contrib import messages
from django.http import JsonResponse
from .forms import UserUpdateForm, PasswordChangeForm
from main.models import UserProfile


class LoginView(View):
    def post(self, request):
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

        if user is not None:
            login(request, user)
            if is_ajax:
                return JsonResponse({'success': True})
            messages.success(request, f'Добро пожаловать, {user.username}!')
            return redirect('main:home')
        else:
            if is_ajax:
                return JsonResponse({'success': False, 'error': 'Неверное имя пользователя или пароль'})
            messages.error(request, 'Неверное имя пользователя или пароль')
            return redirect(request.META.get('HTTP_REFERER', 'main:home'))


class RegisterView(View):
    def post(self, request):
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

        if len(username) < 3:
            if is_ajax:
                return JsonResponse({'success': False, 'error': 'Имя пользователя должно содержать минимум 3 символа'})
            messages.error(request, 'Имя пользователя должно содержать минимум 3 символа')
            return redirect(request.META.get('HTTP_REFERER', 'main:home'))

        if not email or '@' not in email:
            if is_ajax:
                return JsonResponse({'success': False, 'error': 'Введите корректный email'})
            messages.error(request, 'Введите корректный email')
            return redirect(request.META.get('HTTP_REFERER', 'main:home'))

        if len(password1) < 8:
            if is_ajax:
                return JsonResponse({'success': False, 'error': 'Пароль должен содержать минимум 8 символов'})
            messages.error(request, 'Пароль должен содержать минимум 8 символов')
            return redirect(request.META.get('HTTP_REFERER', 'main:home'))

        if password1 != password2:
            if is_ajax:
                return JsonResponse({'success': False, 'error': 'Пароли не совпадают'})
            messages.error(request, 'Пароли не совпадают')
            return redirect(request.META.get('HTTP_REFERER', 'main:home'))

        if User.objects.filter(username=username).exists():
            if is_ajax:
                return JsonResponse({'success': False, 'error': 'Пользователь с таким именем уже существует'})
            messages.error(request, 'Пользователь с таким именем уже существует')
            return redirect(request.META.get('HTTP_REFERER', 'main:home'))

        if User.objects.filter(email=email).exists():
            if is_ajax:
                return JsonResponse({'success': False, 'error': 'Пользователь с таким email уже используется'})
            messages.error(request, 'Пользователь с таким email уже используется')
            return redirect(request.META.get('HTTP_REFERER', 'main:home'))

        user = User.objects.create_user(username=username, email=email, password=password1)
        UserProfile.objects.create(user=user)
        login(request, user)

        if is_ajax:
            return JsonResponse({'success': True})
        messages.success(request, f'Добро пожаловать, {user.username}!')
        return redirect('main:home')


class LogoutView(View):
    def post(self, request):
        logout(request)
        messages.success(request, 'Вы вышли из аккаунта')
        return redirect('main:home')


class SettingsView(View):
    def get(self, request):
        if not request.user.is_authenticated:
            return redirect('main:home')

        if not hasattr(request.user, 'profile'):
            UserProfile.objects.create(user=request.user)

        user_form = UserUpdateForm(instance=request.user)
        password_form = PasswordChangeForm(request.user)

        return render(request, 'accounts/settings.html', {
            'user_form': user_form,
            'password_form': password_form,
        })

    def post(self, request):
        if not request.user.is_authenticated:
            return redirect('main:home')

        if 'avatar' in request.FILES:
            if not hasattr(request.user, 'profile'):
                UserProfile.objects.create(user=request.user)
            request.user.profile.avatar = request.FILES['avatar']
            request.user.profile.save()
            messages.success(request, 'Аватарка обновлена!')
            return redirect('accounts:settings')

        if 'update_profile' in request.POST:
            new_username = request.POST.get('username', '').strip()
            new_email = request.POST.get('email', '').strip()

            if new_username:
                if User.objects.filter(username=new_username).exclude(pk=request.user.pk).exists():
                    messages.error(request, 'Пользователь с таким именем уже существует')
                else:
                    request.user.username = new_username
                    request.user.email = new_email
                    request.user.save()
                    messages.success(request, 'Профиль обновлён!')
                    return redirect('accounts:settings')
            else:
                messages.error(request, 'Имя пользователя не может быть пустым')

            user_form = UserUpdateForm(instance=request.user)
            password_form = PasswordChangeForm(request.user)

        elif 'change_password' in request.POST:
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Пароль изменён!')
                return redirect('accounts:settings')
            else:
                for field, errors in password_form.errors.items():
                    for error in errors:
                        messages.error(request, f'{error}')
            user_form = UserUpdateForm(instance=request.user)

        else:
            user_form = UserUpdateForm(instance=request.user)
            password_form = PasswordChangeForm(request.user)

        return render(request, 'accounts/settings.html', {
            'user_form': user_form,
            'password_form': password_form,
        })
