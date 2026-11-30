from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, abort
from flask_login import login_required, current_user
from datetime import datetime, timedelta
import os
from werkzeug.utils import secure_filename
from collections import defaultdict

from app import db
from app.models.food import FoodRecord
from app.forms import FoodRecordForm
from app.utils.ai_analyzer import DeepSeekAnalyzer

record = Blueprint('record', __name__)

@record.route('/add', methods=['GET', 'POST'])
@login_required
def add_food():
    form = FoodRecordForm()
    if form.validate_on_submit():
        # 处理时间字段 - 如果为空或无效，使用当前时间
        time_added = None
        if form.time_added.data and form.time_added.data.strip():
            try:
                time_added = datetime.strptime(form.time_added.data, '%H:%M').time()
            except ValueError:
                time_added = datetime.now().time()
        else:
            time_added = datetime.now().time()
            
        food_record = FoodRecord(
            user_id=current_user.id,
            food_name=form.food_name.data,
            portion=form.portion.data,
            unit=form.unit.data,
            meal_type=form.meal_type.data,
            date_added=form.date_added.data,
            time_added=time_added,
            calories=form.calories.data,
            protein=form.protein.data,
            fat=form.fat.data,
            carbs=form.carbs.data,
            notes=form.notes.data
        )
        
        # 检查是否有提供营养信息
        if all(v is not None for v in [form.calories.data, form.protein.data, form.fat.data, form.carbs.data]):
            food_record.ai_analyzed = True
        
        # 处理上传的图片
        food_image = request.files.get('food_image')
        if food_image and food_image.filename:
            filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{food_image.filename}")
            upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], 'food_images')
            
            # 确保上传目录存在
            os.makedirs(upload_folder, exist_ok=True)
            
            file_path = os.path.join(upload_folder, filename)
            food_image.save(file_path)
            
            # 保存相对路径到数据库 - 修改为正确的相对路径格式并使用正斜杠
            relative_path = 'uploads/food_images/' + filename
            food_record.image_path = relative_path
        
        db.session.add(food_record)
        db.session.commit()
        
        # 如果尚未分析并且请求自动分析
        if 'analyze' in request.form and not food_record.ai_analyzed:
            return redirect(url_for('record.analyze_food', food_id=food_record.id))
        
        flash('食物记录已成功添加！', 'success')
        return redirect(url_for('record.view_food', food_id=food_record.id))
    
    return render_template('record/add_food.html', form=form)

@record.route('/view/<int:food_id>')
@login_required
def view_food(food_id):
    food = FoodRecord.query.get_or_404(food_id)
    
    # 确保用户只能查看自己的记录
    if food.user_id != current_user.id:
        abort(403)
    
    # 获取同一天的其他食物记录
    same_day_foods = FoodRecord.query.filter(
        FoodRecord.user_id == current_user.id,
        FoodRecord.date_added == food.date_added
    ).order_by(FoodRecord.time_added).all()
    
    # 获取食物图片（如果有）
    food_image = None
    if food.image_path:
        # 添加调试输出
        print(f"图片路径: {food.image_path}")
        food_image = url_for('static', filename=food.image_path)
        print(f"生成的URL: {food_image}")
    
    return render_template('record/view_food.html', 
                          food=food, 
                          same_day_foods=same_day_foods,
                          food_image=food_image)

@record.route('/edit/<int:food_id>', methods=['GET', 'POST'])
@login_required
def edit_food(food_id):
    food = FoodRecord.query.get_or_404(food_id)
    
    # 确保用户只能编辑自己的记录
    if food.user_id != current_user.id:
        abort(403)
    
    form = FoodRecordForm(obj=food)
    
    if form.validate_on_submit():
        food.food_name = form.food_name.data
        food.portion = form.portion.data
        food.unit = form.unit.data
        food.meal_type = form.meal_type.data
        food.date_added = form.date_added.data
        
        # 处理时间字段 - 如果为空或无效，使用当前时间
        if form.time_added.data and form.time_added.data.strip():
            try:
                food.time_added = datetime.strptime(form.time_added.data, '%H:%M').time()
            except ValueError:
                food.time_added = datetime.now().time()
        else:
            food.time_added = datetime.now().time()
            
        food.calories = form.calories.data
        food.protein = form.protein.data
        food.fat = form.fat.data
        food.carbs = form.carbs.data
        food.notes = form.notes.data
        
        # 处理上传的新图片
        food_image = request.files.get('food_image')
        if food_image and food_image.filename:
            # 删除旧图片（如果存在）
            if food.image_path:
                old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], food.image_path)
                if os.path.exists(old_path):
                    os.remove(old_path)
            
            # 保存新图片
            filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{food_image.filename}")
            upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], 'food_images')
            
            os.makedirs(upload_folder, exist_ok=True)
            
            file_path = os.path.join(upload_folder, filename)
            food_image.save(file_path)
            
            # 更新数据库中的图片路径
            food.image_path = 'uploads/food_images/' + filename
        
        # 检查是否有提供营养信息
        if all(v is not None for v in [form.calories.data, form.protein.data, form.fat.data, form.carbs.data]):
            food.ai_analyzed = True
        
        db.session.commit()
        flash('食物记录已更新！', 'success')
        return redirect(url_for('record.view_food', food_id=food.id))
    
    return render_template('record/add_food.html', form=form, food=food, is_edit=True)

@record.route('/delete/<int:food_id>', methods=['POST'])
@login_required
def delete_food(food_id):
    food = FoodRecord.query.get_or_404(food_id)
    
    # 确保用户只能删除自己的记录
    if food.user_id != current_user.id:
        abort(403)
    
    # 删除相关的图片文件
    if food.image_path:
        image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], food.image_path)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    db.session.delete(food)
    db.session.commit()
    
    flash('食物记录已删除！', 'success')
    return redirect(url_for('record.list_food'))

@record.route('/list')
@login_required
def list_food():
    # 获取筛选参数
    period = request.args.get('period', 'all')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    meal_types = request.args.getlist('meal_type')
    
    # 基础查询
    query = FoodRecord.query.filter_by(user_id=current_user.id)
    
    # 应用筛选条件
    today = datetime.now().date()
    is_filtered = False
    
    # 日期范围
    if period == 'today':
        query = query.filter(FoodRecord.date_added == today)
        is_filtered = True
    elif period == 'week':
        week_ago = today - timedelta(days=7)
        query = query.filter(FoodRecord.date_added >= week_ago)
        is_filtered = True
    elif period == 'month':
        month_ago = today - timedelta(days=30)
        query = query.filter(FoodRecord.date_added >= month_ago)
        is_filtered = True
    elif start_date or end_date:
        if start_date:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(FoodRecord.date_added >= start_date_obj)
            is_filtered = True
        if end_date:
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(FoodRecord.date_added <= end_date_obj)
            is_filtered = True
    
    # 餐食类型
    if meal_types:
        query = query.filter(FoodRecord.meal_type.in_(meal_types))
        is_filtered = True
    
    # 分页
    page = request.args.get('page', 1, type=int)
    per_page = 50  # 每页显示的记录数
    pagination = query.order_by(FoodRecord.date_added.desc(), FoodRecord.time_added).paginate(page=page, per_page=per_page)
    
    # 按日期分组
    records_by_date = defaultdict(list)
    for record in pagination.items:
        records_by_date[record.date_added].append(record)
    
    # 按日期排序（从最新到最旧）
    records_by_date = dict(sorted(records_by_date.items(), key=lambda x: x[0], reverse=True))
    
    return render_template('record/list_food.html', 
                          records_by_date=records_by_date,
                          pagination=pagination,
                          period=period,
                          start_date=start_date,
                          end_date=end_date,
                          meal_types=meal_types,
                          is_filtered=is_filtered,
                          is_report_enabled=True)

@record.route('/analyze/<int:food_id>')
@login_required
def analyze_food(food_id):
    food = FoodRecord.query.get_or_404(food_id)
    
    # 确保用户只能分析自己的记录
    if food.user_id != current_user.id:
        abort(403)
    
    # 如果已经分析过且有数据，则跳过
    if food.has_nutrition_info:
        flash('此食物已经完成分析！', 'info')
        return redirect(url_for('record.view_food', food_id=food.id))
    
    try:
        # 创建AI分析器实例 - 确保仅使用必要的参数
        current_app.logger.info(f"尝试创建DeepSeekAnalyzer，API KEY: {current_app.config['DEEPSEEK_API_KEY'][:5]}...")
        analyzer = DeepSeekAnalyzer(
            api_key=current_app.config['DEEPSEEK_API_KEY']
        )
        
        # 构建食物描述
        food_description = f"{food.food_name} {food.portion} {food.unit}"
        if food.notes:
            food_description += f", {food.notes}"
        
        # 调用AI进行分析
        current_app.logger.info(f"开始分析食物: {food_description}")
        nutrition_data = analyzer.analyze_food(food_description)
        
        # 更新食物记录
        if nutrition_data:
            food.calories = nutrition_data.get('calories')
            food.protein = nutrition_data.get('protein')
            food.fat = nutrition_data.get('fat')
            food.carbs = nutrition_data.get('carbs')
            food.fiber = nutrition_data.get('fiber')
            food.sugar = nutrition_data.get('sugar')
            food.sodium = nutrition_data.get('sodium')
            food.ai_analyzed = True
            
            db.session.commit()
            flash('食物营养成分分析完成！', 'success')
        else:
            flash('无法分析此食物的营养成分，请手动输入或稍后再试。', 'warning')
    
    except Exception as e:
        current_app.logger.error(f"AI分析错误: {str(e)}")
        import traceback
        current_app.logger.error(f"错误详情: {traceback.format_exc()}")
        flash(f'分析过程中发生错误: {str(e)}，请尝试手动输入营养信息。', 'danger')
    
    return redirect(url_for('record.view_food', food_id=food.id)) 