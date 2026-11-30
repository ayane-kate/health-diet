from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import current_user, login_required
from datetime import datetime, timedelta
from app import db

from app.models.food import FoodRecord
from app.models.user import WaterRecord

main = Blueprint('main', __name__)

@main.route('/')
def index():
    """首页路由"""
    # 获取当前日期时间
    now = datetime.now()
    
    # 如果用户已登录，提供个性化内容
    if current_user.is_authenticated:
        # 获取今日营养数据
        today_data = FoodRecord.get_daily_totals(current_user.id, now.date())
        
        # 获取最近的食物记录（最多5条）
        recent_foods = FoodRecord.query.filter_by(user_id=current_user.id).order_by(
            FoodRecord.date_added.desc(), 
            FoodRecord.time_added.desc()
        ).limit(5).all()
        
        # 获取用户的卡路里目标（如果有）
        calorie_goal = None
        protein_goal = None
        carbs_goal = None
        fat_goal = None
        
        if current_user.profile_completed():
            calorie_goal = current_user.calculate_calorie_goal()
            # 一般推荐蛋白质占总热量的20-30%，碳水占45-65%，脂肪占20-35%
            # 1g蛋白质=4卡路里，1g碳水=4卡路里，1g脂肪=9卡路里
            if calorie_goal:
                protein_goal = round(calorie_goal * 0.25 / 4)  # 25%来自蛋白质
                carbs_goal = round(calorie_goal * 0.55 / 4)    # 55%来自碳水
                fat_goal = round(calorie_goal * 0.20 / 9)      # 20%来自脂肪
        
        # 获取今日水分摄入量
        water_intake = WaterRecord.get_daily_total(current_user.id, now.date())
        
        return render_template('main/index.html',
                              now=now,
                              today_data=today_data,
                              recent_foods=recent_foods,
                              calorie_goal=calorie_goal,
                              protein_goal=protein_goal,
                              carbs_goal=carbs_goal,
                              fat_goal=fat_goal,
                              water_intake=water_intake)
    # 未登录用户显示欢迎页
    else:
        return render_template('main/welcome.html')

@main.route('/add_water_page', methods=['GET'])
@login_required
def add_water_page():
    """显示添加水分记录页面"""
    return render_template('main/water.html')

@main.route('/add_water', methods=['GET', 'POST'])
@login_required
def add_water():
    """添加水分记录"""
    if request.method == 'GET':
        return redirect(url_for('main.add_water_page'))
        
    try:
        amount = int(request.form.get('amount', 0))
        if amount <= 0 or amount > 3000:
            flash('请输入有效的水分量（1-3000ml）', 'warning')
            return redirect(url_for('main.add_water_page'))
        
        # 创建新的水分记录
        water_record = WaterRecord(
            user_id=current_user.id,
            amount=amount,
            record_date=datetime.now().date()
        )
        
        db.session.add(water_record)
        db.session.commit()
        
        flash(f'成功添加 {amount}ml 水分记录！', 'success')
        return redirect(url_for('main.water_records'))
    except Exception as e:
        db.session.rollback()
        flash(f'添加水分记录失败: {str(e)}', 'danger')
        return redirect(url_for('main.add_water_page'))

@main.route('/delete_water/<int:record_id>', methods=['POST'])
@login_required
def delete_water(record_id):
    """删除水分记录"""
    try:
        # 查找指定ID的水分记录
        water_record = WaterRecord.query.get_or_404(record_id)
        
        # 验证记录属于当前用户
        if water_record.user_id != current_user.id:
            flash('您无权删除此记录', 'danger')
            return redirect(url_for('main.index'))
        
        # 删除记录
        db.session.delete(water_record)
        db.session.commit()
        
        flash('成功删除水分记录！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除水分记录失败: {str(e)}', 'danger')
    
    return redirect(url_for('main.index'))

@main.route('/water_records')
@login_required
def water_records():
    """显示用户的水分记录"""
    # 获取当前日期
    today = datetime.now().date()
    
    # 获取今日的水分记录
    today_records = WaterRecord.query.filter_by(
        user_id=current_user.id, 
        record_date=today
    ).order_by(WaterRecord.created_at.desc()).all()
    
    # 计算今日总水分摄入量
    today_total = WaterRecord.get_daily_total(current_user.id, today)
    
    # 获取过去7天的记录（不包括今天）
    past_dates = {}
    for i in range(1, 8):
        past_date = today - timedelta(days=i)
        records = WaterRecord.query.filter_by(
            user_id=current_user.id, 
            record_date=past_date
        ).order_by(WaterRecord.created_at.desc()).all()
        
        if records:  # 只添加有记录的日期
            total = sum(record.amount for record in records)
            past_dates[past_date] = {
                'items': records,
                'total': total
            }
    
    return render_template(
        'main/water_records.html',
        today=today,
        today_records=today_records,
        today_total=today_total,
        other_dates=past_dates
    ) 