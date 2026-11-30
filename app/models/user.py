from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, time, timedelta

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    """用户模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    date_joined = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 个人资料信息
    gender = db.Column(db.String(10))
    age = db.Column(db.Integer)
    height = db.Column(db.Float)  # 身高（厘米）
    weight = db.Column(db.Float)  # 体重（千克）
    target_weight = db.Column(db.Float)  # 目标体重（千克）
    activity_level = db.Column(db.String(20))  # 活动水平
    
    # 新增字段
    goal = db.Column(db.String(20))  # 目标（减肥/增肌/维持）
    dietary_restrictions = db.Column(db.Text)  # 饮食限制（过敏、素食等）
    
    # 关联关系
    food_records = db.relationship('FoodRecord', backref='user', lazy=True)
    weight_records = db.relationship('WeightRecord', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def profile_completed(self):
        """检查用户是否完成了个人资料的填写"""
        return all([self.gender, self.age, self.height, self.weight, self.activity_level, self.target_weight])
    
    def is_profile_complete(self):
        """检查用户是否完成了个人资料的填写"""
        return all([self.gender, self.age, self.height, self.weight, 
                   self.activity_level, self.target_weight, self.goal])
    
    def calculate_bmr(self):
        """计算基础代谢率 (BMR)"""
        if not self.is_profile_complete():
            return None
            
        if self.gender == 'male' or self.gender == '男':
            # 男性 BMR = 10 × 体重(kg) + 6.25 × 身高(cm) - 5 × 年龄 + 5
            bmr = 10 * self.weight + 6.25 * self.height - 5 * self.age + 5
        else:
            # 女性 BMR = 10 × 体重(kg) + 6.25 × 身高(cm) - 5 × 年龄 - 161
            bmr = 10 * self.weight + 6.25 * self.height - 5 * self.age - 161
            
        return round(bmr)
    
    def calculate_tdee(self):
        """计算每日总能量消耗 (TDEE)"""
        bmr = self.calculate_bmr()
        if not bmr:
            return None
            
        # 根据活动水平调整系数
        activity_multipliers = {
            'sedentary': 1.2,              # 久坐不动
            'lightly_active': 1.375,       # 轻度活跃
            'moderately_active': 1.55,     # 中度活跃
            'very_active': 1.725,          # 非常活跃
            'extra_active': 1.9            # 极度活跃
        }
        
        multiplier = activity_multipliers.get(self.activity_level, 1.2)
        tdee = bmr * multiplier
        
        return round(tdee)
        
    def calculate_daily_calories(self):
        """计算每日卡路里目标 (与calculate_calorie_goal相同，为保持API一致)"""
        return self.calculate_calorie_goal()
        
    def calculate_calorie_goal(self):
        """计算每日卡路里目标"""
        tdee = self.calculate_tdee()
        if not tdee:
            return None
        
        # 根据用户的目标调整卡路里
        if self.goal == 'lose':
            # 每日减少500卡路里，大约每周减少0.5千克
            return max(1200, tdee - 500)  # 不低于1200卡路里
        elif self.goal == 'gain':
            # 每日增加300卡路里
            return tdee + 300
        else:  # maintain
            return tdee
    
    def __repr__(self):
        return f"User('{self.username}', '{self.email}')"

class WeightRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    weight = db.Column(db.Float, nullable=False)  # 千克
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
    notes = db.Column(db.Text)
    
    def __repr__(self):
        return f"WeightRecord('{self.date}', '{self.weight}kg')"

# 水分记录模型
class WaterRecord(db.Model):
    """用户水分摄入记录"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount = db.Column(db.Integer, nullable=False)  # 水分量(毫升)
    record_date = db.Column(db.Date, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    @classmethod
    def get_daily_total(cls, user_id, date):
        """获取指定用户在指定日期的总水分摄入量"""
        records = cls.query.filter_by(user_id=user_id, record_date=date).all()
        return sum(record.amount for record in records) if records else 0 