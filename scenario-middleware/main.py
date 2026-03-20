"""
作战想定信息提取 API
使用 FastAPI 构建，提供从自然语言文本中提取作战场景信息的功能
"""

import os

from pathlib import Path

import json
import requests
from typing import Optional, List, Dict, Any
from datetime import datetime

import uuid
import math
from dotenv import load_dotenv


# ==================== 坐标转换函数 ====================
def lon_lat_to_world_coords(lon: float, lat: float, alt: float = 0) -> Dict[str, float]:
    """
    将经纬度转换为世界坐标 (WGS84 转 ECEF)

    Args:
        lon: 经度
        lat: 纬度
        alt: 高度（米）

    Returns:
        Dict with x, y, z world coordinates
    """
    # WGS84 参数
    a = 6378137.0  # 长半轴
    e2 = 0.00669437999014  # 第一偏心率的平方

    # 转换为弧度
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)

    # 计算 N (卯酉曲率半径)
    N = a / math.sqrt(1 - e2 * math.sin(lat_rad) ** 2)

    # 计算 ECEF 坐标
    x = (N + alt) * math.cos(lat_rad) * math.cos(lon_rad)
    y = (N + alt) * math.cos(lat_rad) * math.sin(lon_rad)
    z = (N * (1 - e2) + alt) * math.sin(lat_rad)

    return {"x": x, "y": y, "z": z}

# 加载.env 文件
load_dotenv()

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from models import (
    ScenarioInfo, CombatEntity,
    ExtractionResponse, ExtractionRequest,
    ExtractionResult, ScenarioData, FightUnitData
)
from extractor import ExtractionService

# 创建 FastAPI 应用
app = FastAPI(
    title="作战想定信息提取 API",
    description="从自然语言描述的作战想定文本中提取场景信息和作战装备信息",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化提取服务
extraction_service = ExtractionService()


# ==================== 健康检查接口 ====================
@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


# ==================== 文本提取接口 ====================
@app.post("/api/extract")
async def extract_from_text(request: ExtractionRequest):
    """
    从文本中提取作战想定信息

    - **text**: 作战想定文本内容
    """
    try:
        result = extraction_service.extract_all(request.text)
        return result
    except Exception as e:
        return ExtractionResult(
            scenario=ScenarioData(),
            fight_units=[]
        )


# ==================== 文件提取接口 ====================
@app.post("/api/extract/file", response_model=ExtractionResponse)
async def extract_from_file(file: UploadFile = File(...)):
    """
    从上传的文件中提取作战想定信息

    - **file**: 包含作战想定文本的文件（支持.txt, .md 等文本格式）
    """
    # 验证文件类型
    allowed_extensions = [".txt", ".md", ".text"]
    file_ext = os.path.splitext(file.filename or "")[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型，仅支持：{', '.join(allowed_extensions)}"
        )

    try:
        # 读取文件内容
        content = await file.read()
        text = content.decode("utf-8")

        # 提取信息
        result = extraction_service.extract_all(text)

        if isinstance(result, ExtractionResponse):
            result.message = "文件提取成功"
            return result
        return ExtractionResponse(
            scenario=result.get("scenario", ScenarioInfo()),
            entities=result.get("entities", []),
            success=True,
            message="文件提取成功"
        )
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="文件编码错误，请使用 UTF-8 编码")
    except Exception as e:
        return ExtractionResponse(
            scenario=ScenarioInfo(),
            entities=[],
            success=False,
            message=f"文件提取失败：{str(e)}"
        )


# ==================== 创建场景并添加实体 ====================

class CreateScenarioResponse(BaseModel):
    """创建场景响应模型"""
    success: bool = Field(False, description="是否成功")
    message: str = Field("", description="响应消息")
    schemaId: Optional[str] = Field(None, description="方案ID")


# ==================== 场景创建辅助方法 ====================

def create_schema(scenario_data: ScenarioData, base_url: str) -> str:
    """第一步：创建方案/场景"""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 从 ExtractionResult.ScenarioData 获取时间信息
    from extractor import ExtractionService
    service = ExtractionService()
    start_time = service._parse_time_to_timestamp(scenario_data.start_time) if scenario_data.start_time else int(datetime.now().timestamp() * 1000)
    end_time = service._parse_time_to_timestamp(scenario_data.end_time) if scenario_data.end_time else (start_time + 86400000)

    schema_data = {
        "createDate": current_time,
        "startTime": start_time,
        "endTime": end_time,
        "creator": "admin",
        "title": scenario_data.name or "作战场景",
        "flowType": "OODA",
        "timeType": "0",
        "domain": "",
        "quoteTemplateId": ""
    }

    schema_url = f"{base_url}/schema/save"
    schema_response = requests.post(schema_url, json=schema_data, timeout=30)

    if schema_response.status_code != 200:
        raise Exception(f"创建方案失败：{schema_response.status_code}")

    schema_result = schema_response.json()
    schema_id = None
    if schema_result.get("data"):
        schema_id = schema_result["data"].get("sid") or schema_result["data"].get("id")

    if not schema_id:
        raise Exception(f"创建方案成功但未获取到方案ID")

    return schema_id


def get_model_mapping(base_url: str) -> Dict[str, Any]:
    """第二步：获取所有模型文件并构建名称映射"""
    model_url = f"{base_url}/models/getAllModelFiles"
    model_response = requests.post(model_url, json={}, timeout=30)

    model_files = []
    if model_response.status_code == 200:
        model_result = model_response.json()
        model_files = model_result.get("data", []) or []

    # 构建名称到模型的映射
    name_to_model = {}
    for model in model_files:
        model_name = model.get("name", "")
        if model_name:
            name_to_model[model_name] = model

    return name_to_model


def add_entity(unit: FightUnitData, schema_id: str, name_to_model: Dict[str, Any], scenario_data: ScenarioData, base_url: str) -> dict:
    """第三步：添加单个实体"""
    from extractor import ExtractionService
    service = ExtractionService()

    # 获取实体信息
    unit_name = unit.name or "未知"
    unit_type = unit.type or "car"
    unit_side = unit.side or "red"

    # 匹配模型
    matched_model = name_to_model.get(unit_name, {})
    model_id = matched_model.get("id", "")
    model_file = matched_model.get("modelFile", "")

    # 调用增加对象接口
    obj_url = f"{base_url}/objs/addObj"
    headers = {"Sid": schema_id, "Content-Type": "application/json"}
    obj_payload = {"type": unit_type, "name": unit_name}

    obj_response = requests.post(obj_url, json=obj_payload, headers=headers, timeout=30)
    if obj_response.status_code != 200:
        raise Exception(f"增加对象失败：{obj_response.status_code}")

    obj_result = obj_response.json()
    obj_id = obj_result.get("data", {}).get("id")
    if not obj_id:
        raise Exception("增加对象成功但未获取到objId")

    # 转换实体数据
    entities = service._parse_fight_units_from_result([unit], scenario_data)

    # 构建实体数据
    entities_json = []
    route_points = []
    for entity in entities:
        entity_dict = entity.model_dump()
        entities_json_dict = entity_dict.get("entiesJson", []) or []
        entity_dict['objId'] = obj_id
        for ent in entities_json_dict:
            eid = str(uuid.uuid4()).replace("-", "")
            ent["eid"] = eid
            if ent.get("jsonobj"):
                ent["jsonobj"]["id"] = eid
                ent["jsonobj"]["objId"] = obj_id
                # ent["jsonobj"]["properties"]["position"] = {
                #         "x": -2440610.8621792626,
                #         "y": 4966776.21254023,
                #         "z": 3159234.472448622
                #     }
                # ent["jsonobj"]["properties"]["routePoints"] = [
                #     {
                #         "id": "a66645e69e034ff7bf7e27832e682a2e",
                #         "speed": 100,
                #         "x": -2440610.8621792626,
                #         "y": 4966776.21254023,
                #         "z": 3159234.472448622
                #     }
                # ]
                route_points = ent["jsonobj"]["properties"]["routePoints"]
                if model_id and ent["jsonobj"].get("properties"):
                    ent["jsonobj"]["properties"]["id"] = eid
                    ent["jsonobj"]["properties"]["_dragType"] =  ent["jsonobj"]["properties"]["dragType"]
                    ent["jsonobj"]["properties"]["objId"] = obj_id
                    ent["jsonobj"]["properties"]["modelId"] = model_id
                    ent["jsonobj"]["properties"]["modelFile"] = model_id
                    ent["jsonobj"]["properties"]["modelType"] = Path(model_file).suffix[1:]
                ent["jsonobj"] = json.dumps(ent["jsonobj"])
        entities_json.append(entity_dict)
    # 调用添加实体接口
    entity_url = f"{base_url}/entity/addOrUpdateEntity"

    entity_response = requests.post(entity_url, json=entities_json[0], headers=headers, timeout=30)
    if entity_response.status_code != 200:
        raise Exception(f"添加实体失败：{entity_response.status_code}")

    return { "obj_id": obj_id,"route_points": route_points }


def update_entity_route(obj_id_route_dict: dict,  unit: FightUnitData, schema_id:str, base_url: str) -> bool:
    """第四步：更新实体路径"""
    from extractor import ExtractionService
    service = ExtractionService()

    # 获取路径点数据
    route_points = obj_id_route_dict['route_points'] or []

    # 转换路径点为世界坐标
    points = []
    for rp in route_points:
        # 如果已有 x, y, z 直接使用，否则从 lon/lat 转换
        point = {
            "id": rp['id'],
            "x": rp['x'] or 0,
            "y": rp['y'] or 0,
            "z": rp['z'] or 0,
            "speed": rp['speed'] or 100
        }
        points.append(point)

    if not points:
        return True
#     points = [
#     {
#         "id": "a66645e69e034ff7bf7e27832e682a2e",
#         "x": -2440610.8621792626,
#         "y": 4966776.21254023,
#         "z": 3159234.472448622,
#         "speed": 100
#     }
# ]
    # 调用更新路径接口
    route_url = f"{base_url}/route/updatePoints"
    payload = {
        "objId": obj_id_route_dict['obj_id'],
        "points": json.dumps(points)
    }

    headers = {
        "Sid": schema_id,
        "Content-Type": "application/json"
    }

    route_response = requests.post(route_url, json=payload, headers=headers, timeout=30)
    if route_response.status_code != 200:
        print(f"更新路径失败：{route_response.status_code}")

    return True


@app.post("/api/scenario/create", response_model=CreateScenarioResponse)
async def create_scenario_with_entities(request: ExtractionResult):
    """
    创建场景并添加实体

    1. 将ExtractionResult.ScenarioData转化成ScenarioInfo，调用schema/save接口创建方案
    2. 获取所有模型数据，构建name_to_model映射
    3. 调用objs/addObj接口添加对象（请求头包含Sid）
    4. 调用entity/addOrUpdateEntity接口添加实体
    5. 调用route/updatePoints接口更新路径
    """
    base_url = os.getenv("ZZGN_BASE_URL", "http://192.168.0.3:50009")

    try:
        # 第一步：创建方案
        schema_id = create_schema(request.scenario, base_url)

        # 第二步：获取模型映射
        name_to_model = get_model_mapping(base_url)

        # 第三步：添加实体，并保存 obj_id 用于更新路径
        if request.fight_units:
            for unit in request.fight_units:
                # 添加实体并获取 obj_id
                obj_id_route_dict = add_entity(unit, schema_id, name_to_model, request.scenario, base_url)
                # 第四步：更新路径
                update_entity_route(obj_id_route_dict, unit, schema_id, base_url)

        return CreateScenarioResponse(
            success=True,
            message="创建场景并添加实体成功",
            schemaId=schema_id
        )

    except Exception as e:
        return CreateScenarioResponse(
            success=False,
            message=f"创建场景失败：{str(e)}"
        )


# ==================== 提取并创建场景 ====================

class ExtractAndCreateRequest(BaseModel):
    """提取并创建场景的请求模型"""
    text: str = Field(..., description="作战想定文本内容")
    title: str = Field("作战场景", description="场景标题")
    creator: str = Field("admin", description="创建人")
    flowType: str = Field("OODA", description="流程类型")
    domain: str = Field("", description="所属域")


class ExtractAndCreateResponse(BaseModel):
    """提取并创建场景响应模型"""
    success: bool = Field(False, description="是否成功")
    message: str = Field("", description="响应消息")
    schemaId: Optional[str] = Field(None, description="方案ID")
    scenario: Optional[Dict[str, Any]] = Field(None, description="场景信息")
    entities: Optional[List[Dict[str, Any]]] = Field(None, description="实体信息列表")


@app.post("/api/extract-and-create", response_model=ExtractAndCreateResponse)
async def extract_and_create_scenario(request: ExtractAndCreateRequest):
    """
    完整流程：提取想定文本并创建场景添加实体

    1. 调用 LLM 提取作战想定信息
    2. 创建场景方案
    3. 添加实体到场景中
    """
    try:
        # 第一步：提取信息
        extraction_result = extraction_service.extract_all(request.text)

        if isinstance(extraction_result, ExtractionResponse):
            scenario_data = extraction_result.scenario.model_dump() if hasattr(extraction_result.scenario, 'model_dump') else {}
            entities_data = extraction_result.entities
        else:
            return ExtractionAndCreateResponse(
                success=False,
                message="提取失败"
            )

        # 获取场景标题
        title = scenario_data.get("title", request.title)

        # 第二步：创建场景
        base_url = os.getenv("ZZGN_BASE_URL", "http://192.168.0.3:50009")
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 解析时间
        start_time_str = scenario_data.get("startTime") or scenario_data.get("start_time")
        end_time_str = scenario_data.get("endTime") or scenario_data.get("end_time")

        if start_time_str:
            try:
                start_time = int(start_time_str)
            except (ValueError, TypeError):
                start_time = int(datetime.now().timestamp() * 1000)
        else:
            start_time = int(datetime.now().timestamp() * 1000)

        if end_time_str:
            try:
                end_time = int(end_time_str)
            except (ValueError, TypeError):
                end_time = start_time + 86400000
        else:
            end_time = start_time + 86400000

        schema_data = {
            "createDate": current_time,
            "startTime": start_time,
            "endTime": end_time,
            "creator": request.creator,
            "title": title,
            "flowType": request.flowType,
            "timeType": "0",
            "domain": request.domain,
            "quoteTemplateId": ""
        }

        schema_url = f"{base_url}/schema/save"
        schema_response = requests.post(schema_url, json=schema_data, timeout=30)

        if schema_response.status_code != 200:
            return ExtractAndCreateResponse(
                success=False,
                message=f"创建方案失败：{schema_response.status_code}"
            )

        schema_result = schema_response.json()
        # 从返回格式中提取 schemaId: { "data": { "sid": "..." } }
        schema_id = None
        if schema_result.get("data"):
            schema_id = schema_result["data"].get("sid") or schema_result["data"].get("id")

        if not schema_id:
            return ExtractAndCreateResponse(
                success=False,
                message=f"创建方案成功但未获取到方案ID"
            )

        # 获取所有模型文件
        model_files = []
        try:
            model_url = f"{base_url}/models/getAllModelFiles"
            model_response = requests.post(model_url, json={}, timeout=30)
            if model_response.status_code == 200:
                model_result = model_response.json()
                model_files = model_result.get("data", []) or []
        except Exception as e:
            print(f"获取模型文件失败: {e}")

        # 构建名称到模型的映射
        name_to_model = {}
        for model in model_files:
            model_name = model.get("name", "")
            if model_name:
                name_to_model[model_name] = model

        # 第四步：添加实体
        if entities_data:
            entity_url = f"{base_url}/entity/addOrUpdateEntity"
            obj_url = f"{base_url}/objs/addObj"
            headers = {
                "Sid": schema_id,
                "Content-Type": "application/json"
            }

            for entity in entities_data:
                # 获取 entiesJson
                enties_json = entity.entiesJson or []

                if enties_json:
                    # 从 entiesJson 中获取实体名称和类型
                    obj_type = "car"
                    obj_name = "未知"
                    model_id = ""
                    first_entity = enties_json[0] if enties_json else {}
                    if hasattr(first_entity, 'jsonobj') and first_entity.jsonobj and first_entity.jsonobj.properties:
                        props = first_entity.jsonobj.properties
                        obj_type = props.type if hasattr(props, 'type') else "car"
                        obj_name = props.name if hasattr(props, 'name') else "未知"
                        # 匹配模型文件
                        matched_model = name_to_model.get(obj_name)
                        if matched_model:
                            model_id = matched_model.get("id", "")

                    # 先调用增加对象接口
                    obj_payload = {
                        "type": obj_type,
                        "name": obj_name
                    }
                    obj_response = requests.post(obj_url, json=obj_payload, timeout=30)
                    if obj_response.status_code != 200:
                        return ExtractAndCreateResponse(
                            success=False,
                            message=f"增加对象失败：{obj_response.status_code}"
                        )

                    # 获取返回的 objId
                    obj_result = obj_response.json()
                    obj_id = obj_result.get("data", {}).get("objId") or obj_result.get("objId")

                    if not obj_id:
                        return ExtractAndCreateResponse(
                            success=False,
                            message=f"增加对象成功但未获取到objId"
                        )

                    # 更新 entity 的 objId
                    entity.objId = obj_id

                    # 转换为字典
                    entity_dict = entity.model_dump() if hasattr(entity, 'model_dump') else entity.dict()
                    enties_json_dict = entity_dict.get("entiesJson", []) or []

                    # 更新 entiesJson 中的 objId 和 modelId
                    for ent in enties_json_dict:
                        if ent.get("jsonobj"):
                            ent["jsonobj"]["objId"] = obj_id
                            if model_id and ent["jsonobj"].get("properties"):
                                ent["jsonobj"]["properties"]["modelId"] = model_id

                    # 然后调用添加实体接口
                    entity_payload = {
                        "objId": obj_id,
                        "entiesJson": enties_json_dict
                    }
                    entity_response = requests.post(
                        entity_url,
                        json=entity_payload,
                        headers=headers,
                        timeout=30
                    )

                    if entity_response.status_code != 200:
                        return ExtractAndCreateResponse(
                            success=False,
                            message=f"添加实体失败：{entity_response.status_code}"
                        )

        return ExtractAndCreateResponse(
            success=True,
            message="提取并创建场景成功",
            schemaId=schema_id,
            scenario=scenario_data,
            entities=entities_data
        )

    except Exception as e:
        return ExtractAndCreateResponse(
            success=False,
            message=f"提取并创建场景失败：{str(e)}"
        )


# ==================== 主页面 ====================
@app.get("/")
async def root():
    """API 根页面"""
    return {
        "name": "作战想定信息提取 API",
        "version": "1.0.0",
        "description": "从自然语言描述的作战想定文本中提取场景信息和作战装备信息",
        "endpoints": {
            "GET /health": "健康检查",
            "POST /api/extract": "从文本提取（JSON 请求体）",
            "POST /api/extract/file": "从文件提取（文件上传）",
            "POST /api/scenario/create": "创建场景并添加实体"
        }
    }


# ==================== 启动应用 ====================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
