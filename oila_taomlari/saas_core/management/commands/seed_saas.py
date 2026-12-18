from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from saas_core.models import Plan, Restaurant, Membership, Branch, MenuCategory, MenuProduct

class Command(BaseCommand):
    help='SaaS demo tariflari va ixtiyoriy demo restoran yaratadi.'
    def add_arguments(self, parser): parser.add_argument('--demo', action='store_true')
    def handle(self,*args,**opts):
        plans=[('Starter','starter',0,1,5,500),('Pro','pro',199000,3,20,5000),('Enterprise','enterprise',799000,999,999,999999)]
        for name,code,price,branches,staff,orders in plans:
            Plan.objects.update_or_create(code=code,defaults={'name':name,'monthly_price':price,'max_branches':branches,'max_staff':staff,'max_monthly_orders':orders,'active':True})
        if opts['demo']:
            User=get_user_model(); user,_=User.objects.get_or_create(username='demo_owner')
            user.set_password('Demo12345!'); user.is_active=True; user.save()
            plan=Plan.objects.get(code='pro')
            restaurant,_=Restaurant.objects.get_or_create(slug='oila-demo',defaults={'name':'Oila Taomlari Demo','owner':user,'plan':plan,'description':'SaaS platformaning namoyish restorani','phone':'+998900000000'})
            Membership.objects.get_or_create(restaurant=restaurant,user=user,defaults={'role':'owner'})
            branch,_=Branch.objects.get_or_create(restaurant=restaurant,name='Markaziy filial',defaults={'address':'Toshkent, demo manzil'})
            cat,_=MenuCategory.objects.get_or_create(restaurant=restaurant,name='Milliy taomlar')
            MenuProduct.objects.get_or_create(restaurant=restaurant,category=cat,name='Osh',defaults={'price':45000,'portions':30,'description':'An’anaviy o‘zbek oshi'})
            MenuProduct.objects.get_or_create(restaurant=restaurant,category=cat,name='Manti',defaults={'price':55000,'portions':25,'description':'Uy mantisi'})
            self.stdout.write(self.style.SUCCESS('Demo: demo_owner / Demo12345!'))
        self.stdout.write(self.style.SUCCESS('SaaS tariflari tayyor.'))
