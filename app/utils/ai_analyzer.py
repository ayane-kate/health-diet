import json
import logging
import traceback
import httpx
from openai import OpenAI
from datetime import datetime

# 设置详细的日志
logger = logging.getLogger(__name__)

class DeepSeekAnalyzer:
    """使用DeepSeek模型进行食物营养分析的类"""
    
    def __init__(self, api_key=None, base_url="https://api.deepseek.com/v1"):
        """
        初始化DeepSeek分析器
        
        Args:
            api_key: DeepSeek API密钥
            base_url: DeepSeek API基础URL
        """
        self.api_key = api_key
        self.base_url = base_url
        self.client = None
        
        logger.info(f"初始化DeepSeekAnalyzer, API基础URL: {base_url}")
        
        # 如果API密钥为空，记录警告但不抛出异常
        if not api_key or api_key.strip() == "" or api_key == "你的DEEPSEEK_API_KEY":
            logger.warning("未提供API密钥，将使用模拟数据进行分析")
            return
        
        # 创建不使用代理的httpx客户端
        try:
            logger.info("创建OpenAI客户端...")
            # 创建不使用任何代理的httpx客户端
            http_client = httpx.Client(
                timeout=60.0, 
                follow_redirects=True
            )
            
            # 使用自定义http客户端创建OpenAI客户端
            self.client = OpenAI(
                api_key=api_key, 
                base_url=base_url,
                http_client=http_client  # 使用自定义HTTP客户端
            )
            logger.info("OpenAI客户端创建成功")
        except Exception as e:
            logger.error(f"创建OpenAI客户端失败: {str(e)}")
            logger.error(f"错误详情: {traceback.format_exc()}")
            # 不抛出异常，将在调用相关方法时处理
    
    def analyze_food(self, food_description):
        """
        分析食物的营养成分
        
        Args:
            food_description: 食物描述，包括名称、份量和单位
            
        Returns:
            包含营养成分的字典，如果分析失败则返回模拟数据
        """
        try:
            logger.info(f"分析食物: {food_description}")
            
            # 如果API客户端未初始化，则使用模拟数据
            if not self.client:
                logger.warning("API客户端未初始化，使用模拟数据")
                return self._get_mock_nutrition_data(food_description)
            
            # 构建API请求内容
            prompt = f"""
            请分析以下食物的营养成分，并返回JSON格式的数据:
            
            食物: {food_description}
            
            请返回以下格式的JSON数据:
            {{
                "calories": 总热量(千卡),
                "protein": 蛋白质含量(克),
                "fat": 脂肪含量(克),
                "carbs": 碳水化合物含量(克),
                "fiber": 膳食纤维含量(克),
                "sugar": 糖含量(克),
                "sodium": 钠含量(毫克)
            }}
            
            只返回JSON数据，不要包含其他文字说明。
            """
            
            # 调用DeepSeek API
            logger.info("发送请求到DeepSeek API...")
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是一个精确的食物营养分析专家，只返回准确的营养数据，以JSON格式呈现。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            # 解析返回结果
            content = response.choices[0].message.content
            logger.info(f"收到API响应: {content[:100]}...")
            
            nutrition_data = json.loads(content)
            
            logger.info(f"分析结果: {nutrition_data}")
            return nutrition_data
        
        except Exception as e:
            logger.error(f"食物分析错误: {str(e)}")
            logger.error(f"错误详情: {traceback.format_exc()}")
            # 使用模拟数据作为后备方案
            return self._get_mock_nutrition_data(food_description)
    
    def _get_mock_nutrition_data(self, food_description):
        """
        当API不可用时生成模拟的营养数据
        
        Args:
            food_description: 食物描述
            
        Returns:
            模拟的营养数据字典
        """
        logger.info(f"为食物生成模拟数据: {food_description}")
        
        # 根据食物描述中的关键词生成基本的模拟数据
        calories = 200
        protein = 10
        fat = 5
        carbs = 25
        fiber = 2
        sugar = 6
        sodium = 150
        
        # 简单的食物类型识别，根据描述调整数值
        food_name = food_description.lower()
        portion = 1.0
        
        # 尝试提取份量
        try:
            parts = food_description.split()
            for i, part in enumerate(parts):
                if part.isdigit() or part.replace('.', '', 1).isdigit():
                    portion = float(part)
                    break
        except:
            pass
        
        # 根据食物类型调整营养值
        if "米饭" in food_name or "面条" in food_name or "面包" in food_name:
            calories = 250 * portion
            protein = 5 * portion
            fat = 1 * portion
            carbs = 50 * portion
            fiber = 1 * portion
            sugar = 0.5 * portion
            sodium = 5 * portion
        elif "鸡肉" in food_name or "牛肉" in food_name or "猪肉" in food_name:
            calories = 200 * portion
            protein = 25 * portion
            fat = 10 * portion
            carbs = 0 * portion
            fiber = 0 * portion
            sugar = 0 * portion
            sodium = 70 * portion
        elif "鱼" in food_name or "虾" in food_name:
            calories = 150 * portion
            protein = 20 * portion
            fat = 7 * portion
            carbs = 0 * portion
            fiber = 0 * portion
            sugar = 0 * portion
            sodium = 60 * portion
        elif "蔬菜" in food_name or "菠菜" in food_name or "西兰花" in food_name:
            calories = 50 * portion
            protein = 3 * portion
            fat = 0.5 * portion
            carbs = 10 * portion
            fiber = 3 * portion
            sugar = 2 * portion
            sodium = 20 * portion
        elif "水果" in food_name or "苹果" in food_name or "香蕉" in food_name:
            calories = 80 * portion
            protein = 1 * portion
            fat = 0.3 * portion
            carbs = 20 * portion
            fiber = 3 * portion
            sugar = 15 * portion
            sodium = 2 * portion
        
        # 返回模拟数据
        return {
            "calories": round(calories, 1),
            "protein": round(protein, 1),
            "fat": round(fat, 1),
            "carbs": round(carbs, 1),
            "fiber": round(fiber, 1),
            "sugar": round(sugar, 1),
            "sodium": round(sodium, 1)
        }
    
    def generate_daily_report(self, food_records, user_info=None):
        """
        根据一天的食物记录生成营养报告
        
        Args:
            food_records: 包含当天所有食物记录的列表
            user_info: 用户信息字典，包括年龄、性别、身高、体重等
            
        Returns:
            包含分析和建议的字典
        """
        try:
            # 如果API客户端未初始化，则使用模拟数据
            if not self.client:
                logger.warning("API客户端未初始化，使用模拟报告数据")
                return self._get_mock_report(food_records, user_info)
            
            # 准备食物数据
            food_info = []
            for record in food_records:
                food_info.append({
                    "name": record.food_name,
                    "portion": record.portion,
                    "unit": record.unit,
                    "calories": record.calories,
                    "protein": record.protein,
                    "fat": record.fat,
                    "carbs": record.carbs,
                    "meal_type": record.meal_type
                })
            
            # 准备用户数据
            user_data = {}
            if user_info:
                user_data = user_info
            
            logger.info(f"为用户生成报告，食物记录数: {len(food_info)}")
            
            # 构建API请求
            prompt = f"""
            请基于以下信息分析用户的一日饮食情况，并提供针对性建议:
            
            用户信息:
            {json.dumps(user_data, ensure_ascii=False)}
            
            今日饮食记录:
            {json.dumps(food_info, ensure_ascii=False)}
            
            请特别注意：如果用户信息中包含"dietary_restrictions"(饮食限制)字段，必须在分析和建议中明确考虑这些限制。例如：
            - 对于乳制品过敏/乳糖不耐受：避免推荐任何含乳制品的食物，提供适当的替代品建议
            - 对于素食者：只推荐符合素食要求的食物
            - 对于无麸质饮食：避免含麸质食物，推荐安全替代品
            
            请返回以下格式的JSON数据，注意返回内容需使用换行符分段，使内容更易读:
            {{
                "analysis": "详细分析用户当日饮食营养摄入情况，包括卡路里、宏量营养素分布等。使用换行符(\\n)分隔不同段落，使内容更清晰。",
                "recommendations": "基于分析给出的改进饮食建议。同样使用换行符(\\n)分隔不同的建议点，每个建议点单独成段。如有饮食限制，请专门针对这些限制提供详细建议。"
            }}
            
            只返回JSON数据，不要包含其他文字说明。确保分析和建议文本中包含适当的换行符，以便在网页上正确显示为多个段落。
            """
            
            # 调用DeepSeek API
            logger.info("发送请求到DeepSeek API生成每日报告...")
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是一个专业的营养师，擅长分析用户的饮食情况并提供科学、个性化的饮食建议。回答要分段清晰，每段之间用换行符分隔，确保易于阅读。必须特别注意用户的饮食限制，如乳制品过敏/乳糖不耐受、素食、无麸质等，为这些用户提供安全且有针对性的食物替代建议，绝不推荐可能引起过敏或不适的食物。对于乳制品过敏者，避免推荐任何含乳制品的食物，并提供合适的植物性替代品。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=1500,
                response_format={"type": "json_object"}
            )
            
            # 解析返回结果
            content = response.choices[0].message.content
            logger.info(f"收到API响应: {content[:100]}...")
            
            report_data = json.loads(content)
            logger.info("成功生成每日报告")
            
            return report_data
            
        except Exception as e:
            logger.error(f"生成报告错误: {str(e)}")
            logger.error(f"错误详情: {traceback.format_exc()}")
            # 使用模拟报告作为后备方案
            return self._get_mock_report(food_records, user_info)
    
    def _get_mock_report(self, food_records, user_info=None):
        """
        生成模拟的日报告
        
        Args:
            food_records: 食物记录列表
            user_info: 用户信息
            
        Returns:
            包含模拟分析和建议的字典
        """
        logger.info("生成模拟报告")
        
        # 计算总热量和营养素
        total_calories = sum(record.calories or 0 for record in food_records)
        total_protein = sum(record.protein or 0 for record in food_records)
        total_fat = sum(record.fat or 0 for record in food_records)
        total_carbs = sum(record.carbs or 0 for record in food_records)
        
        # 生成基本分析
        analysis = f"今日总摄入热量约为 {total_calories} 卡路里。\n"
        analysis += f"蛋白质摄入量为 {total_protein} 克，脂肪摄入量为 {total_fat} 克，碳水化合物摄入量为 {total_carbs} 克。\n"
        
        if total_calories < 1500:
            analysis += "您的热量摄入偏低，可能无法满足身体的基本能量需求。\n"
        elif total_calories > 2500:
            analysis += "您的热量摄入偏高，如果长期保持可能导致体重增加。\n"
        else:
            analysis += "您的热量摄入在合理范围内。\n"
        
        # 生成基本建议
        recommendations = "建议保持均衡的饮食结构，包括足够的蛋白质、健康脂肪、复合碳水化合物、蔬菜和水果。\n"
        recommendations += "每天饮用充足的水，建议至少2000毫升。\n"
        recommendations += "尽量减少加工食品和高糖食物的摄入，增加新鲜蔬果和全谷类食物的比例。\n"
        
        if total_protein < 50:
            recommendations += "您的蛋白质摄入可能不足，建议适当增加肉类、鱼类、蛋类或豆制品的摄入。\n"
        
        if total_fat > 70:
            recommendations += "您的脂肪摄入偏高，建议减少油脂和高脂食品的摄入。\n"
        
        # 考虑用户的饮食限制
        if user_info and 'dietary_restrictions' in user_info and user_info['dietary_restrictions']:
            dietary_restrictions = user_info['dietary_restrictions']
            analysis += f"\n考虑到您的饮食限制（{dietary_restrictions}），以下是特别的分析补充：\n"
            
            if '素食' in dietary_restrictions:
                recommendations += "\n针对您的素食饮食习惯，建议特别关注：\n"
                recommendations += "- 确保从豆类、坚果和全谷物中获取足够的蛋白质。\n"
                recommendations += "- 补充维生素B12，可考虑添加强化食品或补充剂。\n"
                recommendations += "- 注意铁质和锌的摄入，可多食用豆类、全谷物和绿叶蔬菜。\n"
            
            if '无麸质' in dietary_restrictions:
                recommendations += "\n针对您的无麸质饮食需求，建议：\n"
                recommendations += "- 选择天然无麸质的食物，如米饭、土豆、玉米等。\n"
                recommendations += "- 注意隐藏麸质成分，如酱油、调味品中可能含有麸质。\n"
                recommendations += "- 补充膳食纤维，可选择无麸质的全谷物如糙米、藜麦等。\n"
            
            if '乳糖不耐' in dietary_restrictions:
                recommendations += "\n针对您的乳糖不耐受情况，建议：\n"
                recommendations += "- 选择无乳糖或植物基奶制品。\n"
                recommendations += "- 注意补充钙质，可多食用豆制品、坚果和绿叶蔬菜。\n"
                recommendations += "- 对于奶酪等乳制品，可选择发酵时间较长的品种，如帕玛森奶酪，乳糖含量较低。\n"
            
            if '奶制品过敏' in dietary_restrictions or '乳制品过敏' in dietary_restrictions:
                recommendations += "\n针对您的奶制品过敏，建议：\n"
                recommendations += "- 完全避免所有乳制品，包括牛奶、奶酪、黄油、酸奶等。\n"
                recommendations += "- 选择植物性替代品，如豆奶、杏仁奶、燕麦奶或椰奶。\n"
                recommendations += "- 从非乳来源补充钙质，如深绿色蔬菜、强化豆制品、小鱼干或芝麻。\n"
                recommendations += "- 阅读食品标签，注意隐藏的乳制品成分，如乳清、酪蛋白、乳糖等。\n"
                recommendations += "- 使用植物性替代品如椰子油基黄油、豆腐或鹰嘴豆制品替代日常烹饪中的奶制品。\n"
        
        return {
            "analysis": analysis,
            "recommendations": recommendations
        } 