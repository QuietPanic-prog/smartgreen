from functools import wraps

from django.shortcuts import redirect, render


def role_required(required_role):
    """
    Декоратор для проверки роли пользователя.

    Проверяет, что текущий пользователь аутентифицирован и имеет
    требуемую роль. Суперпользователи допускаются всегда.

    Args:
        required_role: строка с названием роли ('admin' или 'user').

    Returns:
        Декоратор для оборачивания view-функции.

    Использование:
        @role_required('admin')
        def admin_only_view(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.role != required_role and not request.user.is_superuser:
                return render(request, '403.html', status=403)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
