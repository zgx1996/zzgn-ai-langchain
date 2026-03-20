from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from enum import Enum


# 流程类型枚举
class FlowType(str, Enum):
    OODA = "OODA"
    F2T2EA = "F2T2EA"


# 时间类型枚举
class TimeType(str, Enum):
    ABSOLUTE = "0"  # 绝对时间
    RELATIVE = "1"  # 相对时间


# 装备类型枚举
class EquipmentType(str, Enum):
    FACILITY = "facility"
    CAR = "car"
    BOAT = "boat"
    FLY = "fly"
    SATELITE = "satelite"
    MISSILE = "missile"
    JUNB = "junb"
    RELATION_LINE = "relationLine"


# 红蓝方标识
class RedBlueProperty(str, Enum):
    RED = "red"
    BLUE = "blue"


# 模型类型
class ModelType(str, Enum):
    GLTF = "gltf"
    GLB = "glb"


# 所属域
class DomainType(str, Enum):
    LAND = "land"
    SEA = "sea"
    AIR = "air"


# 高度参考类型
class HeightReference(str, Enum):
    CLAMP_TO_GROUND = "CLAMP_TO_GROUND"
    NONE = "NONE"


# ==================== 场景信息模型 ====================
class ScenarioInfo(BaseModel):
    """场景信息模型"""
    createDate: Optional[str] = Field(None, description="创建时间 (格式：YYYY-MM-DD HH:mm:ss)")
    startTime: int = Field(None, description="场景开始时间（时间戳形式）")
    endTime: int = Field(None, description="场景结束时间（时间戳形式）")
    creator: Optional[str] = Field(None, description="创建者账号")
    title: Optional[str] = Field(None, description="场景名称")
    flowType: FlowType = Field(FlowType.OODA, description="流程类型")
    timeType: TimeType = Field(TimeType.ABSOLUTE, description="时间类型")
    domain: Optional[str] = Field(None, description="领域")
    quoteTemplateId: Optional[str] = Field(None, description="模板 ID")


# ==================== 坐标位置模型 ====================
class Position(BaseModel):
    """坐标位置模型"""
    x: float = Field(0.0, description="X 坐标")
    y: float = Field(0.0, description="Y 坐标")
    z: float = Field(0.0, description="Z 坐标")


# ==================== 路径点模型 ====================
class RoutePoint(BaseModel):
    """路径点模型"""
    id: Optional[str] = Field(None, description="路径点 ID")
    speed: Optional[int] = Field(0, description="装备行动的速度")
    x: Optional[float] = Field(0.0, description="X 坐标（世界坐标）")
    y: Optional[float] = Field(0.0, description="Y 坐标（世界坐标）")
    z: Optional[float] = Field(0.0, description="Z 坐标（世界坐标）")
    longitude: Optional[float] = Field(None, description="经度")
    latitude: Optional[float] = Field(None, description="纬度")
    height: Optional[float] = Field(None, description="高度")
    time: Optional[int] = Field(None, description="时间戳（毫秒）")
    time_format: Optional[str] = Field(None, description="格式化时间（YYYY-MM-DD HH:mm:ss）")


# ==================== 实体属性模型 ====================
class EntityProperties(BaseModel):
    """实体属性模型 - 根据 jsonObjSchema.json 生成"""
    id: Optional[str] = Field(None, description="实体 ID")
    bindingParent: Optional[bool] = Field(False, description="绑定的父级对象 ID")
    startTime: Optional[int] = Field(None, description="开始时间")
    endTime: Optional[int] = Field(None, description="结束时间")
    show: bool = Field(True, description="是否显示")
    modelType: ModelType = Field(ModelType.GLTF, description="模型类型")
    name: Optional[str] = Field(None, description="名称")
    showName: bool = Field(True, description="是否显示名称")
    alpha: int = Field(1, description="透明度")
    redBlueProperty: RedBlueProperty = Field(RedBlueProperty.RED, description="红蓝方标识")
    position: Optional[Position] = Field(None, description="装备部署的世界坐标")
    fontSize: int = Field(14, description="显示名称的字体大小")
    classify: Optional[str] = Field("", description="分类")
    modelFile: Optional[str] = Field(None, description="模型文件路径")
    scale: int = Field(1, description="缩放比例")
    maximumScale: int = Field(2000, description="最大缩放值")
    minimumPixelSize: int = Field(0, description="最小缩放值")
    showPath: bool = Field(True, description="是否展示路径")
    heightReference: Optional[HeightReference] = Field(None, description="高度类型")
    routePoints: Optional[List[RoutePoint]] = Field(None, description="路径点数组")
    routeWidth: int = Field(1, description="路径线宽度")
    routeColor: str = Field("rgb(255,0,0)", description="路径线颜色")
    enableEmphasis: bool = Field(False, description="开启强调效果")
    emphasisDuration: int = Field(1, description="强调效果时长")
    protectionAmount: int = Field(100, description="防护量")
    enableDamageEffect: bool = Field(False, description="是否开启毁伤效果")
    showRoutePoint: bool = Field(True, description="是否展示路径点")
    particleStartTime: Optional[int] = Field(None, description="粒子效果开始时间")
    particleEndTime: Optional[int] = Field(None, description="粒子效果结束时间")
    visibleDistance: int = Field(10000, description="毁伤效果可见距离")
    clampToGround: bool = Field(False, description="粒子效果是否贴地")
    emitter: Literal["circle"] = Field("circle", description="发射器类型")
    emitterRadius: int = Field(1, description="发射半径")
    emitterAngle: int = Field(30, description="发射器顶角")
    emitterWidth: int = Field(1, description="发射器宽度")
    emitterHeight: int = Field(1, description="发射器高度")
    emitterDepth: int = Field(1, description="发射器长度")
    translateX: int = Field(0, description="发射器 X 轴位置偏移")
    translateY: int = Field(0, description="发射器 Y 轴位置偏移")
    translateZ: int = Field(0, description="发射器 Z 轴位置偏移")
    scaleX: int = Field(1, description="发射器 X 轴缩放")
    scaleY: int = Field(1, description="发射器 Y 轴缩放")
    scaleZ: int = Field(1, description="发射器 Z 轴缩放")
    heading: int = Field(0, description="发射器偏航角")
    pitch: int = Field(0, description="发射器俯仰角")
    roll: int = Field(0, description="发射器滚转角")
    loop: bool = Field(True, description="是否循环发射")
    lifetime: int = Field(60, description="生命周期")
    emissionRate: int = Field(5, description="发射速率")
    startScale: int = Field(1, description="毁伤效果开始放大倍数")
    endScale: int = Field(5, description="毁伤效果结束放大倍数")
    startColor: str = Field("rgb(255,255,255)", description="毁伤效果开始颜色")
    endColor: str = Field("rgb(128,128,128)", description="毁伤效果结束颜色")
    minimumImageSize: int = Field(20, description="毁伤效果最小尺寸")
    maximumImageSize: int = Field(20, description="毁伤效果最大尺寸")
    minimumSpeed: int = Field(1, description="毁伤效果最小速度")
    maximumSpeed: int = Field(5, description="毁伤效果最大速度")
    minimumParticleLife: int = Field(1, description="毁伤效果最小生命周期")
    maximumParticleLife: int = Field(1, description="毁伤效果最大生命周期")
    bursts: List[Any] = Field(default_factory=list, description="爆发列表")
    modelHeading: int = Field(0, description="模型偏航角")
    modelPitch: int = Field(0, description="模型俯仰角")
    modelRoll: int = Field(0, description="模型滚转角")
    showMarkPoint: bool = Field(True, description="是否显示标记点")
    events: List[Any] = Field(default_factory=list, description="事件列表")
    domain: Optional[DomainType] = Field(None, description="所属域")
    enablePatrol: bool = Field(False, description="是否开启巡逻")
    markerImage: str = Field("http://192.168.0.5:50009/img/icons/enties/car.svg", description="标记图片")
    objId: Optional[str] = Field(None, description="对象 ID")
    type: EquipmentType = Field(EquipmentType.CAR, description="类型")
    modelId: Optional[str] = Field(None, description="模型 ID")
    dragType: str = Field("model", description="拖拽类型", alias="_dragType")
    color: str = Field("rgb(255,0,0)", description="渲染颜色")


# ==================== 作战实体对象模型 ====================
class JsonObject(BaseModel):
    """作战实体 JSON 对象 - 根据 jsonObjSchema.json 生成"""
    id: Optional[str] = Field(None, description="实体 ID")
    objId: Optional[str] = Field(None, description="对象 ID")
    type: EquipmentType = Field(EquipmentType.CAR, description="类型")
    entityType: Literal["OBJECT"] = Field("OBJECT", description="实体类型")
    properties: Optional[EntityProperties] = Field(default_factory=EntityProperties, description="实体属性")


class EntityItem(BaseModel):
    """实体项"""
    eid: Optional[str] = Field(None, description="实体 ID")
    jsonobj: JsonObject = Field(default_factory=JsonObject, description="JSON 对象")


# ==================== 作战实体对象信息模型 ====================
class CombatEntity(BaseModel):
    """作战实体对象信息模型"""
    objId: Optional[str] = Field(None, description="对象 ID")
    entiesJson: List[EntityItem] = Field(default_factory=list, description="实体 JSON 列表")


# ==================== API 请求/响应模型 ====================
class ExtractionRequest(BaseModel):
    """提取请求模型"""
    text: str = Field(..., description="作战想定文本内容")


class ExtractionResponse(BaseModel):
    """提取响应模型"""
    scenario: ScenarioInfo = Field(..., description="场景信息")
    entities: List[CombatEntity] = Field(..., description="作战实体信息列表")
    success: bool = Field(True, description="是否成功")
    message: str = Field("", description="响应消息")


# ==================== 提取结果模型（与提示词格式一致）====================

class ScenarioData(BaseModel):
    """场景数据模型（与提示词格式一致）"""
    name: Optional[str] = Field(None, description="场景名称")
    start_time: Optional[str] = Field(None, description="开始时间")
    end_time: Optional[str] = Field(None, description="结束时间")


class RoutePointData(BaseModel):
    """路径点数据模型（与提示词格式一致）"""
    lon: Optional[float] = Field(None, description="经度")
    lat: Optional[float] = Field(None, description="纬度")
    alt: Optional[float] = Field(None, description="高度")
    time: Optional[str] = Field(None, description="时间")
    speed: Optional[float] = Field(None, description="速度")
    unit: Optional[str] = Field(None, description="速度单位")


class FightUnitData(BaseModel):
    """作战单元数据模型（与提示词格式一致）"""
    name: Optional[str] = Field(None, description="实体名称")
    side: Optional[str] = Field(None, description="所属阵营")
    type: Optional[str] = Field(None, description="类型")
    route_points: Optional[List[RoutePointData]] = Field(None, description="路径点列表")


class ExtractionResult(BaseModel):
    """提取结果模型（与提示词格式一致）"""
    scenario: Optional[ScenarioData] = Field(None, description="场景信息")
    fight_units: Optional[List[FightUnitData]] = Field(None, description="作战单元列表")
