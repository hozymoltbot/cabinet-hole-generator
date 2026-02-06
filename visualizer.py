"""
板材視覺化模組
用於繪製板材及其孔位的預覽圖
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
import numpy as np
from typing import Optional
import os

from mpr_generator import Panel


def visualize_panel(
    panel: Panel,
    output_path: Optional[str] = None,
    show: bool = True,
    dpi: int = 150,
    title: str = None
) -> Optional[str]:
    """
    繪製板材的視覺化預覽圖
    
    Args:
        panel: Panel 物件
        output_path: 輸出圖片路徑（含檔名），若為 None 則不儲存
        show: 是否顯示圖片
        dpi: 圖片解析度
        title: 圖片標題
        
    Returns:
        輸出檔案路徑（若有儲存）
    """
    # 設定圖片大小（根據板材比例）
    max_dim = max(panel.length, panel.width)
    fig_width = 12
    fig_height = 12 * (panel.width / panel.length) if panel.length > panel.width else 12
    
    fig, ax = plt.subplots(1, 1, figsize=(fig_width, fig_height))
    
    # 繪製板材外框
    board = FancyBboxPatch(
        (0, 0), panel.length, panel.width,
        boxstyle="round,pad=0,rounding_size=2",
        facecolor='#F5DEB3',  # 木頭色
        edgecolor='#8B4513',  # 深棕色邊框
        linewidth=2
    )
    ax.add_patch(board)
    
    # 繪製開槽
    for groove in panel.grooves:
        if groove.x_start == groove.x_end:
            # 垂直槽
            rect = Rectangle(
                (groove.x_start - groove.width/2, groove.y_start),
                groove.width,
                groove.y_end - groove.y_start,
                facecolor='#4A4A4A',
                edgecolor='#2A2A2A',
                linewidth=1
            )
        else:
            # 水平槽
            rect = Rectangle(
                (groove.x_start, groove.y_start - groove.width/2),
                groove.x_end - groove.x_start,
                groove.width,
                facecolor='#4A4A4A',
                edgecolor='#2A2A2A',
                linewidth=1
            )
        ax.add_patch(rect)
    
    # 繪製垂直孔（從上往下打的孔）
    for hole in panel.vertical_holes:
        circle = Circle(
            (hole.x, hole.y),
            hole.diameter / 2,
            facecolor='#1E90FF',  # 藍色
            edgecolor='#00008B',
            linewidth=1,
            alpha=0.8
        )
        ax.add_patch(circle)
        # 標註孔徑
        ax.annotate(
            f'⌀{hole.diameter:.0f}',
            (hole.x, hole.y),
            fontsize=6,
            ha='center',
            va='center',
            color='white',
            weight='bold'
        )
    
    # 繪製水平孔（側面打的孔）- 顯示為長條形，長度=深度
    for hole in panel.horizontal_holes:
        # 用不同顏色區分方向
        if hole.direction in ['XP', 'XM']:
            color = '#FF6B6B'  # 紅色 - X方向
            # X方向的孔，從邊緣往內延伸
            if hole.direction == 'XP':
                # 從左邊往右鑽
                rect_x = hole.x
                rect_y = hole.y - hole.diameter / 2
                rect_width = hole.depth  # 長度 = 深度
                rect_height = hole.diameter
            else:  # XM
                # 從右邊往左鑽
                rect_x = hole.x - hole.depth
                rect_y = hole.y - hole.diameter / 2
                rect_width = hole.depth
                rect_height = hole.diameter
        else:
            color = '#4ECDC4'  # 青色 - Y方向
            if hole.direction == 'YP':
                # 從下往上鑽
                rect_x = hole.x - hole.diameter / 2
                rect_y = hole.y
                rect_width = hole.diameter
                rect_height = hole.depth
            else:  # YM
                # 從上往下鑽
                rect_x = hole.x - hole.diameter / 2
                rect_y = hole.y - hole.depth
                rect_width = hole.diameter
                rect_height = hole.depth
        
        # 繪製圓角矩形表示側邊鑽孔
        rect = FancyBboxPatch(
            (rect_x, rect_y), rect_width, rect_height,
            boxstyle="round,pad=0,rounding_size=2",
            facecolor=color,
            edgecolor='#333333',
            linewidth=1,
            alpha=0.8
        )
        ax.add_patch(rect)
        
        # 在孔的入口處畫一個圓，表示孔口
        if hole.direction == 'XP':
            circle_x = hole.x
        elif hole.direction == 'XM':
            circle_x = hole.x
        else:
            circle_x = hole.x
            
        entry_circle = Circle(
            (hole.x, hole.y),
            hole.diameter / 2,
            facecolor=color,
            edgecolor='#222222',
            linewidth=1.5,
            alpha=0.9
        )
        ax.add_patch(entry_circle)
        
        # 標註孔徑和深度
        if hole.direction in ['XP', 'XM']:
            label_x = hole.x + (hole.depth / 2 if hole.direction == 'XP' else -hole.depth / 2)
            ax.annotate(
                f'⌀{hole.diameter:.0f}x{hole.depth:.0f}',
                (label_x, hole.y),
                fontsize=5,
                ha='center',
                va='center',
                color='white',
                weight='bold'
            )
        else:
            label_y = hole.y + (hole.depth / 2 if hole.direction == 'YP' else -hole.depth / 2)
            ax.annotate(
                f'⌀{hole.diameter:.0f}x{hole.depth:.0f}',
                (hole.x, label_y),
                fontsize=5,
                ha='center',
                va='center',
                color='white',
                weight='bold',
                rotation=90
            )
    
    # 設定座標軸
    margin = max(panel.length, panel.width) * 0.05
    ax.set_xlim(-margin, panel.length + margin)
    ax.set_ylim(-margin, panel.width + margin)
    ax.set_aspect('equal')
    
    # 標註尺寸
    ax.annotate(
        f'{panel.length:.1f} mm',
        (panel.length / 2, -margin * 0.5),
        fontsize=10,
        ha='center',
        va='top'
    )
    ax.annotate(
        f'{panel.width:.1f} mm',
        (-margin * 0.5, panel.width / 2),
        fontsize=10,
        ha='right',
        va='center',
        rotation=90
    )
    
    # 標題
    if title is None:
        title = f'板材: {panel.length:.1f} x {panel.width:.1f} x {panel.thickness:.1f} mm'
    ax.set_title(title, fontsize=14, fontweight='bold')
    
    # 圖例
    legend_elements = [
        patches.Patch(facecolor='#1E90FF', edgecolor='#00008B', label='垂直孔'),
        patches.Patch(facecolor='#FF6B6B', edgecolor='#333333', label='水平孔 (X方向)'),
        patches.Patch(facecolor='#4ECDC4', edgecolor='#333333', label='水平孔 (Y方向)'),
        patches.Patch(facecolor='#4A4A4A', edgecolor='#2A2A2A', label='開槽'),
    ]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=8)
    
    # 網格
    ax.grid(True, linestyle='--', alpha=0.3)
    ax.set_xlabel('X (mm)')
    ax.set_ylabel('Y (mm)')
    
    plt.tight_layout()
    
    # 儲存圖片
    saved_path = None
    if output_path:
        plt.savefig(output_path, dpi=dpi, bbox_inches='tight', 
                    facecolor='white', edgecolor='none')
        saved_path = output_path
    
    # 顯示
    if show:
        plt.show()
    else:
        plt.close()
    
    return saved_path


def visualize_and_save(
    panel: Panel,
    output_dir: str = ".",
    filename: str = None,
    dpi: int = 150
) -> str:
    """
    儲存板材視覺化圖片
    
    Args:
        panel: Panel 物件
        output_dir: 輸出目錄
        filename: 檔名（不含副檔名）
        dpi: 解析度
        
    Returns:
        圖片檔案路徑
    """
    from datetime import datetime
    
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{panel.length:.0f}x{panel.width:.0f}x{panel.thickness:.1f}"
    
    output_path = os.path.join(output_dir, f"{filename}.png")
    
    return visualize_panel(panel, output_path=output_path, show=False, dpi=dpi)
