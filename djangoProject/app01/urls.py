from django.urls import path
from . import views

from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),
    path('profile/', views.user_profile, name='user_profile'),
    path('search/', views.train_search, name='train_search'),
    path('orders/', views.my_orders, name='my_orders'),
    # 注意：参数名改为 train_id，与视图一致
    path('buy/<int:train_id>/', views.buy_ticket, name='buy_ticket'),
    # 后台管理页面，去掉了 admin/ 前缀
    path('trains/', views.admin_train_list, name='admin_train_list'),
    path('users/', views.admin_user_list, name='admin_user_list'),
    # 删除车次的独立 URL（可选）
    path('trains/delete/<int:train_id>/', views.admin_train_delete, name='admin_train_delete'),
]