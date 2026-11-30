from app import db
from datetime import datetime

class FoodRecord(db.Model):
    __tablename__ = 'food_records'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    food_name = db.Column(db.String(100), nullable=False)
    portion = db.Column(db.Float, nullable=False)  # 食物份量
    unit = db.Column(db.String(20), nullable=False)  # 单位（克、杯等）
    meal_type = db.Column(db.String(20), nullable=False)  # 餐食类型（早餐、午餐、晚餐、零食）
    date_added = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
    time_added = db.Column(db.Time, nullable=False, default=datetime.utcnow().time)
    
    # 营养成分
    calories = db.Column(db.Float)
    protein = db.Column(db.Float)  # 蛋白质（克）
    fat = db.Column(db.Float)  # 脂肪（克）
    carbs = db.Column(db.Float)  # 碳水化合物（克）
    fiber = db.Column(db.Float)    # 纤维(g)
    sugar = db.Column(db.Float)    # 糖(g)
    sodium = db.Column(db.Float)   # 钠(mg)
    
    # 附加信息
    notes = db.Column(db.Text)
    ai_analyzed = db.Column(db.Boolean, default=False)  # 标记是否已经由AI分析
    image_path = db.Column(db.String(255))  # 食物图片的存储路径
    
    def __repr__(self):
        return f"FoodRecord('{self.food_name}', '{self.date_added}', '{self.meal_type}')"
    
    @property
    def formatted_date(self):
        return self.date_added.strftime('%Y-%m-%d')
    
    @property
    def formatted_time(self):
        return self.time_added.strftime('%H:%M')
    
    @property
    def has_nutrition_info(self):
        """检查是否已填写营养信息"""
        return all(getattr(self, attr) is not None for attr in ['calories', 'protein', 'fat', 'carbs'])
    
    @classmethod
    def get_daily_totals(cls, user_id, date):
        """获取指定日期的营养总和"""
        records = cls.query.filter_by(user_id=user_id, date_added=date).all()
        
        totals = {
            'calories': sum(record.calories for record in records if record.calories),
            'protein': sum(record.protein for record in records if record.protein),
            'fat': sum(record.fat for record in records if record.fat),
            'carbs': sum(record.carbs for record in records if record.carbs),
            'fiber': sum(record.fiber for record in records if record.fiber),
            'sugar': sum(record.sugar for record in records if record.sugar),
            'sodium': sum(record.sodium for record in records if record.sodium),
            'records_count': len(records)
        }
        
        return totals
    
    @classmethod
    def get_weekly_totals(cls, user_id, start_date, end_date):
        """获取指定周期的营养总和和平均值"""
        records = cls.query.filter_by(user_id=user_id).filter(
            cls.date_added >= start_date,
            cls.date_added <= end_date
        ).all()
        
        # 按日期分组
        days_data = {}
        for record in records:
            day_str = record.date_added.strftime('%Y-%m-%d')
            if day_str not in days_data:
                days_data[day_str] = {
                    'calories': 0,
                    'protein': 0,
                    'fat': 0,
                    'carbs': 0,
                    'fiber': 0,
                    'sugar': 0,
                    'sodium': 0,
                    'records_count': 0
                }
            
            days_data[day_str]['calories'] += record.calories or 0
            days_data[day_str]['protein'] += record.protein or 0
            days_data[day_str]['fat'] += record.fat or 0
            days_data[day_str]['carbs'] += record.carbs or 0
            days_data[day_str]['fiber'] += record.fiber or 0
            days_data[day_str]['sugar'] += record.sugar or 0
            days_data[day_str]['sodium'] += record.sodium or 0
            days_data[day_str]['records_count'] += 1
        
        # 计算总和和平均值
        days_count = len(days_data)
        if days_count == 0:
            return {
                'totals': {'calories': 0, 'protein': 0, 'fat': 0, 'carbs': 0, 'fiber': 0, 'sugar': 0, 'sodium': 0, 'records_count': 0},
                'averages': {'calories': 0, 'protein': 0, 'fat': 0, 'carbs': 0, 'fiber': 0, 'sugar': 0, 'sodium': 0, 'records_count': 0},
                'daily': days_data
            }
        
        totals = {
            'calories': sum(day['calories'] for day in days_data.values()),
            'protein': sum(day['protein'] for day in days_data.values()),
            'fat': sum(day['fat'] for day in days_data.values()),
            'carbs': sum(day['carbs'] for day in days_data.values()),
            'fiber': sum(day['fiber'] for day in days_data.values()),
            'sugar': sum(day['sugar'] for day in days_data.values()),
            'sodium': sum(day['sodium'] for day in days_data.values()),
            'records_count': sum(day['records_count'] for day in days_data.values())
        }
        
        averages = {
            'calories': round(totals['calories'] / days_count, 1),
            'protein': round(totals['protein'] / days_count, 1),
            'fat': round(totals['fat'] / days_count, 1),
            'carbs': round(totals['carbs'] / days_count, 1),
            'fiber': round(totals['fiber'] / days_count, 1),
            'sugar': round(totals['sugar'] / days_count, 1),
            'sodium': round(totals['sodium'] / days_count, 1),
            'records_count': round(totals['records_count'] / days_count, 1)
        }
        
        return {
            'totals': totals,
            'averages': averages,
            'daily': days_data
        }

class FoodSuggestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    suggestion_type = db.Column(db.String(20), nullable=False)  # 早餐、午餐、晚餐、加餐
    content = db.Column(db.Text, nullable=False)
    date_generated = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f"FoodSuggestion('{self.suggestion_type}', '{self.date_generated}')" 