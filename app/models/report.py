from app import db
from datetime import datetime

class NutritionAnalysis(db.Model):
    __tablename__ = 'nutrition_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    report_type = db.Column(db.String(20), nullable=False)  # 'daily', 'weekly'
    content_key = db.Column(db.String(50), nullable=True)  # 用于存储缓存键，如周报告的日期范围
    content = db.Column(db.Text, nullable=True)  # 存储JSON格式的分析结果
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    user = db.relationship('User', backref='nutrition_analyses')
    
    def __repr__(self):
        return f"NutritionAnalysis('{self.report_type}', '{self.date}', '{self.generated_at}')"
    
    @property
    def is_fresh(self):
        """检查分析报告是否是当天生成的"""
        if not self.generated_at:
            return False
        now = datetime.utcnow()
        return self.generated_at.date() == now.date()
    
    @property
    def formatted_date(self):
        """格式化日期为中文友好格式"""
        if not self.date:
            return ""
        return self.date.strftime('%Y年%m月%d日')
    
    @property
    def age_hours(self):
        """分析报告的生成时间与现在的小时差"""
        if not self.generated_at:
            return 0
        now = datetime.utcnow()
        diff = now - self.generated_at
        return round(diff.total_seconds() / 3600, 1) 