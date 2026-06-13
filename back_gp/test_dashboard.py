import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_project.settings')
django.setup()

from analytics.views import DashboardStatsAPIView
from rest_framework.test import APIRequestFactory
from users.models import User

factory = APIRequestFactory()
request = factory.get('/api/analytics/dashboard/', HTTP_X_DASHBOARD_PIN='7894561230+789456120$5')
request.user = User.objects.first()
view = DashboardStatsAPIView.as_view()
response = view(request)
print("KPIS:", response.data.get('kpis'))
print("Best Selling:", response.data.get('best_selling'))
