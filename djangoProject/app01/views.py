# app01/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import User, Train, Order

# ---------- 公共页面 ----------
def home(request):
    """首页，可能显示一些推荐车次或公告"""
    return render(request, 'home.html')


# ---------- 用户认证 ----------
def register(request):
    """用户注册"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        confirm = request.POST.get('confirm_password')
        id_card = request.POST.get('id_card')
        phone = request.POST.get('phone')
        name = request.POST.get('name')

        # 基本验证
        if not all([username, password, confirm, id_card, phone, name]):
            messages.error(request, '所有字段都必须填写')
            return render(request, 'register.html')
        if password != confirm:
            messages.error(request, '两次输入的密码不一致')
            return render(request, 'register.html')
        if User.objects.filter(username=username).exists():
            messages.error(request, '用户名已存在')
            return render(request, 'register.html')
        if User.objects.filter(id_card=id_card).exists():
            messages.error(request, '身份证号已被注册')
            return render(request, 'register.html')
        if User.objects.filter(phone=phone).exists():
            messages.error(request, '手机号已被注册')
            return render(request, 'register.html')

        # 创建用户（create_user 会自动加密密码）
        user = User.objects.create_user(
            username=username,
            password=password,
            id_card=id_card,
            phone=phone,
            name=name
        )
        # 注册后自动登录
        login(request, user)
        messages.success(request, f'欢迎 {user.name}，注册成功！')
        return redirect('home')
    return render(request, 'register.html')


def user_login(request):
    """用户登录（支持用户名/手机号/身份证）"""
    if request.method == 'POST':
        login_input = request.POST.get('username')
        password = request.POST.get('password')

        if not login_input or not password:
            messages.error(request, '用户名/手机号/身份证和密码都必须填写')
            return render(request, 'login.html')

        # 尝试通过不同字段查找用户
        user = None
        if User.objects.filter(username=login_input).exists():
            user = User.objects.get(username=login_input)
        elif User.objects.filter(phone=login_input).exists():
            user = User.objects.get(phone=login_input)
        elif User.objects.filter(id_card=login_input).exists():
            user = User.objects.get(id_card=login_input)

        if user and user.check_password(password):
            if user.status:
                messages.error(request, '账号已被封禁，请联系客服')
            else:
                login(request, user)
                messages.success(request, f'欢迎回来，{user.name}')
                return redirect('home')
        else:
            messages.error(request, '账号或密码错误')
    return render(request, 'login.html')


@login_required
def user_logout(request):
    """用户退出登录"""
    logout(request)
    messages.info(request, '您已退出登录')
    return redirect('user_login')


@login_required
def user_profile(request):
    """个人资料查看/修改（简单实现）"""
    if request.method == 'POST':
        phone = request.POST.get('phone')
        name = request.POST.get('name')
        if phone and name:
            # 检查手机号是否已被其他用户使用
            if User.objects.exclude(id=request.user.id).filter(phone=phone).exists():
                messages.error(request, '手机号已被其他用户绑定')
            else:
                request.user.phone = phone
                request.user.name = name
                request.user.save()
                messages.success(request, '资料更新成功')
                return redirect('user_profile')
    context = {'user': request.user}
    return render(request, 'user_profile.html', context)


# ---------- 车票查询 ----------
def train_search(request):
    """车票查询：按出发地、目的地、出发日期（年月日）筛选"""
    trains = Train.objects.all()
    start_place = request.GET.get('start_place', '')
    end_place = request.GET.get('end_place', '')
    date_str = request.GET.get('date', '')   # 格式 yyyy-mm-dd

    if start_place:
        trains = trains.filter(start_place__icontains=start_place)
    if end_place:
        trains = trains.filter(end_place__icontains=end_place)
    if date_str:
        # 筛选出发日期为给定日期的车次（忽略时间）
        trains = trains.filter(start_time__date=date_str)

    context = {
        'trains': trains,
        'start_place': start_place,
        'end_place': end_place,
        'date': date_str,
    }
    return render(request, 'train_list.html', context)


# ---------- 购票与订单 ----------
@login_required
def buy_ticket(request, train_id):
    """购票页面：显示车次详情，处理购票请求（原子操作）"""
    train = get_object_or_404(Train, id=train_id)

    if request.method == 'POST':
        seat_type = int(request.POST.get('seat_type'))
        # 防超卖：使用 select_for_update 锁定行，直到事务结束
        with transaction.atomic():
            train_locked = Train.objects.select_for_update().get(id=train_id)
            # 根据座位类型检查余票
            if seat_type == 1:   # 硬座
                if train_locked.seat_hard <= 0:
                    messages.error(request, '硬座已售罄')
                    return redirect('train_search')
                train_locked.seat_hard -= 1
            elif seat_type == 2: # 软座
                if train_locked.seat_soft <= 0:
                    messages.error(request, '软座已售罄')
                    return redirect('train_search')
                train_locked.seat_soft -= 1
            elif seat_type == 3: # 硬卧
                if train_locked.sleeper_hard <= 0:
                    messages.error(request, '硬卧已售罄')
                    return redirect('train_search')
                train_locked.sleeper_hard -= 1
            elif seat_type == 4: # 软卧
                if train_locked.sleeper_soft <= 0:
                    messages.error(request, '软卧已售罄')
                    return redirect('train_search')
                train_locked.sleeper_soft -= 1
            else:
                messages.error(request, '无效的座位类型')
                return redirect('train_search')

            train_locked.save()

            # 创建订单（初始状态为“待支付”，票价可简单按座位类型模拟）
            price = 0
            if seat_type == 1:
                price = 100
            elif seat_type == 2:
                price = 150
            elif seat_type == 3:
                price = 200
            elif seat_type == 4:
                price = 300

            Order.objects.create(
                user=request.user,
                train=train_locked,
                seat_type=seat_type,
                status=0,       # 待支付
                price=price
            )
        messages.success(request, '购票成功，请在30分钟内支付')
        return redirect('my_orders')

    # GET 请求：展示购票页面
    context = {'train': train}
    return render(request, 'buy_ticket.html', context)


@login_required
def my_orders(request):
    """我的订单列表，支持支付和退票"""
    orders = Order.objects.filter(user=request.user).order_by('-order_time')

    if request.method == 'POST':
        action = request.POST.get('action')
        order_id = request.POST.get('order_id')
        order = get_object_or_404(Order, id=order_id, user=request.user)

        if action == 'pay':
            if order.status == 0:
                # 模拟支付：直接改为已支付
                order.status = 1
                order.save()
                messages.success(request, f'订单 {order.id} 支付成功')
            else:
                messages.error(request, '订单状态不允许支付')
        elif action == 'cancel':
            if order.status == 0:
                # 取消订单：释放车票（原子操作）
                with transaction.atomic():
                    train = Train.objects.select_for_update().get(id=order.train.id)
                    if order.seat_type == 1:
                        train.seat_hard += 1
                    elif order.seat_type == 2:
                        train.seat_soft += 1
                    elif order.seat_type == 3:
                        train.sleeper_hard += 1
                    elif order.seat_type == 4:
                        train.sleeper_soft += 1
                    train.save()
                    order.status = 3   # 已取消
                    order.save()
                messages.success(request, f'订单 {order.id} 已取消')
            else:
                messages.error(request, '只有待支付的订单可以取消')
        elif action == 'refund':
            if order.status == 1:
                # 退票：释放车票，状态改为已退票
                with transaction.atomic():
                    train = Train.objects.select_for_update().get(id=order.train.id)
                    if order.seat_type == 1:
                        train.seat_hard += 1
                    elif order.seat_type == 2:
                        train.seat_soft += 1
                    elif order.seat_type == 3:
                        train.sleeper_hard += 1
                    elif order.seat_type == 4:
                        train.sleeper_soft += 1
                    train.save()
                    order.status = 2   # 已退票
                    order.save()
                messages.success(request, f'订单 {order.id} 已退票')
            else:
                messages.error(request, '只有已支付的订单可以退票')
        return redirect('my_orders')

    return render(request, 'my_orders.html', {'orders': orders})


# ---------- 后台管理（管理员专用）----------
@staff_member_required
def admin_train_list(request):
    """车次管理：列表、新增、编辑、删除"""
    trains = Train.objects.all().order_by('start_time')

    if request.method == 'POST':
        # 增加或编辑车次
        train_id = request.POST.get('train_id')
        train_name = request.POST.get('train_name')
        start_place = request.POST.get('start_place')
        end_place = request.POST.get('end_place')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        seat_hard = int(request.POST.get('seat_hard', 0))
        seat_soft = int(request.POST.get('seat_soft', 0))
        sleeper_hard = int(request.POST.get('sleeper_hard', 0))
        sleeper_soft = int(request.POST.get('sleeper_soft', 0))

        if train_id:   # 编辑
            train = get_object_or_404(Train, id=train_id)
            train.train_name = train_name
            train.start_place = start_place
            train.end_place = end_place
            train.start_time = start_time
            train.end_time = end_time
            train.seat_hard = seat_hard
            train.seat_soft = seat_soft
            train.sleeper_hard = sleeper_hard
            train.sleeper_soft = sleeper_soft
            train.save()
            messages.success(request, '车次信息已更新')
        else:         # 新增
            Train.objects.create(
                train_name=train_name,
                start_place=start_place,
                end_place=end_place,
                start_time=start_time,
                end_time=end_time,
                seat_hard=seat_hard,
                seat_soft=seat_soft,
                sleeper_hard=sleeper_hard,
                sleeper_soft=sleeper_soft,
            )
            messages.success(request, '车次已添加')
        return redirect('admin_train_list')

    return render(request, 'admin/train_list.html', {'trains': trains})


@staff_member_required
def admin_train_delete(request, train_id):
    """删除车次"""
    train = get_object_or_404(Train, id=train_id)
    # 检查是否有未完成的订单（可选）
    if Order.objects.filter(train=train, status__in=[0,1]).exists():
        messages.error(request, '该车次存在未完成订单，无法删除')
    else:
        train.delete()
        messages.success(request, '车次已删除')
    return redirect('admin_train_list')


@staff_member_required
def admin_user_list(request):
    """用户管理：查看所有用户，封号/解封"""
    users = User.objects.all().order_by('-date_joined')
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        action = request.POST.get('action')
        target_user = get_object_or_404(User, id=user_id)
        if target_user.is_superuser:
            messages.error(request, '无法操作超级管理员')
        else:
            if action == 'ban':
                target_user.status = True
                target_user.save()
                messages.success(request, f'用户 {target_user.username} 已被封号')
            elif action == 'unban':
                target_user.status = False
                target_user.save()
                messages.success(request, f'用户 {target_user.username} 已解封')
        return redirect('admin_user_list')
    return render(request, 'admin/user_list.html', {'users': users})