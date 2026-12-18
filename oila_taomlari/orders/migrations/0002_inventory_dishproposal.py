from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.core.validators

class Migration(migrations.Migration):
    dependencies = [('orders', '0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AddField(model_name='product', name='stock_quantity', field=models.PositiveIntegerField(default=0, help_text='Oshxonada mavjud porsiyalar soni')),
        migrations.CreateModel(name='DishProposal', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=150)), ('description', models.TextField(blank=True)),
            ('image_url', models.URLField(blank=True)), ('proposed_portions', models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
            ('status', models.CharField(choices=[('pending','Tasdiq kutilmoqda'),('approved','Tasdiqlandi'),('rejected','Rad etildi')], default='pending', max_length=20)),
            ('admin_price', models.PositiveIntegerField(blank=True, null=True, validators=[django.core.validators.MinValueValidator(1)])),
            ('admin_note', models.CharField(blank=True, max_length=255)), ('created_at', models.DateTimeField(auto_now_add=True)), ('reviewed_at', models.DateTimeField(blank=True, null=True)),
            ('category', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='proposals', to='orders.category')),
            ('product', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='source_proposals', to='orders.product')),
            ('proposed_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='dish_proposals', to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.RunSQL("UPDATE orders_product SET stock_quantity = 30 WHERE is_available = 1", reverse_sql=migrations.RunSQL.noop),
    ]
