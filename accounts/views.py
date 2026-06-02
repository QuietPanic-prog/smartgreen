from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import FormView, UpdateView

from .forms import LoginForm, RegisterForm, ProfileForm
from .models import CustomUser


class LoginView(auth_views.LoginView):
    """Представление для входа в систему."""

    template_name = 'accounts/login.html'
    form_class = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('greenhouse:dashboard')


class RegisterView(FormView):
    """Представление для регистрации нового пользователя."""

    template_name = 'accounts/register.html'
    form_class = RegisterForm
    success_url = reverse_lazy('greenhouse:dashboard')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.success_url)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return super().form_valid(form)


class ProfileView(LoginRequiredMixin, UpdateView):
    """Представление для редактирования профиля пользователя."""

    model = CustomUser
    form_class = ProfileForm
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self, queryset=None):
        return self.request.user


class LogoutView(auth_views.LogoutView):
    """Представление для выхода из системы."""

    next_page = reverse_lazy('accounts:login')
