from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, TextAreaField, FloatField, FileField, DateField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional, NumberRange

class LoginForm(FlaskForm):
    """用户登录表单"""
    email = StringField('邮箱', validators=[DataRequired('请输入邮箱'), Email('请输入有效的邮箱地址')])
    password = PasswordField('密码', validators=[DataRequired('请输入密码')])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')

class RegisterForm(FlaskForm):
    """用户注册表单"""
    username = StringField('用户名', validators=[
        DataRequired('请输入用户名'),
        Length(min=3, max=20, message='用户名长度必须在3到20个字符之间')
    ])
    email = StringField('邮箱', validators=[
        DataRequired('请输入邮箱'),
        Email('请输入有效的邮箱地址')
    ])
    password = PasswordField('密码', validators=[
        DataRequired('请输入密码'),
        Length(min=6, message='密码长度不能少于6个字符')
    ])
    confirm_password = PasswordField('确认密码', validators=[
        DataRequired('请确认密码'),
        EqualTo('password', message='两次输入的密码不匹配')
    ])
    submit = SubmitField('注册')

class ProfileForm(FlaskForm):
    """用户资料表单"""
    username = StringField('用户名', validators=[DataRequired(), Length(min=2, max=20)])
    gender = SelectField('性别', choices=[('男', '男'), ('女', '女')])
    age = IntegerField('年龄', validators=[DataRequired(), NumberRange(min=1, max=120)])
    height = FloatField('身高(cm)', validators=[DataRequired(), NumberRange(min=50, max=250)])
    weight = FloatField('体重(kg)', validators=[DataRequired(), NumberRange(min=20, max=300)])
    target_weight = FloatField('目标体重(kg)', validators=[DataRequired(), NumberRange(min=20, max=300)])
    activity_level = SelectField('活动水平', choices=[
        ('sedentary', '久坐不动（很少或没有运动）'),
        ('lightly_active', '轻度活跃（每周轻度运动1-3天）'),
        ('moderately_active', '中度活跃（每周中等强度运动3-5天）'),
        ('very_active', '非常活跃（每周剧烈运动6-7天）'),
        ('extra_active', '极度活跃（每天剧烈运动或体力劳动）')
    ])
    goal = SelectField('体重目标', choices=[
        ('lose', '减重'),
        ('maintain', '保持'),
        ('gain', '增重')
    ])
    dietary_restrictions = TextAreaField('饮食限制(可选)', validators=[Optional()])
    submit = SubmitField('保存更改')

class FoodRecordForm(FlaskForm):
    """食物记录表单"""
    food_name = StringField('食物名称', validators=[DataRequired('请输入食物名称')])
    portion = FloatField('数量', validators=[DataRequired('请输入数量')])
    unit = StringField('单位', validators=[DataRequired('请输入单位(如克、个、杯等)')])
    meal_type = SelectField('餐次', choices=[
        ('breakfast', '早餐'),
        ('lunch', '午餐'),
        ('dinner', '晚餐'),
        ('snack', '零食')
    ], validators=[DataRequired('请选择餐次')])
    date_added = DateField('日期', validators=[DataRequired('请选择日期')])
    time_added = StringField('时间', validators=[Optional()])
    calories = FloatField('卡路里 (kcal)', validators=[Optional()])
    protein = FloatField('蛋白质 (g)', validators=[Optional()])
    fat = FloatField('脂肪 (g)', validators=[Optional()])
    carbs = FloatField('碳水化合物 (g)', validators=[Optional()])
    notes = TextAreaField('备注', validators=[Optional()])
    food_image = FileField('上传食物图片(可选)', validators=[Optional()])
    submit = SubmitField('保存记录') 