from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    id_card = models.CharField(max_length=18, unique=True, null=True, blank=True, verbose_name='身份证')
    phone = models.CharField(max_length=11, unique=True, null=True, blank=True, verbose_name='手机号')
    status = models.BooleanField(default=False, verbose_name='是否封号')
    name = models.CharField(max_length=10, null=True, blank=True, verbose_name='姓名')

class Train(models.Model):
    """车次信息"""
    train_name = models.CharField(max_length=20, unique=True, verbose_name='车次编号')
    start_place = models.CharField(max_length=40, verbose_name='出发站')
    end_place = models.CharField(max_length=40, verbose_name='到达站')
    start_time = models.DateTimeField(verbose_name='出发时间')
    end_time = models.DateTimeField(verbose_name='到达时间')
    # 座位余量（简化版，也可独立为座位表）
    seat_hard = models.IntegerField(default=0, verbose_name='硬座余量')
    seat_soft = models.IntegerField(default=0, verbose_name='软座余量')
    sleeper_hard = models.IntegerField(default=0, verbose_name='硬卧余量')
    sleeper_soft = models.IntegerField(default=0, verbose_name='软卧余量')

    def __str__(self):
        return self.train_name

class Order(models.Model):
    """订单"""
    ORDER_STATUS = (
        (0, '待支付'),
        (1, '已支付'),
        (2, '已退票'),
        (3, '已取消'),
    )
    SEAT_TYPE = (
        (1, '硬座'),
        (2, '软座'),
        (3, '硬卧'),
        (4, '软卧'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='购票用户')
    train = models.ForeignKey(Train, on_delete=models.CASCADE, verbose_name='车次')
    seat_type = models.IntegerField(choices=SEAT_TYPE, verbose_name='座位类型')
    order_time = models.DateTimeField(auto_now_add=True, verbose_name='下单时间')
    status = models.IntegerField(choices=ORDER_STATUS, default=0, verbose_name='订单状态')
    price = models.DecimalField(max_digits=8, decimal_places=2, verbose_name='票价')

    class Meta:
        verbose_name = '订单'
        verbose_name_plural = '订单'