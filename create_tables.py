import os
from app import create_app, db

# 导入所有模型
from app.models.user import User, WeightRecord, WaterRecord
from app.models.food import FoodRecord, FoodSuggestion
from app.models.report import NutritionAnalysis

app = create_app()
with app.app_context():
    # 打印数据库路径
    db_uri = app.config['SQLALCHEMY_DATABASE_URI']
    print(f"数据库URI: {db_uri}")
    
    if db_uri.startswith('sqlite:///'):
        db_path = db_uri.replace('sqlite:///', '')
        if os.path.exists(db_path):
            print(f"数据库文件位置: {os.path.abspath(db_path)}")
    
    # 打印已注册的模型
    print("\n已注册的模型:")
    for model in db.Model.__subclasses__():
        print(f"- {model.__name__} (表名: {model.__tablename__})")
    
    print("\n正在创建数据库表...")
    db.create_all()
    print("数据库表创建完成！")
    
    # 验证表是否存在
    engine = db.engine
    inspector = db.inspect(engine)
    tables = inspector.get_table_names()
    
    print("\n验证数据库中的表:")
    for table in tables:
        print(f"- {table}")
        
    if 'nutrition_analyses' in tables:
        print("\nnutrition_analyses表创建成功!")
    else:
        print("\n警告: nutrition_analyses表未创建!")

    # 打印已创建的模型
    for model in [User, FoodRecord, WaterRecord, NutritionAnalysis]:
        print(f"Model: {model.__name__}")
        
    print("Database initialization complete!") 