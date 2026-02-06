"""
MPR 檔案生成器
用於生成 Homag/Weeke CNC 機台使用的 .mpr 格式檔案
"""

from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime
import os


@dataclass
class VerticalHole:
    """垂直鑽孔 (從上往下)"""
    x: float          # X 座標
    y: float          # Y 座標
    depth: float      # 鑽孔深度
    diameter: float   # 孔徑
    
    def to_mpr(self) -> str:
        return f"""<102 \\BohrVert\\
XA="{self.x:.4f}"
YA="{self.y:.4f}"
TI="{self.depth:.4f}"
DU="{self.diameter:.4f}"
F_="STANDARD"
AN="1"
"""


@dataclass
class HorizontalHole:
    """水平鑽孔 (側面鑽孔)"""
    x: float          # X 座標
    y: float          # Y 座標
    z: float          # Z 座標 (通常是板厚/2)
    depth: float      # 鑽孔深度
    diameter: float   # 孔徑
    direction: str    # 方向: "XP" (X正向), "XM" (X負向), "YP", "YM"
    
    def to_mpr(self) -> str:
        return f"""<103 \\BohrHoriz\\
XA="{self.x:.4f}"
YA="{self.y:.4f}"
ZA="{self.z:.4f}"
TI="{self.depth:.4f}"
DU="{self.diameter:.4f}"
BM="{self.direction}"
F_="STANDARD"
AN="1"
"""


@dataclass
class Groove:
    """開槽"""
    x_start: float    # 起始 X
    y_start: float    # 起始 Y
    x_end: float      # 結束 X
    y_end: float      # 結束 Y
    width: float      # 槽寬
    depth: float      # 槽深
    
    def to_mpr(self) -> str:
        return f"""<109 \\Nuten\\
XA="{self.x_start:.4f}"
YA="{self.y_start:.4f}"
XE="{self.x_end:.4f}"
YE="{self.y_end:.4f}"
AN="0"
NB="{self.width:.4f}"
RK="NOWRK"
EM="MOD0"
TI="{self.depth:.4f}"
XY="50.0000"
F_="STANDARD"
KO="00"
"""


@dataclass
class HoleConfig:
    """孔位設定"""
    diameter: float = 8.0       # 孔徑 (mm)
    depth: float = 14.0         # 深度 (mm)


@dataclass
class EdgeHoleConfig:
    """邊緣孔位設定 (前緣/後緣)"""
    distance_from_edge: float = 32.0   # 離邊距離
    hole1: Optional[HoleConfig] = None  # 第一個孔
    hole2: Optional[HoleConfig] = None  # 第二個孔 (距離第一個孔 32mm)
    
    def __post_init__(self):
        if self.hole1 is None:
            self.hole1 = HoleConfig()


@dataclass
class SystemHoleConfig:
    """系統孔設定"""
    spacing: float = 32.0              # 間距 (mm)
    diameter: float = 8.0              # 孔徑 (mm)
    depth: float = 14.0                # 深度 (mm)
    front_edge: EdgeHoleConfig = None  # 前緣設定
    back_edge: EdgeHoleConfig = None   # 後緣設定
    include_middle: bool = False       # 是否包含中間孔
    
    def __post_init__(self):
        if self.front_edge is None:
            self.front_edge = EdgeHoleConfig(distance_from_edge=32.0)
        if self.back_edge is None:
            self.back_edge = EdgeHoleConfig(distance_from_edge=32.0)


@dataclass 
class GrooveConfig:
    """開槽設定"""
    enabled: bool = False
    width: float = 5.8          # 槽寬 (mm)
    depth: float = 5.4          # 槽深 (mm)
    distance_from_edge: float = 19.5  # 離邊距離 (mm)
    side: str = "back"          # 開槽位置: "back", "left", "right", "front"


@dataclass
class Panel:
    """板材定義"""
    length: float               # 長度 (mm)
    width: float                # 寬度 (mm)
    thickness: float            # 厚度 (mm)
    name: str = ""              # 板材名稱
    part_number: str = ""       # 料號
    
    vertical_holes: List[VerticalHole] = field(default_factory=list)
    horizontal_holes: List[HorizontalHole] = field(default_factory=list)
    grooves: List[Groove] = field(default_factory=list)
    
    def add_vertical_hole(self, x: float, y: float, depth: float, diameter: float):
        """新增垂直孔"""
        self.vertical_holes.append(VerticalHole(x, y, depth, diameter))
    
    def add_horizontal_hole(self, x: float, y: float, z: float, 
                            depth: float, diameter: float, direction: str):
        """新增水平孔"""
        self.horizontal_holes.append(
            HorizontalHole(x, y, z, depth, diameter, direction)
        )
    
    def add_groove(self, x_start: float, y_start: float, 
                   x_end: float, y_end: float, width: float, depth: float):
        """新增開槽"""
        self.grooves.append(
            Groove(x_start, y_start, x_end, y_end, width, depth)
        )
    
    def generate_system_holes_on_side(self, side: str, config: SystemHoleConfig):
        """
        在指定邊生成系統孔 (水平孔)
        side: "left" or "right"
        """
        z = self.thickness / 2  # Z 在板厚中間
        
        if side == "right":
            x = self.length
            direction = "XM"
        else:  # left
            x = 0
            direction = "XP"
        
        # 前緣孔
        front = config.front_edge
        y1 = front.distance_from_edge
        if front.hole1:
            self.add_horizontal_hole(x, y1, z, front.hole1.depth, 
                                     front.hole1.diameter, direction)
        if front.hole2:
            y2 = y1 + config.spacing
            self.add_horizontal_hole(x, y2, z, front.hole2.depth,
                                     front.hole2.diameter, direction)
        
        # 後緣孔
        back = config.back_edge
        y_back1 = self.width - back.distance_from_edge
        if back.hole1:
            self.add_horizontal_hole(x, y_back1, z, back.hole1.depth,
                                     back.hole1.diameter, direction)
        if back.hole2:
            y_back2 = y_back1 - config.spacing
            self.add_horizontal_hole(x, y_back2, z, back.hole2.depth,
                                     back.hole2.diameter, direction)
        
        # 中間孔
        if config.include_middle:
            # 計算中間可以放多少孔
            start_y = y1 + config.spacing * 2  # 從前緣第二孔之後開始
            end_y = y_back1 - config.spacing * 2  # 到後緣第二孔之前結束
            
            current_y = start_y
            while current_y <= end_y:
                self.add_horizontal_hole(x, current_y, z, config.depth,
                                         config.diameter, direction)
                current_y += config.spacing
    
    def apply_groove(self, config: GrooveConfig):
        """套用開槽設定"""
        if not config.enabled:
            return
        
        if config.side == "back":
            # 背板槽 - 沿著 Y 軸方向，在 X = width - distance 的位置
            x_pos = self.width - config.distance_from_edge
            self.add_groove(
                x_start=-0.4, y_start=x_pos,
                x_end=self.length + 0.4, y_end=x_pos,
                width=config.width, depth=config.depth
            )
        elif config.side == "left":
            y_pos = config.distance_from_edge
            self.add_groove(
                x_start=y_pos, y_start=-0.4,
                x_end=y_pos, y_end=self.width + 0.4,
                width=config.width, depth=config.depth
            )
        elif config.side == "right":
            y_pos = self.length - config.distance_from_edge
            self.add_groove(
                x_start=y_pos, y_start=-0.4,
                x_end=y_pos, y_end=self.width + 0.4,
                width=config.width, depth=config.depth
            )
    
    def to_mpr(self) -> str:
        """生成完整的 MPR 檔案內容"""
        # 標頭
        content = f"""[H
VERSION="4.0"
OP="2"
INCH="0"

[001
l="{self.length:.4f}"
KM="length"
w="{self.width:.4f}"
KM="width"
t="{self.thickness:.4f}"
KM="thickness"

]1
$E0
KP NEST
X=0.0000
Y=0.0000
Z=0.0000
KO=00

$E1
KL
X={self.length:.4f}
Y=0.0000
Z=0.0000

$E2
KL
X={self.length:.4f}
Y={self.width:.4f}
Z=0.0000

$E3
KL
X=0.0000
Y={self.width:.4f}
Z=0.0000

$E4
KL
X=0.0000
Y=0.0000
Z=0.0000

<100 \\Werkstck\\
LA="l"
BR="w"
DI="t"
AX="0.0000"
AY="0.0000"
FNX="0.0000"
FNY="0.0000"

<101 \\Kommentar\\
KM="Name  :  {self.name}"
KM="Part  :  {self.part_number}"
"""
        
        # 加入開槽
        for groove in self.grooves:
            content += "\n" + groove.to_mpr()
        
        # 加入垂直孔
        for hole in self.vertical_holes:
            content += "\n" + hole.to_mpr()
        
        # 加入水平孔
        for hole in self.horizontal_holes:
            content += "\n" + hole.to_mpr()
        
        # 結束符號
        content += "!\n"
        
        return content
    
    def save(self, output_dir: str = ".", filename: str = None) -> str:
        """
        儲存 MPR 檔案
        
        Args:
            output_dir: 輸出目錄
            filename: 檔名（不含副檔名），若為 None 則自動生成
            
        Returns:
            完整檔案路徑
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{timestamp}_{self.length:.0f}x{self.width:.0f}x{self.thickness:.1f}"
        
        filepath = os.path.join(output_dir, f"{filename}.mpr")
        
        with open(filepath, 'w', encoding='utf-8', newline='\r\n') as f:
            f.write(self.to_mpr())
        
        return filepath


def create_panel_with_system_holes(
    length: float,
    width: float, 
    thickness: float,
    hole_config: SystemHoleConfig = None,
    groove_config: GrooveConfig = None,
    name: str = "",
    part_number: str = ""
) -> Panel:
    """
    建立一個帶有系統孔的板材
    
    Args:
        length: 板材長度 (mm)
        width: 板材寬度 (mm)
        thickness: 板材厚度 (mm)
        hole_config: 系統孔設定
        groove_config: 開槽設定
        name: 板材名稱
        part_number: 料號
        
    Returns:
        Panel 物件
    """
    if hole_config is None:
        hole_config = SystemHoleConfig()
    
    panel = Panel(
        length=length,
        width=width,
        thickness=thickness,
        name=name,
        part_number=part_number
    )
    
    # 兩側都打系統孔
    panel.generate_system_holes_on_side("left", hole_config)
    panel.generate_system_holes_on_side("right", hole_config)
    
    # 套用開槽
    if groove_config:
        panel.apply_groove(groove_config)
    
    return panel
