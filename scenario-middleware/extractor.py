"""
作战想定信息提取服务
使用 LangChain 和 LLM 从自然语言文本中提取场景信息和作战装备信息
"""

import os
import math
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List


def lon_lat_to_world_coords(lon: float, lat: float, alt: float = 0, a=6378137.0, f=1 / 298.257223563):
    """
    将大地坐标（经度、纬度、海拔）转换为地心地固坐标（ECEF）
    """
    # 将角度转换为弧度
    lon_rad = math.radians(lon)
    lat_rad = math.radians(lat)

    # 计算椭球体参数
    e2 = 2 * f - f * f  # 第一偏心率的平方

    # 计算卯酉圈曲率半径
    N = a / math.sqrt(1 - e2 * math.sin(lat_rad) ** 2)

    # 计算ECEF坐标
    x = (N + alt) * math.cos(lat_rad) * math.cos(lon_rad)
    y = (N + alt) * math.cos(lat_rad) * math.sin(lon_rad)
    z = (N * (1 - e2) + alt) * math.sin(lat_rad)

    return {"x": x, "y": y, "z": z}


from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from models import (
    ScenarioInfo, CombatEntity,
    JsonObject, EntityItem,
    EntityProperties, EquipmentType, RedBlueProperty, DomainType, ExtractionResponse,
    ExtractionResult, ScenarioData, FightUnitData, RoutePointData
)


class ExtractionService:
    """信息提取服务类"""

    def __init__(self, llm=None):
        """初始化提取服务

        Args:
            llm: LangChain LLM 实例，如果为 None 则使用默认配置
        """
        self.llm = llm
        self._init_llm()

    def _init_llm(self):
        """初始化 LLM 实例"""
        if self.llm is None:
            # 获取 LLM 提供商配置
            llm_provider = os.getenv("LLM_PROVIDER", "ollama").lower()

            if llm_provider == "ollama":
                self._init_ollama_llm()
            elif llm_provider == "aliyun":
                self._init_aliyun_llm()
            elif llm_provider == "openai":
                self._init_openai_llm()
            elif llm_provider == "minimax":
                self._init_minimax_llm()
            else:
                print(f"Warning: Unknown LLM provider '{llm_provider}', using mock extraction")

    def _init_ollama_llm(self):
        """初始化 Ollama LLM 实例"""
        try:
            from langchain_ollama import ChatOllama

            base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            model_name = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

            self.llm = ChatOllama(
                base_url=base_url,
                model=model_name,
                temperature=0.1
            )
            print(f"Initialized Ollama LLM: {model_name} at {base_url}")
        except ImportError:
            print("Warning: langchain-ollama not installed, please install it with: pip install langchain-ollama")
        except Exception as e:
            print(f"Warning: Failed to initialize Ollama LLM: {e}")

    def _init_aliyun_llm(self):
        """初始化阿里云百炼 LLM 实例"""
        try:
            from langchain_openai import ChatOpenAI

            api_key = os.getenv("ALIYUN_API_KEY")
            model_name = os.getenv("ALIYUN_MODEL", "qwen-plus")

            if not api_key:
                print("Warning: ALIYUN_API_KEY not set")
                return

            # 阿里云百炼兼容 OpenAI API 格式
            self.llm = ChatOpenAI(
                model=model_name,
                temperature=0.1,
                api_key=api_key,
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
            print(f"Initialized Aliyun LLM: {model_name}")
        except ImportError:
            print("Warning: langchain-openai not installed, please install it with: pip install langchain-openai")
        except Exception as e:
            print(f"Warning: Failed to initialize Aliyun LLM: {e}")

    def _init_openai_llm(self):
        """初始化 OpenAI LLM 实例"""
        try:
            from langchain_openai import ChatOpenAI

            api_key = os.getenv("OPENAI_API_KEY")
            model_name = os.getenv("OPENAI_MODEL", "gpt-4o")

            if not api_key:
                print("Warning: OPENAI_API_KEY not set")
                return

            self.llm = ChatOpenAI(
                model=model_name,
                temperature=0.1,
                api_key=api_key
            )
            print(f"Initialized OpenAI LLM: {model_name}")
        except ImportError:
            print("Warning: langchain-openai not installed, please install it with: pip install langchain-openai")
        except Exception as e:
            print(f"Warning: Failed to initialize OpenAI LLM: {e}")

    def _init_minimax_llm(self):
        """初始化 Minimax LLM 实例"""
        try:
            from langchain_openai import ChatOpenAI

            api_key = os.getenv("MINIMAX_API_KEY")
            model_name = os.getenv("MINIMAX_MODEL", "MiniMax-M2.5")

            if not api_key:
                print("Warning: MINIMAX_API_KEY not set")
                return

            # Minimax 兼容 OpenAI API 格式
            self.llm = ChatOpenAI(
                model=model_name,
                temperature=0.1,
                api_key=api_key,
                base_url="https://api.minimaxi.com/v1"
            )
            print(f"Initialized Minimax LLM: {model_name}")
        except ImportError:
            print("Warning: langchain-openai not installed, please install it with: pip install langchain-openai")
        except Exception as e:
            print(f"Warning: Failed to initialize Minimax LLM: {e}")

    def extract_all(self, text: str) -> ExtractionResult:
        """完整提取所有信息（一次大模型调用）

        Args:
            text: 作战想定文本

        Returns:
            ExtractionResult: 提取结果对象
        """
        # 创建默认响应
        default_response = ExtractionResult(
            scenario=ScenarioData(),
            fight_units=[]
        )

        if not self.llm:
            return default_response

        try:
            prompt = ChatPromptTemplate.from_template("""# Role
你是一名军事情报数据分析专家，擅长从非结构化的作战场景描述文本中提取关键实体和时空信息，并将其转化为标准的结构化数据。

# Task
请阅读提供的【作战场景文本】，提取以下两类信息：
1. **场景基础信息**：场景名称、开始时间、结束时间。
2. **作战实体信息**：实体名称(不需要红方，蓝方，我方，敌方这种所属阵营字眼)、所属阵营、类型、 路径点列表，其中路径点包括  经度、纬度、高度、时间、速度大小、速度单位。

# Extraction Rules
1. **场景名称**：如果文中未明确给出具体代号（如"雷霆行动"），则根据地点和性质概括（例如："某地区中部作战场景"）。
2. **时间格式**：所有时间统一转换为 `YYYY-MM-DD HH:MM:SS` 格式。
3. **坐标格式**：经纬度保留原文精度，格式为 `{{ "lon": ..., "lat": ... }}`。
4. **实体分类逻辑**：
   - **作战实体**：指静止的指挥节点、基地等（如：指挥所）或者移动的单元（如预警机、车辆、舰船等。
   - **速度与方向**：提取数值及单位，若有明确的起点和终点，需记录路径信息。
   - **类型**：静止的指挥节点、基地等属于facility， 装甲车、无人车、指挥车、消防车、坦克、突击车等属于 car ，航母、客船、潜艇、舰艇、驱逐舰、护卫舰等属于 boat ，客机、轰炸机、强歼机、直升机、无人机、预警机、飞机等属于 fly 类型，卫星等属于 satelite 类型，火箭、巡航弹、导弹属于 missile， 
5. **缺失处理**：如果某项信息在文中未提及，字段值填 `nu ll` 或 "未知"，不要编造。

# Output Format
请仅输出一个标准的 **JSON** 对象，不要包含任何解释性文字。JSON 结构如下：
{{
  "scenario": {{
    "name": "string",
    "start_time": "string",
    "end_time": "string"
  }},
  "fight_units": [
    {{
      "name": "string",
      "side": "string (e.g., red/blue)",
      "type": "string (e.g., car, boat,fly, satelite, facility,missile, junb, relationLine)",
      "route_points": [{{ "lon": number, "lat": number, "alt": number, "time": string, "speed": number,"unit":string }}]"
    }}
  ]
}}

# Input Text
```
{text}
```
""")

            chain = prompt | self.llm | JsonOutputParser()
            result = chain.invoke({"text": text})

            # 解析场景信息
            # 返回 ExtractionResult 对象（与提示词格式一致）
            return ExtractionResult(
                scenario=ScenarioData(**result.get("scenario", {})),
                fight_units=[FightUnitData(**unit) for unit in result.get("fight_units", [])]
            )

        except Exception as e:
            print(f"Error extracting all: {type(e).__name__}: {e}")
            return default_response

    def _parse_scenario(self, scenario_data: Dict[str, Any]) -> ScenarioInfo:
        """解析场景信息

        Args:
            scenario_data: 场景数据字典

        Returns:
            ScenarioInfo: 场景信息对象
        """
        # 时间字符串转换为时间戳
        start_time_str = scenario_data.get("start_time", "")
        end_time_str = scenario_data.get("end_time", "")
        start_time = self._parse_time_to_timestamp(start_time_str)
        end_time = self._parse_time_to_timestamp(end_time_str)

        return ScenarioInfo(
            createDate=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            startTime=start_time,
            endTime=end_time,
            creator="",
            title=scenario_data.get("name", "未命名场景"),
            flowType="OODA",
            timeType="0",
            domain="",
            quoteTemplateId=""
        )

    def _parse_fight_units(self, fight_units: List[Dict[str, Any]]) -> List[CombatEntity]:
        """解析作战单元信息

        Args:
            fight_units: 作战单元列表

        Returns:
            List[CombatEntity]: 作战实体对象列表，每个单元对应一个实体对象
        """
        combat_entities = []

        for idx, unit in enumerate(fight_units):
            entity_item = self._parse_unit(unit, idx)
            if entity_item:
                combat_entity = CombatEntity(
                    objId=f"combat_obj_{idx + 1}",
                    entiesJson=[entity_item]
                )
                combat_entities.append(combat_entity)

        return combat_entities

    def _parse_fight_units_from_result(self, fight_units: List[FightUnitData], scenario_data: ScenarioData) -> List[CombatEntity]:
        """从 ExtractionResult 格式解析作战单元信息

        Args:
            fight_units: FightUnitData 列表

        Returns:
            List[CombatEntity]: 作战实体对象列表
        """
        combat_entities = []

        for idx, unit in enumerate(fight_units):
            # 将 FightUnitData 转换为字典
            unit_dict = {
                "name": unit.name,
                "side": unit.side,
                "type": unit.type,
                "route_points": []
            }

            # 转换路径点
            if unit.route_points:
                for point in unit.route_points:
                    unit_dict["route_points"].append({
                        "lon": point.lon,
                        "lat": point.lat,
                        "alt": point.alt,
                        "time": point.time,
                        "speed": point.speed,
                        "unit": point.unit
                    })

            entity_item = self._parse_unit(unit_dict, idx, scenario_data)
            if entity_item:
                combat_entity = CombatEntity(
                    objId=f"combat_obj_{idx + 1}",
                    entiesJson=[entity_item]
                )
                combat_entities.append(combat_entity)

        return combat_entities

    def _parse_unit(self, unit: Dict[str, Any], idx: int, scenario_data: ScenarioData) -> Optional[EntityItem]:
        """解析单个作战单元信息

        Args:
            unit: 作战单元数据字典
            idx: 单元索引

        Returns:
            EntityItem: 实体项，解析失败返回 None
        """
        try:
            # 确定红蓝方
            side = unit.get("side", "").lower()
            red_blue_property = RedBlueProperty.RED if "red" in side else RedBlueProperty.BLUE

            # 获取类型
            unit_type_text = unit.get("type", "").lower()

            equipment_type = self._map_unit_type_to_equipment_type(unit_type_text)
            domain = self._map_unit_type_to_domain(unit_type_text)

            # 构建路径点（将经纬度转换为世界坐标）
            # 新的 route_points 格式：{ lon, lat, alt, time, speed, unit }
            route_points_data = unit.get("route_points", []) or []
            route_points = []

            for point_idx, point in enumerate(route_points_data):
                lon = point.get("lon")
                lat = point.get("lat")
                alt = point.get("alt", 0)
                time_str = point.get("time", "")
                speed = point.get("speed", 0)

                # 转换时间
                time_ms = self._parse_time_to_timestamp(time_str) if time_str else 0

                # 转换世界坐标
                world_coords = lon_lat_to_world_coords(lon or 0, lat or 0, alt or 0)

                route_points.append({
                    "id": str(uuid.uuid4()).replace("-", ""),
                    "speed": speed,
                    "x": world_coords.get("x", 0),
                    "y": world_coords.get("y", 0),
                    "z": world_coords.get("z", 0),
                    "longitude": lon,
                    "latitude": lat,
                    "height": alt,
                    "time": time_ms,
                    "time_format": time_str
                })

            # 构建 properties
            # 计算位置（基于第一个路径点）
            position = {"x": 0, "y": 0, "z": 0}
            startTime = self._parse_time_to_timestamp(scenario_data.start_time)
            endTime = self._parse_time_to_timestamp(scenario_data.end_time)
            if route_points and len(route_points) > 0:
                startTime = route_points[0].get("time") if route_points[0].get("time") else startTime
                endTime = route_points[-1].get("time") if route_points[-1].get("time") else endTime
                position = {
                    "x": route_points[0].get("x", 0),
                    "y": route_points[0].get("y", 0),
                    "z": route_points[0].get("z", 0)
                }

            properties_data = {
                "name": unit.get("name", f"单位{idx}"),
                "type": equipment_type.value,
                "redBlueProperty": red_blue_property.value,
                "domain": domain.value,
                "position": position,
                "startTime": startTime,
                "endTime": endTime,
                "routePoints": route_points,
                "show": True,
                "modelType": "gltf",
                "showName": True,
                "alpha": 1,
                "fontSize": 14,
                "scale": 1,
                "showPath": True,
                "routeWidth": 1,
                "routeColor": "rgb(255,0,0)",
                "enableEmphasis": False,
                "protectionAmount": 100,
                "enableDamageEffect": False,
                "showRoutePoint": True,
                "visibleDistance": 10000,
                "clampToGround": False if equipment_type == EquipmentType.FLY else True,
                "emitter": "circle",
                "loop": True,
                "lifetime": 60,
                "emissionRate": 5,
                "startScale": 1,
                "endScale": 5,
                "startColor": "rgb(255,255,255)",
                "endColor": "rgb(128,128,128)",
                "minimumImageSize": 20,
                "maximumImageSize": 20,
                "minimumSpeed": 1,
                "maximumSpeed": 5,
                "minimumParticleLife": 1,
                "maximumParticleLife": 1,
                "modelHeading": 0,
                "modelPitch": 0,
                "modelRoll": 0,
                "showMarkPoint": True,
                "events": [],
                "enablePatrol": True,
                "markerImage": "http://192.168.0.5:50009/img/icons/enties/car.svg",
                "modelId": "",
                "dragType": "model",
                "color": "rgb(255,0,0)",
                "heightReference": "NONE" if equipment_type == EquipmentType.FLY else "CLAMP_TO_GROUND"
            }

            jsonobj = JsonObject(
                id=f"entity_{idx}",
                objId=f"obj_{idx}",
                type=equipment_type,
                entityType="OBJECT",
                properties=EntityProperties(**properties_data)
            )

            return EntityItem(
                eid=f"eid_{idx}",
                jsonobj=jsonobj
            )
        except Exception as e:
            print(f"Error parsing unit {idx}: {e}")
            return None

    def _parse_time_to_timestamp(self, time_str: str) -> int:
        """将时间字符串转换为时间戳（毫秒）

        Args:
            time_str: 时间字符串，格式如 "YYYY-MM-DD HH:MM:SS"

        Returns:
            int: 时间戳（毫秒），解析失败返回 0
        """
        if not time_str or time_str == "未知" or time_str == "null":
            return 0

        try:
            # 尝试解析 YYYY-MM-DD HH:MM:SS 格式
            dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
            return int(dt.timestamp() * 1000)
        except ValueError:
            try:
                # 尝试其他常见格式
                for fmt in ["%Y/%m/%d %H:%M:%S", "%Y年%m月%d日%H时%M分%S秒", "%Y-%m-%d"]:
                    try:
                        dt = datetime.strptime(time_str, fmt)
                        return int(dt.timestamp() * 1000)
                    except ValueError:
                        continue
            except Exception:
                pass
            return 0

    def _map_unit_type_to_equipment_type(self, unit_type_text: str) -> EquipmentType:
        """将单元类型文本映射到 EquipmentType 枚举

        Args:
            unit_type_text: 单元类型文本，如 "Aircraft", "Vehicle" 等

        Returns:
            EquipmentType: 对应的装备类型枚举
        """
        if not unit_type_text:
            return EquipmentType.CAR

        unit_type_lower = unit_type_text.lower()

        # 类型映射
        type_mapping = {
            "facility": EquipmentType.FACILITY,
            "aircraft": EquipmentType.FLY,
            "fly": EquipmentType.FLY,
            "plane": EquipmentType.FLY,
            "预警机": EquipmentType.FLY,
            "飞机": EquipmentType.FLY,
            "直升机": EquipmentType.FLY,
            "无人机": EquipmentType.FLY,
            "satellite": EquipmentType.SATELITE,
            "satelite": EquipmentType.SATELITE,
            "卫星": EquipmentType.SATELITE,
            "missile": EquipmentType.MISSILE,
            "导弹": EquipmentType.MISSILE,
            "vehicle": EquipmentType.CAR,
            "car": EquipmentType.CAR,
            "车辆": EquipmentType.CAR,
            "军车": EquipmentType.JUNB,
            "boat": EquipmentType.BOAT,
            "ship": EquipmentType.BOAT,
            "舰船": EquipmentType.BOAT,
            "船": EquipmentType.BOAT
        }

        for key, value in type_mapping.items():
            if key in unit_type_lower:
                return value

        # 默认返回 CAR
        return EquipmentType.CAR

    def _map_unit_type_to_domain(self, unit_type_text: str) -> DomainType:
        """将单元类型文本映射到 DomainType 枚举

        Args:
            unit_type_text: 单元类型文本

        Returns:
            DomainType: 对应的域类型
        """
        if not unit_type_text:
            return DomainType.LAND

        unit_type_lower = unit_type_text.lower()

        # 空中域
        air_types = ["aircraft", "fly", "plane", "预警机", "飞机", "直升机", "无人机", "satellite", "satelite", "卫星", "missile", "导弹"]
        for t in air_types:
            if t in unit_type_lower:
                return DomainType.AIR

        # 海域
        sea_types = ["boat", "ship", "舰船", "船"]
        for t in sea_types:
            if t in unit_type_lower:
                return DomainType.SEA

        return DomainType.LAND
