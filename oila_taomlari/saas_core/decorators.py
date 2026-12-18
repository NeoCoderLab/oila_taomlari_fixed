from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect
from .models import Membership

def restaurant_member(view):
    @wraps(view)
    def wrapped(request,*args,**kwargs):
        slug=kwargs.get('slug')
        membership=(Membership.objects.select_related('restaurant','restaurant__plan')
                    .filter(user=request.user,active=True,restaurant__slug=slug,
                            restaurant__status='active').first())
        if not membership:
            messages.error(request,'Bu restoranni boshqarish uchun ruxsatingiz yo‘q.')
            return redirect('saas_home')
        request.restaurant=membership.restaurant
        request.membership=membership
        return view(request,*args,**kwargs)
    return wrapped
