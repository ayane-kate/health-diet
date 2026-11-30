from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
import json
import traceback

from app import db
from app.models.food import FoodRecord
from app.utils.ai_analyzer import DeepSeekAnalyzer

report = Blueprint('report', __name__)

@report.route('/daily', methods=['GET'])
@login_required
def daily():
    """每日营养报告页面"""
    try:
        # 获取请求的日期，默认为今天
        now = datetime.now()
        date_str = request.args.get('date')
        if date_str:
            try:
                selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                flash('日期格式无效，请使用YYYY-MM-DD格式。', 'warning')
                selected_date = now.date()
                date_str = selected_date.strftime('%Y-%m-%d')
        else:
            selected_date = now.date()
            date_str = selected_date.strftime('%Y-%m-%d')
        
        # 将selected_date也赋值给date变量，以便在模板中使用
        date = selected_date
        
        # 获取该日的食物记录
        food_records = FoodRecord.query.filter_by(
            user_id=current_user.id,
            date_added=selected_date
        ).order_by(FoodRecord.time_added).all()
        
        # 获取营养总和
        daily_totals = FoodRecord.get_daily_totals(current_user.id, selected_date)
        
        # 获取用户的卡路里目标（如果有）
        calorie_goal = None
        if current_user.profile_completed():
            calorie_goal = current_user.calculate_calorie_goal()
        
        # 计算宏量营养素占比
        nutrient_percentages = {}
        if daily_totals['calories'] > 0:
            # 计算蛋白质、碳水、脂肪的卡路里值
            protein_calories = daily_totals.get('protein', 0) * 4  # 1g蛋白质 = 4卡路里
            carbs_calories = daily_totals.get('carbs', 0) * 4      # 1g碳水 = 4卡路里
            fat_calories = daily_totals.get('fat', 0) * 9          # 1g脂肪 = 9卡路里
            
            # 计算各营养素占总卡路里的百分比
            nutrient_percentages = {
                'protein': round(protein_calories / daily_totals['calories'] * 100),
                'carbs': round(carbs_calories / daily_totals['calories'] * 100),
                'fat': round(fat_calories / daily_totals['calories'] * 100)
            }
        
        # 获取AI分析报告
        analysis_results = None
        if food_records:
            cached_analysis = get_cached_analysis(current_user.id, selected_date)
            if cached_analysis:
                analysis_results = cached_analysis
            else:
                # 尝试生成新的分析
                analysis_results = generate_daily_analysis(food_records)
                if analysis_results:
                    # 缓存分析结果
                    cache_analysis(current_user.id, selected_date, analysis_results)
    
        return render_template('report/daily_report.html',
                            selected_date=selected_date,
                            date=date,
                            date_str=date_str,
                            food_records=food_records,
                            daily_totals=daily_totals,
                            nutrient_percentages=nutrient_percentages,
                            analysis_results=analysis_results,
                            calorie_goal=calorie_goal,
                            now=now,
                            dietary_restrictions=current_user.dietary_restrictions,
                            timedelta=timedelta)
    except Exception as e:
        import traceback
        current_app.logger.error(f"每日报告页面错误: {str(e)}")
        current_app.logger.error(f"错误详情: {traceback.format_exc()}")
        return render_template('report/simple_test.html',
                            selected_date=datetime.now().date(),
                            daily_totals={
                                'calories': 0, 
                                'protein': 0, 
                                'fat': 0, 
                                'carbs': 0,
                                'fiber': 0,
                                'sugar': 0,
                                'sodium': 0
                            },
                            nutrient_percentages={'protein': 0, 'carbs': 0, 'fat': 0},
                            food_records=[],
                            error_message=str(e))

@report.route('/weekly', methods=['GET'])
@login_required
def weekly():
    """每周营养报告页面"""
    # 获取请求的起始日期，默认为一周前到今天
    now = datetime.now()
    end_date = now.date()
    start_date = end_date - timedelta(days=6)  # 过去7天
    
    # 从请求参数中获取日期范围
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    if start_date_str and end_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('日期格式无效，请使用YYYY-MM-DD格式。', 'warning')
    
    # 获取周期内的营养数据
    weekly_data = FoodRecord.get_weekly_totals(current_user.id, start_date, end_date)
    
    # 获取用户的卡路里目标（如果有）
    calorie_goal = None
    if current_user.profile_completed():
        calorie_goal = current_user.calculate_calorie_goal()
    
    # 生成日期标签
    date_labels = []
    date_range = (end_date - start_date).days + 1
    for i in range(date_range):
        date = start_date + timedelta(days=i)
        date_labels.append(date.strftime('%m-%d'))
    
    # 生成每日热量数据
    daily_calories = []
    daily_carbs = []
    daily_protein = []
    daily_fat = []
    
    for i in range(date_range):
        date = start_date + timedelta(days=i)
        date_str = date.strftime('%Y-%m-%d')
        day_data = weekly_data['daily'].get(date_str, {})
        
        daily_calories.append(day_data.get('calories', 0))
        daily_carbs.append(day_data.get('carbs', 0))
        daily_protein.append(day_data.get('protein', 0))
        daily_fat.append(day_data.get('fat', 0))
    
    # 尝试获取缓存的周报告分析
    general_advice = ""
    cached_weekly_analysis = None
    
    if weekly_data['averages']['calories'] > 0 and current_user.is_profile_complete():
        # 尝试从缓存获取周报告分析
        cache_key = f"{start_date.strftime('%Y-%m-%d')}_{end_date.strftime('%Y-%m-%d')}"
        cached_weekly_analysis = get_cached_weekly_analysis(current_user.id, cache_key)
        
        if cached_weekly_analysis:
            # 使用缓存的分析结果
            general_advice = cached_weekly_analysis.get('general_advice', '')
        else:
            # 计算BMI值
            bmi = current_user.weight / ((current_user.height / 100) ** 2)
            
            # 确定BMI状态
            if bmi < 18.5:
                bmi_status = '偏瘦'
            elif bmi < 24:
                bmi_status = '正常'
            elif bmi < 28:
                bmi_status = '超重'
            else:
                bmi_status = '肥胖'
                
            # 根据用户信息生成个性化建议
            general_advice = generate_general_advice(current_user, bmi, bmi_status)
            
            # 缓存分析结果
            weekly_analysis = {
                'general_advice': general_advice,
                'user_info': {
                    'weight': current_user.weight,
                    'height': current_user.height,
                    'goal': current_user.goal,
                    'dietary_restrictions': current_user.dietary_restrictions
                },
                'date_range': {
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d')
                }
            }
            cache_weekly_analysis(current_user.id, cache_key, weekly_analysis)
    
    return render_template('report/weekly_report.html',
                          start_date=start_date,
                          end_date=end_date,
                          weekly_data=weekly_data,
                          date_labels=date_labels,
                          daily_calories=daily_calories,
                          daily_carbs=daily_carbs,
                          daily_protein=daily_protein,
                          daily_fat=daily_fat,
                          calorie_goal=calorie_goal,
                          general_advice=general_advice,
                          now=now,
                          dietary_restrictions=current_user.dietary_restrictions,
                          timedelta=timedelta)

@report.route('/generate_analysis/<date_str>', methods=['POST'])
@login_required
def generate_analysis(date_str):
    """手动触发生成指定日期的AI分析报告"""
    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        flash('日期格式无效，请使用YYYY-MM-DD格式。', 'warning')
        return redirect(url_for('report.daily'))
    
    # 获取该日的食物记录
    food_records = FoodRecord.query.filter_by(
        user_id=current_user.id,
        date_added=selected_date
    ).all()
    
    if not food_records:
        flash('该日没有食物记录，无法生成分析报告。', 'warning')
        return redirect(url_for('report.daily', date=date_str))
    
    # 生成分析
    analysis_results = generate_daily_analysis(food_records)
    
    if analysis_results:
        # 缓存分析结果
        cache_analysis(current_user.id, selected_date, analysis_results)
        flash('营养分析报告已生成！', 'success')
    else:
        flash('无法生成分析报告，请稍后再试。', 'danger')
    
    return redirect(url_for('report.daily', date=date_str))

def generate_daily_analysis(food_records):
    """生成每日饮食分析报告"""
    try:
        # 检查是否有记录
        if not food_records:
            return None
        
        # 获取API密钥
        api_key = current_app.config['DEEPSEEK_API_KEY']
        if not api_key:
            current_app.logger.error("缺少DeepSeek API密钥，无法生成分析报告。")
            return None
        
        # 创建分析器
        current_app.logger.info(f"尝试创建DeepSeekAnalyzer，API KEY: {api_key[:5]}...")
        analyzer = DeepSeekAnalyzer(api_key=api_key)
        
        # 获取用户信息（如果有）
        user = food_records[0].user
        user_info = None
        if user.profile_completed():
            user_info = {
                'gender': user.gender,
                'age': user.age,
                'height': user.height,
                'weight': user.weight,
                'activity_level': user.activity_level
            }
            
            # 添加用户的饮食限制信息（如果有）
            if user.dietary_restrictions:
                user_info['dietary_restrictions'] = user.dietary_restrictions
        
        # 调用AI分析器生成报告
        current_app.logger.info(f"开始生成每日分析报告，食物记录数: {len(food_records)}")
        analysis_results = analyzer.generate_daily_report(food_records, user_info)
        return analysis_results
        
    except Exception as e:
        current_app.logger.error(f"生成分析报告时出错: {str(e)}")
        import traceback
        current_app.logger.error(f"错误详情: {traceback.format_exc()}")
        return {
            "analysis": f"无法生成分析报告。错误: {str(e)}",
            "recommendations": "暂时无法提供饮食建议。请稍后再试。"
        }

def get_cached_analysis(user_id, date):
    """从缓存中获取分析报告"""
    from app.models.report import NutritionAnalysis
    
    analysis = NutritionAnalysis.query.filter_by(
        user_id=user_id,
        date=date,
        report_type='daily'
    ).first()
    
    if analysis and analysis.content:
        try:
            return json.loads(analysis.content)
        except:
            return None
    
    return None

def cache_analysis(user_id, date, analysis_data):
    """缓存分析报告到数据库"""
    from app.models.report import NutritionAnalysis
    
    # 检查是否已存在
    existing = NutritionAnalysis.query.filter_by(
        user_id=user_id,
        date=date,
        report_type='daily'
    ).first()
    
    try:
        if existing:
            existing.content = json.dumps(analysis_data)
            existing.generated_at = datetime.now()
        else:
            analysis = NutritionAnalysis(
                user_id=user_id,
                date=date,
                report_type='daily',
                content=json.dumps(analysis_data),
                generated_at=datetime.now()
            )
            db.session.add(analysis)
        
        db.session.commit()
        return True
    except Exception as e:
        current_app.logger.error(f"缓存分析报告时出错: {str(e)}")
        db.session.rollback()
        return False

@report.route('/test_daily')
@login_required
def test_daily():
    """测试每日营养报告页面 - 使用默认数据"""
    # 使用默认数据
    selected_date = datetime.now().date()
    date_str = selected_date.strftime('%Y-%m-%d')
    
    # 创建默认的每日总计
    daily_totals = {
        'calories': 1800,
        'protein': 75,
        'fat': 60,
        'carbs': 200,
        'fiber': 25,
        'sugar': 30,
        'sodium': 1500
    }
    
    # 计算宏量营养素占比
    nutrient_percentages = {
        'protein': 17,  # (75*4)/1800*100
        'carbs': 44,    # (200*4)/1800*100
        'fat': 30       # (60*9)/1800*100
    }
    
    # 默认分析结果
    analysis_results = {
        'analysis': '这是一个测试分析报告。您的饮食基本均衡，但可以适当增加蛋白质的摄入。',
        'recommendations': '建议增加蛋白质食物，如鸡胸肉、鱼类、豆腐等。减少精制碳水化合物的摄入。'
    }
    
    # 默认食物记录
    food_records = []
    
    # 默认卡路里目标
    calorie_goal = 2000
    
    return render_template('report/daily_report.html',
                          selected_date=selected_date,
                          date_str=date_str,
                          food_records=food_records,
                          daily_totals=daily_totals,
                          nutrient_percentages=nutrient_percentages,
                          analysis_results=analysis_results,
                          calorie_goal=calorie_goal,
                          timedelta=timedelta)

@report.route('/simple_test')
@login_required
def simple_test():
    """极简测试页面 - 最少的数据"""
    selected_date = datetime.now().date()
    daily_totals = {
        'calories': 0, 
        'protein': 0, 
        'fat': 0, 
        'carbs': 0,
        'fiber': 0,
        'sugar': 0,
        'sodium': 0
    }
    nutrient_percentages = {'protein': 0, 'carbs': 0, 'fat': 0}
    food_records = []
    
    return render_template('report/simple_test.html',
                          selected_date=selected_date,
                          daily_totals=daily_totals,
                          nutrient_percentages=nutrient_percentages,
                          food_records=food_records)

@report.route('/suggestions')
@login_required
def suggestions():
    """提供个性化的饮食建议页面"""
    try:
        # 检查用户是否已完善个人信息
        if not current_user.is_profile_complete():
            missing_fields = []
            if not current_user.gender:
                missing_fields.append('性别')
            if not current_user.age:
                missing_fields.append('年龄')
            if not current_user.height:
                missing_fields.append('身高')
            if not current_user.weight:
                missing_fields.append('体重')
            if not current_user.target_weight:
                missing_fields.append('目标体重')
            if not current_user.activity_level:
                missing_fields.append('活动水平')
            if not current_user.goal:
                missing_fields.append('体重目标')
                
            flash(f'请先完善您的个人信息: {", ".join(missing_fields)}，以便获取更准确的饮食建议', 'warning')
            return redirect(url_for('auth.profile'))
        
        # 获取用户数据
        user = current_user
        
        # 计算用户的BMR和每日卡路里需求
        bmr = user.calculate_bmr()
        tdee = user.calculate_tdee()
        daily_calories = user.calculate_daily_calories()
        
        # 检查计算结果
        if not bmr or not tdee or not daily_calories:
            flash('无法计算您的能量需求，请确保您的个人资料数据正确', 'warning')
            return redirect(url_for('auth.profile'))
        
        # 计算BMI值
        bmi = user.weight / ((user.height / 100) ** 2)
        
        # 确定BMI状态
        if bmi < 18.5:
            bmi_status = '偏瘦'
        elif bmi < 24:
            bmi_status = '正常'
        elif bmi < 28:
            bmi_status = '超重'
        else:
            bmi_status = '肥胖'
        
        # 用户状态信息
        status = {
            'bmr': int(bmr),
            'tdee': int(tdee),
            'daily_calories': int(daily_calories),
            'bmi': round(bmi, 1),
            'bmi_status': bmi_status
        }
        
        # 尝试使用AI生成饮食建议
        try:
            # 先尝试从缓存获取
            cached_suggestions = get_cached_suggestions(user.id)
            
            # 检查缓存是否存在且仍然有效
            if cached_suggestions and is_suggestions_valid(cached_suggestions, user):
                suggestions = {
                    'status': status,
                    'general_advice': cached_suggestions.get('general_advice', ''),
                    'meal_suggestions': cached_suggestions.get('meal_suggestions', {})
                }
                # 渲染建议页面
                return render_template('report/suggestions.html', suggestions=suggestions)
            
            # 如果缓存不存在或已失效，重新生成
            ai_suggestions = generate_ai_meal_suggestions(user, daily_calories, bmi_status)
            if ai_suggestions:
                # 缓存新生成的建议
                cache_suggestions(user.id, ai_suggestions)
                
                # 组装建议数据
                suggestions = {
                    'status': status,
                    'general_advice': ai_suggestions.get('general_advice', ''),
                    'meal_suggestions': ai_suggestions.get('meal_suggestions', {})
                }
                # 渲染建议页面
                return render_template('report/suggestions.html', suggestions=suggestions)
        except Exception as e:
            current_app.logger.error(f"AI建议生成错误: {str(e)}")
            current_app.logger.error(traceback.format_exc())
            flash('使用AI生成饮食建议时出错，将使用基本建议: ' + str(e), 'warning')
        
        # 如果AI生成失败，使用原有方法作为后备
        general_advice = generate_general_advice(user, bmi, bmi_status)
        meal_suggestions = generate_meal_suggestions(user, daily_calories, bmi_status)
        
        # 组装建议数据
        suggestions = {
            'status': status,
            'general_advice': general_advice,
            'meal_suggestions': meal_suggestions
        }
        
        # 渲染建议页面
        return render_template('report/suggestions.html', suggestions=suggestions)
    
    except Exception as e:
        # 记录错误
        current_app.logger.error(f"建议生成错误: {str(e)}")
        import traceback
        current_app.logger.error(traceback.format_exc())
        flash('生成饮食建议时出错，请稍后重试: ' + str(e), 'danger')
        return redirect(url_for('main.index'))

def generate_ai_meal_suggestions(user, daily_calories, bmi_status):
    """
    使用AI生成个性化饮食建议
    
    Args:
        user: 用户对象
        daily_calories: 每日推荐卡路里
        bmi_status: BMI状态描述
    
    Returns:
        包含建议内容的字典
    """
    # 获取API密钥
    api_key = current_app.config['DEEPSEEK_API_KEY']
    if not api_key:
        current_app.logger.error("缺少DeepSeek API密钥，无法生成饮食建议。")
        return None
    
    # 创建AI分析器
    analyzer = DeepSeekAnalyzer(api_key=api_key)
    
    # 准备用户信息
    user_info = {
        'gender': user.gender,
        'age': user.age,
        'height': user.height,
        'weight': user.weight,
        'target_weight': user.target_weight,
        'activity_level': user.activity_level,
        'goal': user.goal,
        'daily_calories': daily_calories,
        'bmi': user.weight / ((user.height / 100) ** 2),
        'bmi_status': bmi_status
    }
    
    # 添加用户的饮食限制信息
    if user.dietary_restrictions:
        user_info['dietary_restrictions'] = user.dietary_restrictions
    
    try:
        # 构建API请求
        prompt = f"""
        请根据以下用户信息生成个性化饮食建议和餐食计划:
        
        用户信息:
        {json.dumps(user_info, ensure_ascii=False)}
        
        需要生成的内容包括:
        1. 基于用户BMI和健康目标的一般性饮食建议(general_advice)
        2. 具体餐食建议(meal_suggestions)，包括:
           - 早餐(breakfast)
           - 午餐(lunch)
           - 晚餐(dinner)
           - 零食(snacks)
           - 饮品(drinks)
           
        请特别注意：如果用户信息中包含"dietary_restrictions"(饮食限制)字段，必须严格考虑这些限制。例如：
        - 对于乳制品过敏/乳糖不耐受：严格避免推荐任何含乳制品的食物，提供适当的替代品建议
        - 对于素食者：只推荐符合素食要求的食物
        - 对于无麸质饮食：避免含麸质食物，推荐安全替代品
        
        请返回以下格式的JSON数据:
        {{
            "general_advice": "一般性饮食建议，使用HTML格式，可以包含<br>、<strong>等标签，使文本更美观",
            "meal_suggestions": {{
                "breakfast": "早餐建议，使用HTML格式，可包含颜色等样式",
                "lunch": "午餐建议，使用HTML格式",
                "dinner": "晚餐建议，使用HTML格式",
                "snacks": "零食建议，使用HTML格式",
                "drinks": "饮品建议，使用HTML格式"
            }}
        }}
        
        每个餐食建议应包含:
        1. 推荐热量(如 早餐约500卡路里)
        2. 食物搭配建议(2-3个选项)
        3. 相关营养小贴士
        
        建议采用彩色文本增强可读性，可参考这些样式:
        - 蛋白质食物: <span style='color:#007bff'>蓝色</span>
        - 碳水化合物: <span style='color:#28a745'>绿色</span>
        - 蔬菜水果: <span style='color:#20c997'>青色</span>
        - 健康脂肪: <span style='color:#fd7e14'>橙色</span>
        
        只返回JSON数据，不要包含其他文字说明。
        """
        
        # 调用DeepSeek API
        current_app.logger.info("发送请求到DeepSeek API生成饮食建议...")
        response = analyzer.client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是一个专业的营养师，擅长创建个性化的健康饮食计划。必须特别注意用户的饮食限制，如乳制品过敏/乳糖不耐受、素食、无麸质等，为这些用户提供安全且有针对性的食物替代建议，绝不推荐可能引起过敏或不适的食物。对于乳制品过敏者，避免推荐任何含乳制品的食物，并提供合适的植物性替代品。回答要分段清晰，使用HTML格式增强可读性。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=3000,
            response_format={"type": "json_object"}
        )
        
        # 解析返回结果
        content = response.choices[0].message.content
        current_app.logger.info(f"收到API响应: {content[:100]}...")
        
        suggestions_data = json.loads(content)
        current_app.logger.info("成功生成AI饮食建议")
        
        return suggestions_data
        
    except Exception as e:
        current_app.logger.error(f"AI饮食建议生成错误: {str(e)}")
        current_app.logger.error(f"错误详情: {traceback.format_exc()}")
        # 失败时返回None，由调用方使用后备方案
        return None

def generate_general_advice(user, bmi, bmi_status):
    """生成基于用户信息的一般性饮食建议"""
    advice = ""
    
    # 根据BMI状态生成不同的建议
    if bmi_status == '偏瘦':
        advice += "您的BMI指数显示您体重偏轻。<br><br>"
        advice += "• 建议适当增加高质量蛋白质和健康脂肪的摄入。<br>"
        advice += "• 每天应保证三餐规律，并适当增加加餐。<br>"
        advice += "• 多摄入坚果、牛奶、鸡蛋、豆制品等营养丰富的食物。<br>"
        advice += "• 适当进行力量训练，帮助肌肉生长。<br>"
    elif bmi_status == '正常':
        advice += "您的BMI指数在正常范围内，继续保持健康的饮食习惯。<br><br>"
        advice += "• 保持均衡饮食，摄入多样化的食物。<br>"
        advice += "• 注意控制精制糖和加工食品的摄入。<br>"
        advice += "• 每日保证足够的水分摄入，建议1.5-2升。<br>"
        advice += "• 坚持规律运动，维持健康体重。<br>"
    elif bmi_status == '超重':
        advice += "您的BMI指数显示您体重超标。<br><br>"
        advice += "• 适当控制总热量摄入，减少高糖高脂食物。<br>"
        advice += "• 增加蔬菜水果摄入，提高膳食纤维含量。<br>"
        advice += "• 选择瘦肉、低脂奶制品，控制动物脂肪摄入。<br>"
        advice += "• 规律运动，建议每周进行150分钟中等强度有氧运动。<br>"
    else:  # 肥胖
        advice += "您的BMI指数显示您处于肥胖状态，需要认真调整饮食结构。<br><br>"
        advice += "• 严格控制总热量摄入，制定科学合理的减重计划。<br>"
        advice += "• 大幅减少精制碳水化合物和饱和脂肪摄入。<br>"
        advice += "• 增加蛋白质和膳食纤维，保持更久的饱腹感。<br>"
        advice += "• 建议在医生或营养师指导下进行饮食调整。<br>"
        advice += "• 每天坚持30-60分钟有氧运动，配合力量训练。<br>"
    
    # 根据用户目标增加建议
    if user.goal == 'lose':
        advice += "<br>针对您的减重目标，额外建议：<br>"
        advice += "• 营造热量赤字，每天摄入比消耗少300-500卡路里。<br>"
        advice += "• 选择低热量高营养密度的食物。<br>"
        advice += "• 减少进食频率，避免夜间进食。<br>"
        advice += "• 重视蛋白质摄入，保护肌肉组织。<br>"
    elif user.goal == 'gain':
        advice += "<br>针对您的增重目标，额外建议：<br>"
        advice += "• 适当增加总热量摄入，保持热量盈余。<br>"
        advice += "• 提高蛋白质摄入，建议每公斤体重1.6-2.2克蛋白质。<br>"
        advice += "• 训练前后合理补充碳水化合物和蛋白质。<br>"
        advice += "• 保证充足的睡眠，促进肌肉恢复和生长。<br>"
    elif user.goal == 'maintain':
        advice += "<br>针对您的体重维持目标，额外建议：<br>"
        advice += "• 保持多样化的饮食，摄入各类营养素。<br>"
        advice += "• 控制加工食品和精制糖的摄入。<br>"
        advice += "• 每天饮用足够的水，保持良好水分平衡。<br>"
        advice += "• 规律作息，保证7-8小时优质睡眠。<br>"
    
    # 根据饮食限制增加建议
    if user.dietary_restrictions:
        advice += "<br>考虑到您的饮食限制（" + user.dietary_restrictions + "），建议：<br>"
        if '素食' in user.dietary_restrictions:
            advice += "• 确保摄入足够的植物蛋白质来源，如豆类、坚果等。<br>"
            advice += "• 考虑补充维生素B12和铁质。<br>"
        if '无麸质' in user.dietary_restrictions:
            advice += "• 选择天然无麸质的食物，如米饭、土豆、玉米等。<br>"
            advice += "• 注意隐藏麸质成分，如酱油、调味品中可能含有麸质。<br>"
        if '乳糖不耐' in user.dietary_restrictions:
            advice += "• 选择无乳糖或植物基奶制品。<br>"
            advice += "• 注意补充钙质和维生素D。<br>"
        if '奶制品过敏' in user.dietary_restrictions or '乳制品过敏' in user.dietary_restrictions:
            advice += "• <span style='color:#dc3545'>完全避免所有奶制品</span>，包括牛奶、奶酪、黄油、酸奶等。<br>"
            advice += "• 选择植物性替代品，如豆奶、杏仁奶、燕麦奶或椰奶。<br>"
            advice += "• 从非乳来源补充钙质，如深绿色蔬菜、强化豆制品、小鱼干或芝麻。<br>"
            advice += "• 阅读食品标签，注意隐藏的乳制品成分，如乳清、酪蛋白、乳糖等。<br>"
            advice += "• 外出就餐时告知服务员您的过敏情况，确保食物不含乳制品。<br>"
    
    return advice

def generate_meal_suggestions(user, daily_calories, bmi_status):
    """生成各餐饮食建议，使用更友好的格式"""
    
    # 计算各餐热量分配
    breakfast_calories = int(daily_calories * 0.25)  # 25%
    lunch_calories = int(daily_calories * 0.35)      # 35%
    dinner_calories = int(daily_calories * 0.30)     # 30%
    snack_calories = int(daily_calories * 0.10)      # 10%
    
    # 早餐建议
    breakfast = f"<strong>🍳 建议热量：</strong>约{breakfast_calories}卡路里<br><br>"
    breakfast += "<strong>👇 推荐搭配：</strong><br>"
    
    if user.goal == 'lose':
        breakfast += "• <span style='color:#28a745'>全麦面包</span>配<span style='color:#007bff'>鸡蛋白</span>（去掉蛋黄可减少热量）<br>"
        breakfast += "• <span style='color:#28a745'>燕麦粥</span>搭配少量<span style='color:#fd7e14'>坚果</span>和<span style='color:#20c997'>新鲜水果</span><br>"
        breakfast += "• <span style='color:#007bff'>希腊酸奶</span>配少量<span style='color:#fd7e14'>蜂蜜</span>和<span style='color:#20c997'>水果</span><br>"
    elif user.goal == 'gain':
        breakfast += "• <span style='color:#28a745'>全麦吐司</span>配2-3个<span style='color:#007bff'>全蛋</span>和<span style='color:#fd7e14'>牛油果</span><br>"
        breakfast += "• <span style='color:#007bff'>高蛋白燕麦粥</span>（加入蛋白粉）配<span style='color:#20c997'>香蕉</span>和<span style='color:#fd7e14'>坚果</span><br>"
        breakfast += "• <span style='color:#007bff'>蛋白质煎饼</span>配<span style='color:#fd7e14'>花生酱</span>和<span style='color:#20c997'>浆果</span><br>"
    else:  # maintain
        breakfast += "• <span style='color:#28a745'>全麦吐司</span>配<span style='color:#007bff'>鸡蛋</span>和<span style='color:#20c997'>蔬菜</span><br>"
        breakfast += "• <span style='color:#007bff'>希腊酸奶</span>配<span style='color:#20c997'>水果</span>和<span style='color:#fd7e14'>坚果</span><br>"
        breakfast += "• <span style='color:#28a745'>燕麦粥</span>配<span style='color:#007bff'>牛奶</span>和少量<span style='color:#fd7e14'>干果</span><br>"
    
    breakfast += "<br><strong>💡 小贴士：</strong>早餐选择高纤维、高蛋白的食物，能提供持久能量，保持饱腹感。"
    
    # 午餐建议
    lunch = f"<strong>🍲 建议热量：</strong>约{lunch_calories}卡路里<br><br>"
    lunch += "<strong>👇 推荐搭配：</strong><br>"
    
    if user.goal == 'lose':
        lunch += "• <span style='color:#20c997'>蔬菜沙拉</span>配<span style='color:#007bff'>烤鸡胸肉</span>，使用少量<span style='color:#fd7e14'>橄榄油</span>和柠檬汁调味<br>"
        lunch += "• <span style='color:#28a745'>藜麦碗</span>配<span style='color:#007bff'>豆类</span>、<span style='color:#20c997'>蔬菜</span>和少量<span style='color:#fd7e14'>健康脂肪</span><br>"
        lunch += "• <span style='color:#20c997'>蔬菜汤</span>配<span style='color:#28a745'>全麦面包片</span>和少量<span style='color:#007bff'>瘦肉</span><br>"
    elif user.goal == 'gain':
        lunch += "• <span style='color:#28a745'>糙米/意面</span>配大份<span style='color:#007bff'>烤鸡胸或鱼</span>和<span style='color:#20c997'>蔬菜</span><br>"
        lunch += "• <span style='color:#28a745'>全麦三明治</span>配大份<span style='color:#007bff'>瘦肉</span>、<span style='color:#007bff'>鸡蛋</span>和<span style='color:#fd7e14'>牛油果</span><br>"
        lunch += "• <span style='color:#007bff'>高蛋白沙拉碗</span>：<span style='color:#007bff'>鸡胸肉/金枪鱼</span>、<span style='color:#28a745'>藜麦</span>、<span style='color:#007bff'>豆类</span>和各种<span style='color:#20c997'>蔬菜</span><br>"
    else:  # maintain
        lunch += "• <span style='color:#20c997'>蔬菜沙拉</span>配适量<span style='color:#007bff'>蛋白质</span>（鸡肉、鱼、豆腐等）<br>"
        lunch += "• <span style='color:#28a745'>全麦三明治</span>配<span style='color:#20c997'>蔬菜</span>和<span style='color:#007bff'>瘦肉</span><br>"
        lunch += "• <span style='color:#28a745'>混合谷物碗</span>配<span style='color:#20c997'>蔬菜</span>和适量<span style='color:#007bff'>蛋白质</span><br>"
    
    lunch += "<br><strong>💡 小贴士：</strong>午餐应包含多样化的营养，保持碳水、蛋白质和脂肪的平衡，提供整个下午所需的能量。"
    
    # 晚餐建议
    dinner = f"<strong>🍽️ 建议热量：</strong>约{dinner_calories}卡路里<br><br>"
    dinner += "<strong>👇 推荐搭配：</strong><br>"
    
    if user.goal == 'lose':
        dinner += "• <span style='color:#007bff'>烤鱼</span>配<span style='color:#20c997'>蒸/烤蔬菜</span>，少量<span style='color:#28a745'>糙米</span><br>"
        dinner += "• <span style='color:#20c997'>蔬菜</span>炒<span style='color:#007bff'>豆腐</span>（少油）配少量<span style='color:#28a745'>糙米</span>或<span style='color:#28a745'>藜麦</span><br>"
        dinner += "• <span style='color:#007bff'>瘦肉</span><span style='color:#20c997'>蔬菜汤</span>配小份<span style='color:#28a745'>全麦面包</span><br>"
    elif user.goal == 'gain':
        dinner += "• 大份<span style='color:#007bff'>烤肉/鱼</span>配<span style='color:#28a745'>糙米</span>和<span style='color:#20c997'>蔬菜</span><br>"
        dinner += "• <span style='color:#28a745'>全麦意面</span>配<span style='color:#007bff'>瘦肉酱</span>和<span style='color:#20c997'>蔬菜</span><br>"
        dinner += "• <span style='color:#007bff'>高蛋白锅</span>：<span style='color:#007bff'>鸡肉/牛肉</span>、<span style='color:#007bff'>豆类</span>、<span style='color:#20c997'>蔬菜</span>和少量<span style='color:#28a745'>谷物</span><br>"
    else:  # maintain
        dinner += "• <span style='color:#007bff'>烤鱼/鸡肉</span>配<span style='color:#20c997'>蔬菜</span>和适量<span style='color:#28a745'>全谷物</span><br>"
        dinner += "• <span style='color:#007bff'>豆类</span>和<span style='color:#20c997'>蔬菜炖菜</span>配少量<span style='color:#28a745'>糙米</span><br>"
        dinner += "• <span style='color:#20c997'>蔬菜沙拉</span>配适量<span style='color:#007bff'>蛋白质</span><br>"
    
    dinner += "<br><strong>💡 小贴士：</strong>晚餐应选择易消化的食物，注意减少过多的碳水化合物，增加优质蛋白质和膳食纤维的摄入。"
    
    # 零食建议
    snacks = f"<strong>🍌 建议热量：</strong>约{snack_calories}卡路里<br><br>"
    snacks += "<strong>👇 推荐选择：</strong><br>"
    
    if user.goal == 'lose':
        snacks += "• <span style='color:#20c997'>胡萝卜条</span>配少量<span style='color:#007bff'>鹰嘴豆泥</span><br>"
        snacks += "• 小份<span style='color:#007bff'>希腊酸奶</span><br>"
        snacks += "• 一小把<span style='color:#fd7e14'>坚果</span>（约10-15粒）<br>"
        snacks += "• <span style='color:#20c997'>苹果或梨</span>等低糖水果<br>"
    elif user.goal == 'gain':
        snacks += "• <span style='color:#007bff'>蛋白质奶昔</span>配<span style='color:#20c997'>香蕉</span><br>"
        snacks += "• <span style='color:#007bff'>希腊酸奶</span>配<span style='color:#20c997'>水果</span>和<span style='color:#fd7e14'>蜂蜜</span><br>"
        snacks += "• <span style='color:#fd7e14'>花生酱</span><span style='color:#28a745'>吐司</span><br>"
        snacks += "• 一把混合<span style='color:#fd7e14'>坚果和干果</span><br>"
    else:  # maintain
        snacks += "• <span style='color:#20c997'>新鲜水果</span><br>"
        snacks += "• 少量<span style='color:#fd7e14'>坚果或种子</span><br>"
        snacks += "• <span style='color:#007bff'>酸奶</span>配少量<span style='color:#28a745'>谷物</span><br>"
        snacks += "• <span style='color:#20c997'>蔬菜条</span>配<span style='color:#007bff'>鹰嘴豆泥</span><br>"
    
    snacks += "<br><strong>💡 小贴士：</strong>选择健康零食可以保持血糖稳定，避免过度饥饿导致的过量进食。在两餐之间适当补充能量。"
    
    # 饮品建议
    drinks = "<strong>🥤 推荐饮品：</strong><br><br>"
    drinks += "• <span style='color:#007bff'>💧 水</span>是最佳选择，建议每天至少6-8杯<br>"
    drinks += "• <span style='color:#28a745'>🍵 无糖绿茶或红茶</span><br>"
    drinks += "• <span style='color:#6c757d'>☕ 少量黑咖啡</span>（不加糖和奶油）<br>"
    
    if user.goal == 'lose':
        drinks += "• ⚠️ <span style='color:#dc3545'>建议避免含糖饮料、果汁和酒精</span><br>"
        drinks += "• <span style='color:#17a2b8'>🍋 柠檬水或薄荷水</span>可以增加口感<br>"
    elif user.goal == 'gain':
        drinks += "• <span style='color:#007bff'>🥛 训练后可饮用蛋白质奶昔</span><br>"
        drinks += "• <span style='color:#17a2b8'>🧪 适量无糖运动饮料</span>补充电解质<br>"
    else:  # maintain
        drinks += "• <span style='color:#28a745'>🍵 草本茶</span>如洋甘菊茶、薄荷茶<br>"
        drinks += "• <span style='color:#fd7e14'>🍊 偶尔少量饮用鲜榨果汁</span>（无添加糖）<br>"
    
    drinks += "<br><strong>💡 小贴士：</strong>充足的水分对新陈代谢、消化和皮肤健康至关重要。尽量减少含糖饮料的摄入，增加纯净水的饮用量。"
    
    # 组装所有餐食建议
    meal_suggestions = {
        'breakfast': breakfast,
        'lunch': lunch,
        'dinner': dinner,
        'snacks': snacks,
        'drinks': drinks
    }
    
    return meal_suggestions

def is_suggestions_valid(cached_suggestions, user):
    """
    检查缓存的建议是否仍然有效
    
    条件:
    1. 缓存包含必要的字段
    2. 缓存的生成时间在7天内
    3. 用户信息没有发生重大变化
    
    Args:
        cached_suggestions: 缓存的建议数据
        user: 当前用户对象
        
    Returns:
        布尔值，表示缓存是否有效
    """
    # 检查缓存数据完整性
    if not cached_suggestions or 'generated_at' not in cached_suggestions:
        return False
    
    # 检查缓存时间是否超过7天
    generated_at = datetime.strptime(cached_suggestions['generated_at'], '%Y-%m-%d %H:%M:%S')
    if (datetime.now() - generated_at).days > 7:
        return False
    
    # 检查用户关键信息是否有变化
    if 'user_data' not in cached_suggestions:
        return False
        
    user_data = cached_suggestions['user_data']
    
    # 检查关键数据是否有变化
    if (user_data.get('weight') != user.weight or
        user_data.get('height') != user.height or
        user_data.get('goal') != user.goal or
        user_data.get('dietary_restrictions') != user.dietary_restrictions):
        return False
    
    return True

def get_cached_suggestions(user_id):
    """
    从数据库获取缓存的饮食建议
    
    Args:
        user_id: 用户ID
        
    Returns:
        缓存的建议数据，如果不存在则返回None
    """
    from app.models.report import NutritionAnalysis
    
    analysis = NutritionAnalysis.query.filter_by(
        user_id=user_id,
        report_type='suggestions'
    ).order_by(NutritionAnalysis.generated_at.desc()).first()
    
    if analysis and analysis.content:
        try:
            return json.loads(analysis.content)
        except:
            return None
    
    return None

def cache_suggestions(user_id, suggestions_data):
    """
    缓存饮食建议到数据库
    
    Args:
        user_id: 用户ID
        suggestions_data: 建议数据
        
    Returns:
        布尔值，表示操作是否成功
    """
    from app.models.report import NutritionAnalysis
    from app.models.user import User
    
    # 获取用户信息
    user = User.query.get(user_id)
    if not user:
        return False
    
    # 添加缓存元数据
    enhanced_data = suggestions_data.copy()
    enhanced_data['generated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    enhanced_data['user_data'] = {
        'weight': user.weight,
        'height': user.height,
        'goal': user.goal,
        'dietary_restrictions': user.dietary_restrictions
    }
    
    try:
        # 检查是否已存在
        existing = NutritionAnalysis.query.filter_by(
            user_id=user_id,
            report_type='suggestions'
        ).first()
        
        if existing:
            existing.content = json.dumps(enhanced_data)
            existing.generated_at = datetime.now()
        else:
            analysis = NutritionAnalysis(
                user_id=user_id,
                date=datetime.now().date(),
                report_type='suggestions',
                content=json.dumps(enhanced_data),
                generated_at=datetime.now()
            )
            db.session.add(analysis)
        
        db.session.commit()
        return True
    except Exception as e:
        current_app.logger.error(f"缓存饮食建议时出错: {str(e)}")
        db.session.rollback()
        return False

@report.route('/clear_suggestions_cache', methods=['POST'])
@login_required
def clear_suggestions_cache():
    """清除用户的饮食建议缓存并重新生成"""
    try:
        from app.models.report import NutritionAnalysis
        
        # 查找并删除该用户的饮食建议
        analysis = NutritionAnalysis.query.filter_by(
            user_id=current_user.id,
            report_type='suggestions'
        ).first()
        
        if analysis:
            db.session.delete(analysis)
            db.session.commit()
            flash('饮食建议缓存已清除，正在重新生成...', 'info')
        else:
            flash('没有找到缓存的饮食建议。', 'info')
            
        return redirect(url_for('report.suggestions'))
        
    except Exception as e:
        current_app.logger.error(f"清除饮食建议缓存时出错: {str(e)}")
        flash(f'清除缓存时出错: {str(e)}', 'danger')
        return redirect(url_for('report.suggestions'))

@report.route('/clear_analysis_cache/<date_str>', methods=['POST'])
@login_required
def clear_analysis_cache(date_str):
    """清除特定日期的分析报告缓存"""
    try:
        from app.models.report import NutritionAnalysis
        
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # 查找并删除该日期的分析报告
        analysis = NutritionAnalysis.query.filter_by(
            user_id=current_user.id,
            date=selected_date,
            report_type='daily'
        ).first()
        
        if analysis:
            db.session.delete(analysis)
            db.session.commit()
            flash('营养分析缓存已清除，正在重新生成分析报告...', 'info')
            
            # 重新生成分析
            food_records = FoodRecord.query.filter_by(
                user_id=current_user.id,
                date_added=selected_date
            ).all()
            
            if food_records:
                analysis_results = generate_daily_analysis(food_records)
                if analysis_results:
                    cache_analysis(current_user.id, selected_date, analysis_results)
                    flash('新的营养分析报告已生成！', 'success')
        else:
            flash('没有找到该日期的营养分析缓存。', 'info')
            
        return redirect(url_for('report.daily', date=date_str))
        
    except Exception as e:
        current_app.logger.error(f"清除分析缓存时出错: {str(e)}")
        flash(f'清除缓存时出错: {str(e)}', 'danger')
        return redirect(url_for('report.daily', date=date_str))

@report.route('/clear_weekly_cache', methods=['POST'])
@login_required
def clear_weekly_cache():
    """清除周报告缓存并重新生成分析"""
    try:
        from app.models.report import NutritionAnalysis
        
        # 获取请求参数中的日期范围
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        
        if not start_date_str or not end_date_str:
            # 如果没有提供日期范围，默认使用当前的一周
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=6)
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
        else:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        # 构建缓存键
        cache_key = f"{start_date_str}_{end_date_str}"
        
        # 查找并删除对应的周报告缓存
        analysis = NutritionAnalysis.query.filter_by(
            user_id=current_user.id,
            content_key=cache_key,
            report_type='weekly'
        ).first()
        
        if analysis:
            db.session.delete(analysis)
            db.session.commit()
            flash('周报告缓存已清除，正在刷新分析数据...', 'success')
        else:
            # 如果没有找到缓存，仍然重新生成一次
            flash('创建新的周报告分析...', 'info')
        
        # 重定向回周报告页面，带上相同的日期范围
        return redirect(url_for('report.weekly', start_date=start_date_str, end_date=end_date_str))
        
    except Exception as e:
        current_app.logger.error(f"清除周报告缓存时出错: {str(e)}")
        flash(f'清除缓存时出错: {str(e)}', 'danger')
        return redirect(url_for('report.weekly'))

def get_cached_weekly_analysis(user_id, cache_key):
    """
    从缓存中获取周报告分析
    
    Args:
        user_id: 用户ID
        cache_key: 缓存键，由起始日期和结束日期组成
        
    Returns:
        缓存的周报告分析，如果不存在则返回None
    """
    from app.models.report import NutritionAnalysis
    
    # 使用cache_key作为date字段，以便唯一标识这个周期的报告
    cache_date = datetime.now().date()
    try:
        start_date, end_date = cache_key.split('_')
        if start_date:
            cache_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    except:
        # 如果解析出错，使用当前日期
        pass
        
    analysis = NutritionAnalysis.query.filter_by(
        user_id=user_id,
        date=cache_date,
        report_type='weekly',
        content_key=cache_key
    ).first()
    
    if analysis and analysis.content:
        try:
            return json.loads(analysis.content)
        except:
            return None
    
    return None

def cache_weekly_analysis(user_id, cache_key, analysis_data):
    """
    缓存周报告分析到数据库
    
    Args:
        user_id: 用户ID
        cache_key: 缓存键，由起始日期和结束日期组成
        analysis_data: 分析数据
        
    Returns:
        布尔值，表示操作是否成功
    """
    from app.models.report import NutritionAnalysis
    
    # 使用cache_key中的起始日期作为date字段
    cache_date = datetime.now().date()
    try:
        start_date, end_date = cache_key.split('_')
        if start_date:
            cache_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    except:
        # 如果解析出错，使用当前日期
        pass
    
    try:
        # 检查是否已存在
        existing = NutritionAnalysis.query.filter_by(
            user_id=user_id,
            date=cache_date,
            report_type='weekly',
            content_key=cache_key
        ).first()
        
        if existing:
            existing.content = json.dumps(analysis_data)
            existing.generated_at = datetime.now()
        else:
            analysis = NutritionAnalysis(
                user_id=user_id,
                date=cache_date,
                report_type='weekly',
                content_key=cache_key,
                content=json.dumps(analysis_data),
                generated_at=datetime.now()
            )
            db.session.add(analysis)
        
        db.session.commit()
        return True
    except Exception as e:
        current_app.logger.error(f"缓存周报告分析时出错: {str(e)}")
        db.session.rollback()
        return False 