from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from app import db
from app.models.user import User
from app.forms import LoginForm, RegisterForm, ProfileForm

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login():
    # 如果用户已登录，直接重定向到主页
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        # 验证用户是否存在及密码是否正确
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user, remember=form.remember_me.data)
            flash('登录成功！', 'success')
            
            # 如果有next参数，重定向到next指定的页面
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            else:
                return redirect(url_for('main.index'))
        else:
            flash('登录失败，请检查邮箱和密码是否正确。', 'danger')
    
    return render_template('auth/login.html', form=form)

@auth.route('/register', methods=['GET', 'POST'])
def register():
    # 如果用户已登录，直接重定向到主页
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = RegisterForm()
    if form.validate_on_submit():
        # 检查邮箱是否已被注册
        if User.query.filter_by(email=form.email.data).first():
            flash('该邮箱已被注册，请使用其他邮箱。', 'danger')
            return render_template('auth/register.html', form=form)
        
        # 创建新用户
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=generate_password_hash(form.password.data)
        )
        
        # 添加到数据库并提交
        db.session.add(user)
        db.session.commit()
        
        flash('注册成功！请登录。', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', form=form)

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录。', 'info')
    return redirect(url_for('main.index'))

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """用户个人资料页面"""
    form = ProfileForm()
    
    if form.validate_on_submit():
        try:
            # 更新用户资料
            current_user.username = form.username.data
            current_user.gender = form.gender.data
            current_user.age = form.age.data
            current_user.height = form.height.data
            current_user.weight = form.weight.data
            current_user.target_weight = form.target_weight.data
            current_user.activity_level = form.activity_level.data
            current_user.goal = form.goal.data
            current_user.dietary_restrictions = form.dietary_restrictions.data
            
            # 提交更改到数据库
            db.session.commit()
            current_app.logger.info(f'用户 {current_user.username} (ID: {current_user.id}) 更新了个人资料')
            
            flash('您的个人资料已成功更新！', 'success')
            return redirect(url_for('main.index'))
        except Exception as e:
            db.session.rollback()
            import traceback
            current_app.logger.error(f'更新用户资料时出错: {str(e)}')
            current_app.logger.error(traceback.format_exc())
            flash(f'更新资料时出错，但您的数据已提交。请刷新页面查看最新数据。', 'warning')
            # 即使出错也重定向到首页，因为数据可能已部分保存
            return redirect(url_for('main.index'))
    elif request.method == 'POST' and not form.validate():
        # 表单验证失败，但保留用户输入的数据
        current_app.logger.warning(f'用户 {current_user.username} (ID: {current_user.id}) 表单验证失败')
        for field, errors in form.errors.items():
            for error in errors:
                current_app.logger.warning(f'字段 {field}: {error}')
        flash('表单验证失败，请检查输入是否正确。', 'danger')
    # GET 请求或表单验证失败时，用当前用户数据填充表单
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.gender.data = current_user.gender
        form.age.data = current_user.age
        form.height.data = current_user.height
        form.weight.data = current_user.weight
        form.target_weight.data = current_user.target_weight
        form.activity_level.data = current_user.activity_level
        form.goal.data = current_user.goal
        form.dietary_restrictions.data = current_user.dietary_restrictions
    
    return render_template('auth/profile.html', title='个人资料', form=form) 