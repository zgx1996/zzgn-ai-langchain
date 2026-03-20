import math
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

if __name__ == "__main__":
  result = lon_lat_to_world_coords(  120.623128, 29.492897, 0)
  print(result)