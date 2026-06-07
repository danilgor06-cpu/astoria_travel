from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def owner_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not getattr(request.user, 'is_owner', False):
            return redirect('home')
        return view_func(request, *args, **kwargs)

    return _wrapped
